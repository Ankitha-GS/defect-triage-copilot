"""Tests for meaning search. A stand-in model keeps them fast and offline."""

import numpy as np

from app.meaning_search import MAX_LETTERS, MeaningSearch
from scripts.evaluate import mix


class StandInModel:
    """Gives fixed numbers: crashes point one way, everything else another."""

    def __init__(self):
        self.seen = []

    def embed(self, texts, batch_size):
        self.seen += texts
        for text in texts:
            yield [3.0, 0.0] if "crash" in text or "closes" in text else [0.0, 5.0]


def defect(title, description=""):
    return {"title": title, "description": description}


def test_same_meaning_scores_higher_than_a_different_one():
    numbers = MeaningSearch(StandInModel()).numbers(
        [defect("app closes"), defect("crash on pay"), defect("font too small")]
    )
    scores = numbers @ numbers.T
    assert scores[0, 1] == 1
    assert scores[0, 2] == 0


def test_long_text_is_shortened():
    model = StandInModel()
    MeaningSearch(model).numbers([defect("crash", "x" * 9000)])
    assert len(model.seen[0]) == MAX_LETTERS


def test_mix_uses_both_scores():
    assert mix(np.array([1.0]), np.array([0.0]), 0.25)[0] == 0.75
