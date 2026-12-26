"""Check that keyword search and the language model fit in 512 MB together.

Run it with:  python -m scripts.check_memory
"""

import resource

import app.main  # noqa: F401  (counts the web app too)
from app.keyword_search import KeywordSearch
from app.meaning_search import MeaningSearch
from scripts.evaluate import load

LIMIT = 512


def used():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def main():
    older = load("older")
    KeywordSearch(older)
    print(f"With keyword search:       {used():.0f} MB at most")
    MeaningSearch().numbers(older[:1])
    print(f"With the language model:   {used():.0f} MB at most")
    print("Fits" if used() < LIMIT else "Too big", f"for the {LIMIT} MB limit")


if __name__ == "__main__":
    main()
