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
            self.vectorizer = None

    def scores(self, new_defects, past_defects):
        """Score every pair from 0 (no shared words) to 1 (same words)."""
        if self.vectorizer is None:
            return np.zeros((len(new_defects), len(past_defects)))
        new = self.vectorizer.transform(defect_text(d) for d in new_defects)
        past = self.vectorizer.transform(defect_text(d) for d in past_defects)
        return (new @ past.T).toarray()

    def shared_words(self, new, past, how_many=5):
        """The words both defects use, most telling first."""
        if self.vectorizer is None:
            return []
        both = self.vectorizer.transform([defect_text(new), defect_text(past)]).toarray()
        strength = both[0] * both[1]
        names = self.vectorizer.get_feature_names_out()
        return [str(names[i]) for i in np.argsort(-strength)[:how_many] if strength[i] > 0]
