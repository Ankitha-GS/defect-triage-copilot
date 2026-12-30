"""Find defects that may contain a person's name, so they are never put online.

It uses a free list of common first names. It is careful rather than exact: a
defect with a possible name is left out, even if the word means something else.
"""

import re  # tool for finding patterns in text
from pathlib import Path  # work with file and folder paths

import names  # free library with lists of common first names

# First names that are far more often ordinary or technical words in this data.
NOT_PEOPLE = {  # words we must not treat as names
    "Mac", "Sun", "Jan", "May", "June", "August", "Will", "Manual", "German",  # such as Mac (the computer) and May (the month)
    "Long", "Major", "Max", "Ruby", "Numbers", "Darwin", "Rich", "Mark", "Many",  # such as Ruby (a language) and Mark (to mark text)
    "So", "An", "See", "In", "Tab", "Star", "Page", "Dot", "Bar", "Tiny", "Else",  # such as Tab and Page
}  # end of the list
# Names of Eclipse developers seen in the data that the list does not have.
ALSO_PEOPLE = {  # names we add by hand
    "Dani", "Szymon", "Tomasz", "Pawel", "Boris", "Markus", "Remy", "Silenio",  # found while reading the data
    "Bogdan", "Krzysztof", "Darin", "Curtis", "Oleg", "Prakash", "Raksha",  # found while reading the data
    "Gergely", "Tomer", "Mik", "Enrico", "Nikolay", "Philippe", "Fredieric", "Pascal",  # found while reading the data
}  # end of the list
WORD = re.compile(r"(?<![\w.$/@\\])([A-Z][a-z]+)(?![\w(/$\\]|\.\w)")  # a word with a capital letter that is not part of code or a file path
AFTER_GREETING = re.compile(  # a word that comes after a greeting or similar
    r"\b(?:[Hh]i|[Hh]ello|[Dd]ear|[Tt]hanks to|[Tt]alked to|[Aa]ccording to|[Rr]eported by|[Hh]elp of)\s+([A-Za-z]+)"  # such as 'hi steve' or 'talked to Andrew'
)  # end of the pattern


# FUNCTION load_first_names: builds one list of first names to look for.
def load_first_names():
    folder = Path(names.__file__).parent  # the folder where the names library keeps its lists
    found = set(ALSO_PEOPLE)  # start with the names we added by hand
    for file in ("dist.male.first", "dist.female.first"):  # one list of male names, one of female names
        for line in (folder / file).read_text().splitlines()[:1300]:  # read the 1,300 most common names in each
            found.add(line.split()[0].capitalize())  # take the name and write it as 'Andrew', not 'ANDREW'
    return found - NOT_PEOPLE  # remove the ordinary words, such as Mac


FIRST_NAMES = load_first_names()  # make the list once, when the file is loaded


# FUNCTION possible_names: gives the words in a text that may be names. An empty list means none found.
# Example: 'I talked to Andrew' gives ['Andrew'].
def possible_names(text):
    """Return the words in a text that may be people's names."""
    words = WORD.findall(text) + [w.capitalize() for w in AFTER_GREETING.findall(text)]  # collect every word that could be a name
    if re.search(r"\bon IRC\b", text):  # chat nicknames often follow
        words.append("IRC")  # add a warning mark, so this defect is left out
    # "Darins" is how this data writes "Darin's"
    return sorted({w for w in words if w in FIRST_NAMES or w.removesuffix("s") in FIRST_NAMES or w == "IRC"})  # keep only words on our list, in order, without repeats
