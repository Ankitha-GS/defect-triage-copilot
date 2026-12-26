"""Compare ways of finding duplicates on the newer defects.

Run it with:  python -m scripts.evaluate
"""

import csv
import sys
from collections import Counter

import numpy as np

from app.duplicates import CUTOFF, mix, top_matches
from app.keyword_search import KeywordSearch
from app.meaning_search import MeaningSearch
from app.similar import severity_weights, suggest_label
from scripts.prepare_data import OUT

PRACTICE_DAY = "2009-01-01"  # older defects from this day are used to choose settings
SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
CUTOFFS = (0.0, 0.4, 0.5, 0.55, 0.6, 0.65, 0.7, 0.8)


def problem_of(defect):
    """Reports of the same problem share the id of the earliest report."""
    return defect["duplicate_of"] or defect["id"]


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
        matches = top_matches(scores, cutoff=cutoff)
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
        "missed_critical": [d for d in missed if d["severity"] == "critical"],
        "critical": sum(
            bool(d["duplicate_of"]) and d["severity"] == "critical" for d in newer
        ),
    }


def load(name):
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
    with (OUT / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        return sorted(csv.DictReader(file), key=lambda d: (d["created_at"], int(d["id"])))


def show(name, result):
    print(f"\n{name}, showing at most 3")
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


def evaluate_label(kind, older, newer, all_scores):
    """Suggest a severity or team for each newer defect, from older defects only."""
    weights = severity_weights(older) if kind == "severity" else None
    return [
        suggest_label(defect, kind, older, all_scores[row][: len(older)], weights)["value"]
        for row, defect in enumerate(newer)
    ]


def show_label(kind, name, newer, answers):
    given = [(d, a) for d, a in zip(newer, answers) if a]
    right = sum(d[kind] == a for d, a in given)
    print(f"  {name:<32} right {right / len(given):>5.1%}, unsure {1 - len(given) / len(newer):.1%}")


def show_labels(older, newer, keyword, mixed):
    """Compare severity and team suggestions with two simple methods."""
    for kind in ("team", "severity"):
        print(f"\n{kind.capitalize()}, on {len(newer)} newer defects")
        usual = Counter(d[kind] for d in older).most_common(1)[0][0]
        answers = {
            f"Always {usual}": [usual] * len(newer),
            "Keyword baseline": evaluate_label(kind, older, newer, keyword),
            "The copilot": evaluate_label(kind, older, newer, mixed),
        }
        for name, given in answers.items():
            show_label(kind, name, newer, given)

    print("\nWhat was suggested for the critical defects")
    for name, given in answers.items():
        counts = Counter(a or "unsure" for d, a in zip(newer, given) if d["severity"] == "critical")
        print(f"  {name:<32}", ", ".join(f"{level} {n}" for level, n in counts.most_common()))
    flagged = [d for d, a in zip(newer, given) if a == "critical"]
    correct = sum(d["severity"] == "critical" for d in flagged)
    print(f"  The copilot called {len(flagged)} defects critical, and {correct} of them were.")
    print("\nCritical defects the copilot called medium or low")
    for defect, answer in zip(newer, given):
        if defect["severity"] == "critical" and answer in ("medium", "low"):
            print(f"    {defect['id']} ({answer}): {defect['title'][:75]}")


def main():
    older, newer = load("older"), load("newer")
    numbers = load_numbers(older + newer)
    share = choose_share(older, numbers[: len(older)])
    keyword, meaning = compare(older, newer, numbers)
    show("Keyword baseline", evaluate(older, newer, lambda *_: keyword))
    show("Meaning only", evaluate(older, newer, lambda *_: meaning))
    mixed = mix(keyword, meaning, share)
    show(f"Both, meaning counts {share:.0%}", evaluate(older, newer, lambda *_: mixed))
    final = evaluate(older, newer, lambda *_: mixed, CUTOFF)
    missed = show(f"The copilot: both, unsure below {CUTOFF}", final)
    print(f"  Says unsure: {final['unsure']:.1%} of defects")
    print(f"  Suggestions shown per defect: {final['shown_per_defect']:.2f}")
    for defect in missed:
        print(f"    {defect['id']}: {defect['title'][:80]}")
    show_labels(older, newer, keyword, mixed)


if __name__ == "__main__":
    main()
