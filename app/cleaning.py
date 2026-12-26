"""Remove personal details from defect text."""

import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
USER_FOLDER = re.compile(r"(?i)([\\/](?:users|home|documents and settings)[\\/])[^\\/\s;:\"']+")
AUTHOR = re.compile(r"(?i)(@author)[ \t]+[^;\n*]+")


def clean_text(text):
    """Remove email addresses, and names found in folders and author tags."""
    text = EMAIL.sub("[email]", text)
    text = USER_FOLDER.sub(r"\1[user]", text)
    text = AUTHOR.sub(r"\1 [name]", text)
    return text.strip()
