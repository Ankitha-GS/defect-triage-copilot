"""Prepare the public defect data.

Steps: download, join by defect id, clean personal details, link duplicates,
then split by date. Run it with:  python -m scripts.prepare_data
"""

import csv
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

# The long codes fix the exact version, so everyone gets the same data.
DEFECTS_URL = (
    "https://raw.githubusercontent.com/logpai/bughub/"
    "76d33067f91813690e01ae37b4790e631c5081f4/EclipsePlatform/eclipse_platform.zip"
)
SEVERITY_URL = (
    "https://raw.githubusercontent.com/ansymo/msr2013-bug_dataset/"
    "f5084232f88b1b92d60c8492be5f0737fac320f7/data/v02/eclipse/severity.json"
)

FIRST_DAY = "2007-01-01"  # older defects are left out to suit free hosting
SPLIT_DAY = "2010-01-01"  # before this: build with it. From this day: test with it

RAW = Path("data/raw")
OUT = Path("data/processed")
COLUMNS = [
    "id", "title", "description", "app_version",
    "severity", "team", "duplicate_of", "created_at",
]

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
USER_FOLDER = re.compile(r"(?i)([\\/](?:users|home|documents and settings)[\\/])[^\\/\s;:\"']+")
AUTHOR = re.compile(r"(?i)(@author)[ \t]+[^;\n*]+")


def clean_text(text):
    """Remove email addresses, and names found in folders and author tags."""
    text = EMAIL.sub("[email]", text)
    text = USER_FOLDER.sub(r"\1[user]", text)
    text = AUTHOR.sub(r"\1 [name]", text)
    return text.strip()


def clean_team(component):
    """Drop notes in brackets: 'Update (deprecated ...)' becomes 'Update'."""
    return component.split("(")[0].strip()


def link_duplicates(defects, links):
    """Point each duplicate at the earliest report of the same problem.

    links maps a defect id to the id it was marked a duplicate of.
    Reports joined by any chain of links form one group.
    """
    parent = {}

    def find(item):
        parent.setdefault(item, item)
        while parent[item] != item:
            item = parent[item]
        return item

    for duplicate, original in links.items():
        parent[find(duplicate)] = find(original)

    first = {}
    for defect in sorted(defects, key=lambda d: (d["created_at"], int(d["id"]))):
        group = find(defect["id"])
        defect["duplicate_of"] = first.get(group, "")
        first.setdefault(group, defect["id"])


def split_by_date(defects, split_day=SPLIT_DAY):
    """Return (older, newer). Newer defects are only ever used for testing."""
    older = [d for d in defects if d["created_at"] < split_day]
    newer = [d for d in defects if d["created_at"] >= split_day]
    return older, newer


def build_defects(rows, severities, first_day=FIRST_DAY):
    """Join the two sources and keep only usable defects."""
    defects, links = [], {}
    for row in rows:
        defect_id = row["Issue_id"].strip()
        original = row["Duplicated_issue"].strip().split(".")[0]
        if original:
            links[defect_id] = original
        created = row["Created_time"][:10]
        if created < first_day or defect_id not in severities:
            continue
        severity = severities[defect_id][-1]["what"]  # the last value is the final one
        if severity == "enhancement":  # a feature request, not a defect
            continue
        defects.append({
            "id": defect_id,
            "title": clean_text(row["Title"]),
            "description": clean_text(row["Description"]),
            "app_version": row["Version"].strip(),
            "severity": severity,
            "team": clean_team(row["Component"]),
            "created_at": created,
        })
    link_duplicates(defects, links)
    return defects


def download(url, path):
    """Download a file once and keep it."""
    if not path.exists():
        print("Downloading", path.name)
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(url, part)
        part.rename(path)
    return path


def save(defects, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(defects)


def main():
    csv.field_size_limit(sys.maxsize)
    archive = zipfile.ZipFile(download(DEFECTS_URL, RAW / "eclipse_platform.zip"))
    text = io.TextIOWrapper(
        archive.open("eclipse_platform.csv"), encoding="utf-8", errors="replace"
    )
    severity_file = download(SEVERITY_URL, RAW / "severity.json")
    severities = json.loads(severity_file.read_text())["severity"]

    defects = build_defects(csv.DictReader(text), severities)
    older, newer = split_by_date(defects)
    for name, part in (("older", older), ("newer", newer)):
        save(part, OUT / f"{name}.csv")
        duplicates = sum(bool(d["duplicate_of"]) for d in part)
        critical = sum(d["severity"] in ("critical", "blocker") for d in part)
        print(f"{name}: {len(part)} defects, {duplicates} duplicates, {critical} critical")


if __name__ == "__main__":
    main()
