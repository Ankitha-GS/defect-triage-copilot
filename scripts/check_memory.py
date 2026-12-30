"""Check that keyword search and the language model fit in 512 MB together.

Run it with:  python -m scripts.check_memory
"""

import resource  # asks the computer how much memory this program has used

import app.main  # noqa: F401  (counts the web app too)
from app.keyword_search import KeywordSearch  # our word comparison
from app.meaning_search import MeaningSearch  # our language model
from scripts.evaluate import load  # reads the prepared defects

LIMIT = 512  # the free server's memory, in MB


# FUNCTION used: gives the most memory this program has needed so far, in MB.
def used():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # the most memory used so far; / 1024 turns KB into MB


# FUNCTION main: loads the heavy parts one by one and shows the memory after each.
def main():
    older = load("older")  # read the 14,888 older defects
    KeywordSearch(older)  # prepare the word comparison with all of them
    print(f"With keyword search:       {used():.0f} MB at most")  # show the memory used so far
    MeaningSearch().numbers(older[:1])  # load the language model and use it on one defect
    print(f"With the language model:   {used():.0f} MB at most")  # show the memory used now
    print("Fits" if used() < LIMIT else "Too big", f"for the {LIMIT} MB limit")  # say whether it is under the limit


if __name__ == "__main__":  # when this file is run directly...
    main()  # ...start here
