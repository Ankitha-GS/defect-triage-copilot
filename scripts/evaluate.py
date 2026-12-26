"""Measure how well a method finds duplicates among the newer defects.

Run it with:  python -m scripts.evaluate
"""

import csv
import sys

import numpy as np

from app.keyword_search import KeywordSearch
from scripts.prepare_data import OUT

TOP = 3  # how many possible duplicates we show
CRITICAL = ("critical", "blocker")


def problem_of(defect):
    """Reports of the same problem share the id of the earliest report."""
    return defect["duplicate_of"] or defect["id"]


def top_matches(scores, how_many=TOP):
    """Positions of the best scores, best first."""
    order = np.argsort(-np.asarray(scores), kind="stable")
    return order[:how_many].tolist()


def evaluate(older, newer, score_method):
    """Test each newer defect against every defect reported before it."""
    everything = older + newer
    all_scores = score_method(newer, everything)
    found, missed, shown, correct = 0, [], 0, 0
    for position, defect in enumerate(newer):
        earlier = len(older) + position  # hide defects that did not exist yet
        matches = top_matches(all_scores[position][:earlier])
        hits = sum(problem_of(everything[m]) == problem_of(defect) for m in matches)
        shown += len(matches)
        correct += hits
        if defect["duplicate_of"]:
            if hits:
                found += 1
            else:
                missed.append(defect)
    return {
        "duplicates": found + len(missed),
        "recall": found / (found + len(missed)),
        "precision": correct / shown,
        "missed_critical": [d for d in missed if d["severity"] in CRITICAL],
        "critical": sum(
            bool(d["duplicate_of"]) and d["severity"] in CRITICAL for d in newer
        ),
    }


def load(name):
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
    with (OUT / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        return sorted(csv.DictReader(file), key=lambda d: (d["created_at"], int(d["id"])))


def show(name, result):
    print(f"\n{name}, showing the top {TOP}")
    print(f"  Recall:    {result['recall']:.1%} of {result['duplicates']} duplicates found")
    print(f"  Precision: {result['precision']:.1%} of all suggestions shown were right")
    missed = result["missed_critical"]
    print(f"  Critical duplicates missed: {len(missed)} of {result['critical']}")
    for defect in missed:
        print(f"    {defect['id']}: {defect['title'][:80]}")


def main():
    older, newer = load("older"), load("newer")
    keyword = KeywordSearch(older)
    show("Keyword baseline", evaluate(older, newer, keyword.scores))


if __name__ == "__main__":
    main()
