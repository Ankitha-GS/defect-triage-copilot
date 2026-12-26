"""The weekly report: how often people accepted the copilot's suggestions."""

from datetime import timedelta

TYPES = ("duplicate", "severity", "team")


def start_of_week(day):
    """The Monday of the week that a day is in."""
    return day - timedelta(days=day.weekday())


def make_report(db, day):
    """Report on every decision made in the week that contains this day."""
    week = start_of_week(day)
    decisions = db.execute(
        """SELECT d.id, d.action, d.final_value, d.reviewed, s.type, s.value, s.unsure,
                  f.id AS defect_id, f.title, f.severity AS defect_severity
           FROM decisions d
           JOIN suggestions s ON s.id = d.suggestion_id
           JOIN defects f ON f.id = s.defect_id
           WHERE d.decided_at >= %s AND d.decided_at < %s
           ORDER BY d.id""",
        [week, week + timedelta(days=7)],
    ).fetchall()
    return {
        "week": week,
        "totals": [count_type(kind, decisions) for kind in TYPES],
        # Listed one by one, so that a good average cannot hide them.
        "critical_mistakes": [
            d for d in decisions if d["defect_severity"] == "critical" and d["action"] != "accepted"
        ],
        "to_review": [
            d for d in decisions
            if d["action"] == "corrected" and d["type"] != "duplicate" and not d["reviewed"]
        ],
    }


def count_type(kind, decisions):
    """Count the decisions on one type. "Unsure" was not a suggestion, so it is counted apart."""
    of_type = [d for d in decisions if d["type"] == kind]
    given = [d for d in of_type if not d["unsure"]]
    accepted = sum(d["action"] == "accepted" for d in given)
    return {
        "type": kind,
        "decided": len(given),
        "accepted": accepted,
        "share": accepted / len(given) if given else None,
        "unsure": len(of_type) - len(given),
    }


def mark_reviewed(db, decision_id):
    """Allow the copilot to learn from a correction. Returns False if there is none."""
    return db.execute(
        "UPDATE decisions SET reviewed = TRUE WHERE id = %s AND action = 'corrected'", [decision_id]
    ).rowcount == 1
