"""Save what a person decides. This is the only file that changes a defect."""

from app.similar import SEVERITIES


class DecisionProblem(Exception):
    """The decision cannot be saved. The message tells the user why."""


def decide(db, suggestion, action, value, teams):
    """Save a person's decision about one suggestion, and update the defect."""
    # FOR UPDATE makes a second person wait, so two decisions cannot clash.
    defect = db.execute(
        "SELECT id, duplicate_of FROM defects WHERE id = %s FOR UPDATE", [suggestion["defect_id"]]
    ).fetchone()

    if suggestion["type"] == "duplicate":
        final_value = decide_duplicate(db, defect, suggestion, action)
    else:
        final_value = decide_label(db, defect, suggestion, action, value, teams)

    db.execute(
        """UPDATE defects SET status = CASE WHEN duplicate_of IS NOT NULL THEN 'duplicate'
                                            WHEN team IS NOT NULL THEN 'sent to team'
                                            ELSE 'new' END
           WHERE id = %s""",
        [defect["id"]],
    )
    save_decision(db, suggestion["id"], action, final_value)


def decide_duplicate(db, defect, suggestion, action):
    """Accept or reject one suggested duplicate."""
    if suggestion["unsure"] or action == "corrected":
        raise DecisionProblem("Only a suggested duplicate can be accepted or rejected.")
    original = int(suggestion["value"])

    if action == "accepted":
        if defect["duplicate_of"] not in (None, original):
            raise DecisionProblem(
                f"This is already confirmed as a duplicate of defect {defect['duplicate_of']}. Reject that one first."
            )
        db.execute("UPDATE defects SET duplicate_of = %s WHERE id = %s", [original, defect["id"]])
        return suggestion["value"]

    if defect["duplicate_of"] == original:  # an earlier "accept" is being undone
        db.execute("UPDATE defects SET duplicate_of = NULL WHERE id = %s", [defect["id"]])
    return None


def decide_label(db, defect, suggestion, action, value, teams):
    """Accept or correct a suggested severity or team."""
    kind = suggestion["type"]
    if action == "rejected":
        raise DecisionProblem(f"Please choose the right {kind} instead.")
    if action == "accepted":
        if suggestion["unsure"]:
            raise DecisionProblem(f"There is no suggested {kind} to accept. Please choose one.")
        value = suggestion["value"]
    if value not in (SEVERITIES if kind == "severity" else teams):
        raise DecisionProblem(f"Please choose a {kind} from the list.")

    column = "severity" if kind == "severity" else "team"
    db.execute(f"UPDATE defects SET {column} = %s WHERE id = %s", [value, defect["id"]])
    return value


def save_decision(db, suggestion_id, action, final_value):
    """Keep the decision for the report. Deciding again replaces the first one."""
    db.execute(
        """INSERT INTO decisions (suggestion_id, action, final_value) VALUES (%s, %s, %s)
           ON CONFLICT (suggestion_id) DO UPDATE
           SET action = EXCLUDED.action, final_value = EXCLUDED.final_value,
               reviewed = FALSE, decided_at = CURRENT_DATE""",
        [suggestion_id, action, final_value],
    )
