"""Remove personal details from defect text."""

import re  # tool for finding patterns in text

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")  # looks like: letters @ letters . letters
USER_FOLDER = re.compile(r"(?i)([\\/](?:users|home|documents and settings)[\\/])[^\\/\s;:\"']+")  # the name after /users/ or /home/ in a folder path
AUTHOR = re.compile(r"(?i)(@author)[ \t]+[^;\n*]+")  # the name written after the word @author


# FUNCTION clean_text: hides emails and some names. Used on the public data and on every new report.
# Example: 'Mail ann@example.com' becomes 'Mail [email]'.
def clean_text(text):
    """Remove email addresses, and names found in folders and author tags."""
    text = EMAIL.sub("[email]", text)  # replace every email address with [email]
    text = USER_FOLDER.sub(r"\1[user]", text)  # keep the folder path, replace only the name
    text = AUTHOR.sub(r"\1 [name]", text)  # keep '@author', replace only the name
    return text.strip()  # remove spaces at both ends and give the text back
