"""Prepare the public defect data.

Steps: download, join by defect id, clean personal details, link duplicates,
then split by date. Run it with:  python -m scripts.prepare_data
"""

import csv  # read and write CSV files (tables)
import io  # turn raw file data into readable text
import json  # read JSON files
import sys  # ask Python about its own limits
import urllib.request  # download files from the internet
import zipfile  # open zip files
from pathlib import Path  # work with file and folder paths

from app.cleaning import clean_text  # our own function that removes emails and names

# The long codes fix the exact version, so everyone gets the same data.
DEFECTS_URL = (  # web address of the defects file
    "https://raw.githubusercontent.com/logpai/bughub/"  # first half of the address
    "76d33067f91813690e01ae37b4790e631c5081f4/EclipsePlatform/eclipse_platform.zip"  # second half; the long code fixes the version
)  # end of the address
SEVERITY_URL = (  # web address of the severity file
    "https://raw.githubusercontent.com/ansymo/msr2013-bug_dataset/"  # first half of the address
    "f5084232f88b1b92d60c8492be5f0737fac320f7/data/v02/eclipse/severity.json"  # second half; the long code fixes the version
)  # end of the address

FIRST_DAY = "2007-01-01"  # older defects are left out to suit free hosting
SPLIT_DAY = "2010-01-01"  # before this: build with it. From this day: test with it

# The six levels in the data become the four we use.
LEVELS = {  # left: the word in the data, right: our word
    "blocker": "critical", "critical": "critical", "major": "high",  # the three most serious levels
    "normal": "medium", "minor": "low", "trivial": "low",  # the three less serious levels
}  # end of the table

RAW = Path("data/raw")  # folder for the downloaded files
OUT = Path("data/processed")  # folder for the finished files
COLUMNS = [  # the columns of the finished table, in order
    "id", "title", "description", "app_version",  # what the defect is
    "severity", "team", "duplicate_of", "created_at",  # what is known about it
]  # end of the list


# FUNCTION clean_team: tidies a component name so it can be used as a team name.
def clean_team(component):
    """Drop notes in brackets: 'Update (deprecated ...)' becomes 'Update'."""
    return component.split("(")[0].strip()  # cut at the first '(', keep the first piece, remove spaces


# FUNCTION link_duplicates: finds all reports of the same problem and points them to the
# first one. Example: 3 is a copy of 2, and 2 is a copy of 1. Then 2 and 3 both point to 1.
def link_duplicates(defects, links):
    """Point each duplicate at the earliest report of the same problem.

    links maps a defect id to the id it was marked a duplicate of.
    Reports joined by any chain of links form one group.
    """
    parent = {}  # remembers which defect points to which

    def find(item):  # small helper: finds the head of a group
        parent.setdefault(item, item)  # a defect we have not seen yet is its own head
        while parent[item] != item:  # while it points to a different defect...
            item = parent[item]  # ...move to that defect
        return item  # it points to itself, so it is the head

    for duplicate, original in links.items():  # go through every 'is a copy of' link
        parent[find(duplicate)] = find(original)  # put both defects in one group

    first = {}  # remembers the first defect of each group
    for defect in sorted(defects, key=lambda d: (d["created_at"], int(d["id"]))):  # go from the oldest defect to the newest
        group = find(defect["id"])  # find which group this defect is in
        defect["duplicate_of"] = first.get(group, "")  # point to the group's first defect; empty if there is none yet
        first.setdefault(group, defect["id"])  # if the group has no first defect yet, it is this one


# FUNCTION split_by_date: separates old defects (for building) from new ones (for testing).
def split_by_date(defects, split_day=SPLIT_DAY):
    """Return (older, newer). Newer defects are only ever used for testing."""
    older = [d for d in defects if d["created_at"] < split_day]  # keep defects from before the split day
    newer = [d for d in defects if d["created_at"] >= split_day]  # keep defects from the split day or later
    return older, newer  # give back both lists


