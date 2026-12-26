"""Save what a person decides. This is the only file that changes a defect."""


class DecisionProblem(Exception):
    """The decision cannot be saved. The message tells the user why."""


def decide_duplicate(db, suggestion, action):
    """Accept or reject one suggested duplicate."""
    if suggestion["unsure"]:
        raise DecisionProblem("There is no suggested duplicate to accept or reject.")

    # FOR UPDATE makes a second person wait, so two decisions cannot clash.
    defect = db.execute(
        "SELECT id, duplicate_of FROM defects WHERE id = %s FOR UPDATE", [suggestion["defect_id"]]
    ).fetchone()
    original = int(suggestion["value"])

    if action == "accepted":
        if defect["duplicate_of"] not in (None, original):
            raise DecisionProblem(
                f"This is already confirmed as a duplicate of defect {defect['duplicate_of']}. Reject that one first."
            )
        db.execute(
            "UPDATE defects SET duplicate_of = %s, status = 'duplicate' WHERE id = %s",
            [original, defect["id"]],
        )
    elif defect["duplicate_of"] == original:  # an earlier "accept" is being undone
        db.execute(
            "UPDATE defects SET duplicate_of = NULL, status = 'new' WHERE id = %s", [defect["id"]]
        )
    save_decision(db, suggestion["id"], action, suggestion["value"] if action == "accepted" else None)


def save_decision(db, suggestion_id, action, final_value):
    """Keep the decision for the report. Deciding again replaces the first one."""
    db.execute(
        """INSERT INTO decisions (suggestion_id, action, final_value) VALUES (%s, %s, %s)
           ON CONFLICT (suggestion_id) DO UPDATE
           SET action = EXCLUDED.action, final_value = EXCLUDED.final_value,
               reviewed = FALSE, decided_at = CURRENT_DATE""",
        [suggestion_id, action, final_value],
    )
