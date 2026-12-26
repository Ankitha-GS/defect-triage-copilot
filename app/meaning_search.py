"""Meaning search: a small language model that runs on our own computer.

The model turns text into 384 numbers. Texts with a similar meaning get
similar numbers, even when they use different words.
"""

import numpy as np

from app.keyword_search import defect_text

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
MAX_LETTERS = 1500  # the model only reads the start of a long text


class MeaningSearch:
    def __init__(self, model=None):
        if model is None:
            from fastembed import TextEmbedding

            model = TextEmbedding(MODEL)  # downloaded once, then kept
        self.model = model

    def numbers(self, defects):
        """Turn each defect into its row of numbers, scaled to length 1."""
        texts = [defect_text(d)[:MAX_LETTERS] for d in defects]
        rows = np.array(list(self.model.embed(texts, batch_size=32)), dtype=np.float32)
        return rows / np.linalg.norm(rows, axis=1, keepdims=True)