# FUNCTION build_defects: joins the two datasets by id, skips what we cannot use, and cleans the rest.
def build_defects(rows, severities, first_day=FIRST_DAY):
    """Join the two sources and keep only usable defects."""
    defects, links = [], {}  # an empty list for defects, an empty table for links
    for row in rows:  # go through the defects one by one
        defect_id = row["Issue_id"].strip()  # take the defect's id, without spaces
        original = row["Duplicated_issue"].strip().split(".")[0]  # id it is a copy of; '236524.0' becomes '236524'
        if original:  # if it is a copy of another defect...
            links[defect_id] = original  # ...remember that link
        created = row["Created_time"][:10]  # keep only the date, such as 2009-01-12
        if created < first_day or defect_id not in severities:  # too old, or no severity with the same id?
            continue  # then skip it; this is where the two datasets are joined
        severity = severities[defect_id][-1]["what"]  # the last value is the final one
        if severity == "enhancement":  # a feature request, not a defect
            continue  # skip it
        defects.append({  # add one finished defect to the list
            "id": defect_id,  # its id
            "title": clean_text(row["Title"]),  # its title, without personal details
            "description": clean_text(row["Description"]),  # its description, without personal details
            "app_version": row["Version"].strip(),  # the app version it was found in
            "severity": LEVELS[severity],  # its severity, in our four levels
            "team": clean_team(row["Component"]),  # its component, which we use as the team
            "created_at": created,  # the date it was reported
        })  # end of this defect
    link_duplicates(defects, links)  # point every duplicate at the first report
    return defects  # give back the finished list


# FUNCTION download: gets a file from the internet, but only the first time.
def download(url, path):
    """Download a file once and keep it."""
    if not path.exists():  # only if we do not have the file yet
        print("Downloading", path.name)  # tell the user what is happening
        path.parent.mkdir(parents=True, exist_ok=True)  # make the folder if it does not exist
        part = path.with_suffix(".part")  # a temporary name, used while downloading
        urllib.request.urlretrieve(url, part)  # download the file to the temporary name
        part.rename(path)  # rename it when complete, so half a file is never used
    return path  # give back where the file is


# FUNCTION save: writes a list of defects to a CSV file.
def save(defects, path):
    path.parent.mkdir(parents=True, exist_ok=True)  # make the folder if it does not exist
    with path.open("w", newline="", encoding="utf-8") as file:  # open the file for writing; it closes by itself
        writer = csv.DictWriter(file, fieldnames=COLUMNS)  # a writer that knows our columns
        writer.writeheader()  # write the column names first
        writer.writerows(defects)  # write one row for each defect


# FUNCTION main: runs every step in order: download, join and clean, split, save, count.
def main():
    csv.field_size_limit(sys.maxsize)  # allow very long descriptions
    archive = zipfile.ZipFile(download(DEFECTS_URL, RAW / "eclipse_platform.zip"))  # download the zip file and open it
    text = io.TextIOWrapper(  # read the table inside the zip as text
        archive.open("eclipse_platform.csv"), encoding="utf-8", errors="replace"  # replace unreadable characters instead of stopping
    )  # end of opening the table
    severity_file = download(SEVERITY_URL, RAW / "severity.json")  # download the severity file
    severities = json.loads(severity_file.read_text())["severity"]  # read it and take the part called 'severity'

    defects = build_defects(csv.DictReader(text), severities)  # join, clean and link everything
    older, newer = split_by_date(defects)  # split into building and testing defects
    for name, part in (("older", older), ("newer", newer)):  # do the same for both lists
        save(part, OUT / f"{name}.csv")  # save as older.csv or newer.csv
        duplicates = sum(bool(d["duplicate_of"]) for d in part)  # count the duplicates
        critical = sum(d["severity"] == "critical" for d in part)  # count the critical defects
        print(f"{name}: {len(part)} defects, {duplicates} duplicates, {critical} critical")  # show the totals


if __name__ == "__main__":  # when this file is run directly...
    main()  # ...start here
