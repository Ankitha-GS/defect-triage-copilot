"""Suggest a severity and a team from similar earlier defects, or say "unsure".

This file only recommends. It never changes a defect.
"""

from collections import Counter

import numpy as np

SEVERITIES = ("critical", "high", "medium", "low")
NEIGHBOURS = 20  # how many similar earlier defects have a vote
WEAKEST = 0.4  # defects less similar than this have no vote
CLOSENESS = 6  # higher: the closest defects count much more than the others
SURE = {"severity": 0.4, "team": 0.5}  # share of the vote needed, or it says "unsure"


def severity_weights(defects):
    """Rare levels count extra. Otherwise "medium" always wins, as most defects are medium."""
    counts = Counter(d["severity"] for d in defects if d["severity"])
    return {level: (counts.total() / count) ** 0.5 for level, count in counts.items()}


def vote(scores, labels, weights=None):
    """Let the most similar defects vote. Returns the winner, its share and the voters."""
    known = [i for i in np.argsort(-scores, kind="stable") if labels[i]][:NEIGHBOURS]
    voters = [i for i in known if scores[i] >= WEAKEST]
    votes = Counter()
    for i in voters:
        votes[labels[i]] += float(scores[i]) ** CLOSENESS * (weights or {}).get(labels[i], 1)
    if not votes:
        return None, 0.0, []
    winner, amount = votes.most_common(1)[0]
    return winner, amount / votes.total(), voters


def suggest_label(new, kind, earlier, scores, weights=None):
    """Suggest a severity or a team (kind) for one new defect."""
    winner, share, voters = vote(scores, [d[kind] for d in earlier], weights)
    suggestion = {
        "defect_id": new["id"], "type": kind, "value": None, "score": None, "unsure": True,
        "new_part": None, "past_part": None, "evidence": [int(earlier[i]["id"]) for i in voters[:3]],
    }
    if winner is None:
        return {**suggestion, "reason": "No earlier defect is similar enough."}
    if share < SURE[kind]:
        return {**suggestion, "reason": "Similar earlier defects do not agree."}

    agree = [i for i in voters if earlier[i][kind] == winner]
    reason = f"{len(agree)} of {len(voters)} similar earlier defects had this {kind}."
    if kind == "severity" and len(agree) * 2 < len(voters):
        reason += " Rarer levels count extra, so that serious defects are not overlooked."
    return {
        **suggestion, "value": winner, "score": share, "unsure": False, "reason": reason,
        "evidence": [int(earlier[i]["id"]) for i in agree[:3]],
    }
