"""Keyword search (TF-IDF): finds past defects that share words with a new one.

On its own, this is the simple baseline. The copilot mixes it with meaning.
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


def defect_text(defect):
    """The words we search on: title and description together."""
    return f"{defect['title']} {defect['description']}"


class KeywordSearch:
    def __init__(self, learn_from):
        """Learn from past defects which words are common and which are rare."""
        self.vectorizer = TfidfVectorizer(stop_words="english")
        try:
            self.vectorizer.fit(defect_text(d) for d in learn_from)
        except ValueError:  # the defects have no useful words at all
            self.vectorizer.fit(["defect"])

    def words(self, defects):
        """One row for each defect: how much each word matters in it."""
        return self.vectorizer.transform(defect_text(d) for d in defects)

    def scores(self, new_defects, past_defects):
        """Score every pair from 0 (no shared words) to 1 (same words)."""
        return (self.words(new_defects) @ self.words(past_defects).T).toarray()

    def shared_words(self, new, past, how_many=5):
        """The words both defects use, most telling first."""
        rows = self.words([new, past])
        both = rows[0].multiply(rows[1]).tocoo()  # only words that are in both
        names = self.vectorizer.get_feature_names_out()
        order = np.argsort(-both.data, kind="stable")[:how_many]
        return [str(names[both.col[i]]) for i in order]
