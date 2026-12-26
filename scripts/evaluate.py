"""Compare ways of finding duplicates on the newer defects.

Run it with:  python -m scripts.evaluate
"""

import csv
import sys

import numpy as np

from app.keyword_search import KeywordSearch
from app.meaning_search import MeaningSearch
from scripts.prepare_data import OUT

TOP = 3  # how many possible duplicates we show
CRITICAL = ("critical", "blocker")
PRACTICE_DAY = "2009-01-01"  # older defects from this day are used to choose settings
SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
CUTOFFS = (0.0, 0.4, 0.5, 0.55, 0.6, 0.65, 0.7, 0.8)


def problem_of(defect):
    """Reports of the same problem share the id of the earliest report."""
    return defect["duplicate_of"] or defect["id"]


def top_matches(scores, how_many=TOP):
    """Positions of the best scores, best first."""
    order = np.argsort(-np.asarray(scores), kind="stable")
    return order[:how_many].tolist()


def evaluate(older, newer, score_method, cutoff=0.0):
    """Test each newer defect against every defect reported before it.

    Matches that score below the cutoff are not shown: the copilot says "unsure".
    """
    everything = older + newer
    all_scores = score_method(newer, everything)
    found, missed, shown, correct, unsure = 0, [], 0, 0, 0
    for position, defect in enumerate(newer):
        earlier = len(older) + position  # hide defects that did not exist yet
        scores = all_scores[position][:earlier]
        matches = [m for m in top_matches(scores) if scores[m] >= cutoff]
        unsure += not matches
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
        "precision": correct / shown if shown else 0.0,
        "unsure": unsure / len(newer),
        "shown_per_defect": shown / len(newer),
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
    return missed


def load_numbers(defects):
    """Turn all defects into numbers once, and keep the result for next time."""
    path = OUT / "meaning.npy"
    if path.exists():
        numbers = np.load(path)
        if len(numbers) == len(defects):
            return numbers
    print(f"Reading the meaning of {len(defects)} defects. This takes several minutes.")
    numbers = MeaningSearch().numbers(defects)
    np.save(path, numbers)
    return numbers


def mix(keyword_scores, meaning_scores, share):
    """Combine both scores. share is how much the meaning score counts."""
    return (1 - share) * keyword_scores + share * meaning_scores


def compare(older, newer, numbers):
    """Return the scores of both methods for every newer defect."""
    everything = older + newer
    keyword = KeywordSearch(older).scores(newer, everything).astype(np.float32)
    meaning = numbers[len(older):] @ numbers.T
    return keyword, meaning


def choose_share(older, numbers):
    """Choose the mix using older defects only, so the test stays fair."""
    build = [d for d in older if d["created_at"] < PRACTICE_DAY]
    practice = older[len(build):]
    keyword, meaning = compare(build, practice, numbers)
    recall = {
        share: evaluate(build, practice, lambda *_: mix(keyword, meaning, share))["recall"]
        for share in SHARES
    }
    print("Practice run on 2009 defects:", {k: f"{v:.1%}" for k, v in recall.items()})
    best = max(recall, key=recall.get)

    print("\nWhat each cutoff would do, on the same practice defects")
    print("  cutoff  recall  precision  unsure  shown per defect")
    mixed = mix(keyword, meaning, best)
    for cutoff in CUTOFFS:
        r = evaluate(build, practice, lambda *_: mixed, cutoff)
        print(f"  {cutoff:<6}  {r['recall']:>6.1%}  {r['precision']:>9.1%}"
              f"  {r['unsure']:>6.1%}  {r['shown_per_defect']:.2f}")
    return best


def main():
    older, newer = load("older"), load("newer")
    numbers = load_numbers(older + newer)
    share = choose_share(older, numbers[: len(older)])
    keyword, meaning = compare(older, newer, numbers)
    show("Keyword baseline", evaluate(older, newer, lambda *_: keyword))
    show("Meaning only", evaluate(older, newer, lambda *_: meaning))
    mixed = mix(keyword, meaning, share)
    missed = show(f"Both, meaning counts {share:.0%}", evaluate(older, newer, lambda *_: mixed))
    for defect in missed:
        print(f"    {defect['id']}: {defect['title'][:80]}")


if __name__ == "__main__":
    main()
