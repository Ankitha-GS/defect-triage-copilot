"""Make every suggestion for new defects: duplicates, severity and team."""

import numpy as np

from app.duplicates import mix, suggest_duplicates
from app.keyword_search import KeywordSearch
from app.similar import severity_weights, suggest_label


class Past:
    """The past defects, prepared once so that each new defect is checked quickly."""

    def __init__(self, defects):
        self.defects = defects
        self.numbers = np.array([d.pop("numbers") for d in defects], dtype=np.float32)
        self.keyword = KeywordSearch(defects) if defects else None
        self.words = self.keyword.words(defects) if defects else None


def suggest_all(new_defects, others, past, meaning):
    """Compare each new defect with every defect reported before it.

    others holds every defect that is not a past one, in the order of
    reporting, including the new ones. Past defects always come first.
    """
    keyword = past.keyword or KeywordSearch(others)
    new_words = keyword.words(new_defects)
    word_scores = (new_words @ keyword.words(others).T).toarray()
    new_numbers = np.array([d["numbers"] for d in new_defects])
    meaning_scores = new_numbers @ np.array([d["numbers"] for d in others]).T
    if past.defects:
        word_scores = np.hstack([(new_words @ past.words.T).toarray(), word_scores])
        meaning_scores = np.hstack([new_numbers @ past.numbers.T, meaning_scores])
    all_scores = mix(word_scores, meaning_scores)
    weights = severity_weights(past.defects + others)

    suggestions = []
    for row, new in enumerate(new_defects):
        earlier = past.defects + [d for d in others if d["id"] < new["id"]]
        scores = all_scores[row][: len(earlier)]
        suggestions += suggest_duplicates(new, earlier, scores, keyword, meaning)
        suggestions.append(suggest_label(new, "severity", earlier, scores, weights))
        suggestions.append(suggest_label(new, "team", earlier, scores))
    return suggestions
