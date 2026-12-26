"""Suggest likely duplicates, with the reason, or say "unsure".

This file only recommends. It never changes a defect.
"""

import re

import numpy as np

from app.keyword_search import KeywordSearch

TOP = 3  # how many possible duplicates we show
CUTOFF = 0.5  # a match that scores below this is too weak to show
MEANING_SHARE = 0.75  # meaning counts 75%, shared words 25%
MOST_PARTS = 6  # how many sentences of each defect we compare


def mix(keyword_scores, meaning_scores, share=MEANING_SHARE):
    """Combine both scores. share is how much the meaning score counts."""
    return (1 - share) * keyword_scores + share * meaning_scores


def top_matches(scores, how_many=TOP, cutoff=0.0):
    """Positions of the best scores, best first, leaving out weak ones."""
    order = np.argsort(-np.asarray(scores), kind="stable")[:how_many]
    return [int(i) for i in order if scores[i] >= cutoff]


def split_parts(defect):
    """The title and the first sentences of the description."""
    sentences = re.split(r"(?<=[.!?])\s+|[;\n]+", defect["description"])
    parts = [defect["title"]] + [s.strip()[:300] for s in sentences if len(s.split()) >= 3]
    return parts[:MOST_PARTS]


def closest_parts(new, past, meaning):
    """Find the sentence in each defect that is most like one in the other."""
    new_parts, past_parts = split_parts(new), split_parts(past)
    numbers = meaning.numbers_of_texts(new_parts + past_parts)
    scores = numbers[: len(new_parts)] @ numbers[len(new_parts):].T
    row, column = np.unravel_index(scores.argmax(), scores.shape)
    return new_parts[row], past_parts[column]


def suggest_duplicates(new_defects, all_defects, meaning):
    """Return the suggestions for each new defect.

    all_defects is in the order of reporting and includes the new ones. Each
    defect has its "numbers". A defect is only compared with earlier ones.
    """
    keyword = KeywordSearch(all_defects)
    keyword_scores = keyword.scores(new_defects, all_defects)
    numbers = np.array([d["numbers"] for d in all_defects])
    suggestions = []

    for row, new in enumerate(new_defects):
        earlier = [i for i, d in enumerate(all_defects) if d["id"] < new["id"]]
        if not earlier:
            suggestions.append(unsure(new, "There are no earlier defects to compare with."))
            continue
        scores = mix(keyword_scores[row][earlier], numbers[earlier] @ new["numbers"])
        matches = top_matches(scores, cutoff=CUTOFF)
        if not matches:
            reason = f"No earlier defect is similar enough. The best match scored {scores.max():.2f}, and {CUTOFF} is needed."
            suggestions.append(unsure(new, reason))
        for match in matches:
            past = all_defects[earlier[match]]
            words = keyword.shared_words(new, past)
            new_part, past_part = closest_parts(new, past, meaning)
            suggestions.append({
                "defect_id": new["id"], "type": "duplicate", "value": str(past["id"]),
                "score": float(scores[match]), "unsure": False,
                "reason": f"Shared words: {', '.join(words)}." if words
                          else "Different words, but a similar meaning.",
                "new_part": new_part, "past_part": past_part,
            })
    return suggestions


def unsure(defect, reason):
    return {
        "defect_id": defect["id"], "type": "duplicate", "value": None, "score": None,
        "unsure": True, "reason": reason, "new_part": None, "past_part": None,
    }
