"""Keyword search (TF-IDF): finds past defects that share words with a new one.

This is the simple baseline that the smarter method has to beat.
"""

from sklearn.feature_extraction.text import TfidfVectorizer


def defect_text(defect):
    """The words we search on: title and description together."""
    return f"{defect['title']} {defect['description']}"


class KeywordSearch:
    def __init__(self, learn_from):
        """Learn from past defects which words are common and which are rare."""
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.vectorizer.fit(defect_text(d) for d in learn_from)

    def scores(self, new_defects, past_defects):
        """Score every pair from 0 (no shared words) to 1 (same words)."""
        new = self.vectorizer.transform(defect_text(d) for d in new_defects)
        past = self.vectorizer.transform(defect_text(d) for d in past_defects)
        return (new @ past.T).toarray()
