"""Find defects that may contain a person's name, so they are never put online.

It uses a free list of common first names. It is careful rather than exact: a
defect with a possible name is left out, even if the word means something else.
"""

import re
from pathlib import Path

import names

# First names that are far more often ordinary or technical words in this data.
NOT_PEOPLE = {
    "Mac", "Sun", "Jan", "May", "June", "August", "Will", "Manual", "German",
    "Long", "Major", "Max", "Ruby", "Numbers", "Darwin", "Rich", "Mark", "Many",
    "So", "An", "See", "In", "Tab", "Star", "Page", "Dot", "Bar", "Tiny", "Else",
}
# Names of Eclipse developers seen in the data that the list does not have.
ALSO_PEOPLE = {
    "Dani", "Szymon", "Tomasz", "Pawel", "Boris", "Markus", "Remy", "Silenio",
    "Bogdan", "Krzysztof", "Darin", "Curtis", "Oleg", "Prakash", "Raksha",
    "Gergely", "Tomer", "Mik", "Enrico", "Nikolay", "Philippe", "Fredieric", "Pascal",
}
WORD = re.compile(r"(?<![\w.$/@\\])([A-Z][a-z]+)(?![\w(/$\\]|\.\w)")
AFTER_GREETING = re.compile(
    r"\b(?:[Hh]i|[Hh]ello|[Dd]ear|[Tt]hanks to|[Tt]alked to|[Aa]ccording to|[Rr]eported by|[Hh]elp of)\s+([A-Za-z]+)"
)


def load_first_names():
    folder = Path(names.__file__).parent
    found = set(ALSO_PEOPLE)
    for file in ("dist.male.first", "dist.female.first"):
        for line in (folder / file).read_text().splitlines()[:1300]:
            found.add(line.split()[0].capitalize())
    return found - NOT_PEOPLE


FIRST_NAMES = load_first_names()


def possible_names(text):
    """Return the words in a text that may be people's names."""
    words = WORD.findall(text) + [w.capitalize() for w in AFTER_GREETING.findall(text)]
    if re.search(r"\bon IRC\b", text):  # chat nicknames often follow
        words.append("IRC")
    # "Darins" is how this data writes "Darin's"
    return sorted({w for w in words if w in FIRST_NAMES or w.removesuffix("s") in FIRST_NAMES or w == "IRC"})
