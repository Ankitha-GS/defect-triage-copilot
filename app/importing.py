"""Read defects from a CSV file."""

import csv
import io

from app.cleaning import clean_text

FIELDS = ("title", "description", "app_version", "device", "steps")


class ImportProblem(Exception):
    """The file cannot be used. The message tells the user why."""


def read_defects(content):
    """Turn the bytes of a CSV file into cleaned defects."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ImportProblem("The file is not a UTF-8 text file.")
    if "\x00" in text:
        raise ImportProblem("The file is not a CSV file.")

    try:
        reader = csv.DictReader(io.StringIO(text))
        if "title" not in (reader.fieldnames or []):
            raise ImportProblem("The file needs a column called 'title'.")
        rows = list(reader)
    except csv.Error:
        raise ImportProblem("The file is not a valid CSV file.")

    defects = [{f: clean_text(row.get(f) or "") for f in FIELDS} for row in rows]
    for line, defect in enumerate(defects, start=1):
        if not defect["title"]:
            raise ImportProblem(f"Defect {line} has no title. Nothing was imported.")
    if not defects:
        raise ImportProblem("The file has no defects.")
    return defects
