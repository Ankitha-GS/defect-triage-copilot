"""Tests for finding people's names before data goes online."""

import pytest

from scripts.find_names import possible_names


@pytest.mark.parametrize("text", [
    "I talked to Andrew about this",
    "Bryan Green found it",
    "hi steve, it crashes",
    "See Darins comment",
    "With the help of three people on IRC",
])
def test_names_are_found(text):
    assert possible_names(text)


@pytest.mark.parametrize("text", [
    "Crash on Mac and Sun Java since May",
    "org.eclipse.John.run(Thread.java:12)",
    "Will not open the Manual",
])
def test_ordinary_and_technical_words_are_kept(text):
    assert possible_names(text) == []
