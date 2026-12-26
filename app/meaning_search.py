"""Meaning search: a small language model that runs on our own computer.

The model turns text into 384 numbers. Texts with a similar meaning get
similar numbers, even when they use different words.
"""

from functools import lru_cache

import numpy as np

from app.keyword_search import defect_text

MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # the Dockerfile downloads the same one
MAX_LETTERS = 1500  # the model only reads the start of a long text


class MeaningSearch:
    def __init__(self, model=None):
        if model is None:
            from fastembed import TextEmbedding

            model = TextEmbedding(MODEL)  # downloaded once, then kept
        self.model = model

    def numbers_of_texts(self, texts):
        """Turn each text into its row of numbers, scaled to length 1."""
        short = [text[:MAX_LETTERS] for text in texts]
        rows = np.array(list(self.model.embed(short, batch_size=32)), dtype=np.float32)
        return rows / np.linalg.norm(rows, axis=1, keepdims=True)

    def numbers(self, defects):
        return self.numbers_of_texts([defect_text(d) for d in defects])


@lru_cache
def get_meaning_search():
    """Load the model the first time it is needed, then keep it."""
    return MeaningSearch()
