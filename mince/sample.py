"""A small made-up workbook in the old sheet's layout, for tests and the self-test.

It covers each case the importer handles: no names, regular names and twists, a group
note, a line-count mismatch, names without descriptions, a blank (unchecked) host, an
episode with two labels, a chosen-description conflict, and linked collections.
"""

import datetime as dt
from pathlib import Path

import openpyxl

from .importer import COLLECTIONS_SHEET, NAMES_SHEET

NAMES_HEADER = (
    "Episode #", "Episode Name", "Synopsis", "Release Date", "Names for Bob",
    "Descriptions for Bob", "Names for Andy", "Descriptions for Andy", None, "Bob's name",
    "Bob description", "Andy's name", "Andy description",
)
type Cell = str | float | dt.datetime | None

# label, title, synopsis, date, (Bob names, descriptions, chosen, chosen description),
# (the same for Andy)
EPISODES: list[tuple[Cell, str, str, dt.datetime, tuple[Cell, ...], tuple[Cell, ...]]] = [
    (1.0, "First Show", "Introductions.", dt.datetime(2016, 3, 9),
     ("-", "-", "-", "-"), ("-", "-", "-", "-")),
    (12.0, "Twelve", "A  synopsis\nwith odd   spacing. ", dt.datetime(2016, 5, 25),
     ("Honky Tonk", "Sad and country", "Honky Tonk", "Sad and country"),
     ("A Pasty\nA Pebble", "-\nRound and smooth ", "-", "-")),
    (21.0, "Twenty-One", "", dt.datetime(2016, 7, 29),
     ("Honky Tonk", "-", "Honky Tonk", "-"),
     ("Ronnie Hot Dogs\nRonnie Hotpot", "-\nA stew", "Ronnie Hotpot", "A stew")),
    (22.0, "Twenty-Two", "", dt.datetime(2016, 8, 4),
     ("-", "-", "-", "-"),
     ("Breezy One\nBreezy Two\nRonnie Hot Dog", "Light and breezy names today",
      "Breezy Two", "Light and breezy names today")),
    (27.0, "Twenty-Seven", "", dt.datetime(2016, 9, 23),
     ("-", "-", "-", "-"),
     ("Mr. Conker\nThe Horse Chestnut\nHot Dog Ron", "Looks like a conker\n-",
      "Hot Dog Ron", "-")),
    (40.0, "Forty", "", dt.datetime(2017, 2, 18),
     ("Long Name", "Long description (with extra)", "Long Name", "Long description"),
     ("-", "-", "-", "-")),
    ("P1", "Loft Dogs", "Patreon one.", dt.datetime(2019, 4, 24),
     ("Loft\nDog", None, None, None), (None, None, None, None)),
    ("104 (P13)", "Both Feeds", "Mince and Parsnips.", dt.datetime(2020, 4, 28),
     ("-", "-", "-", "-"), ("-", "-", "-", "-")),
]

COLLECTIONS: list[tuple[str, dt.datetime, str]] = [
    ("A Christmas Gift To You AKA Mince 36", dt.datetime(2016, 12, 25), "Songs."),
    ("The Beardsley Collection Vol. 1", dt.datetime(2019, 4, 19), "Beardsley bits. "),
    ("A Song Collection Vol. 1", dt.datetime(2020, 1, 1), "More songs."),
]


def make_sample_workbook(path: Path) -> None:
    workbook = openpyxl.Workbook()
    names = workbook.active
    assert names is not None
    names.title = NAMES_SHEET
    names.append(list(NAMES_HEADER))
    for label, title, synopsis, date, bob, andy in EPISODES:
        names.append([label, title, synopsis, date, bob[0], bob[1], andy[0], andy[1],
                      f"Mince {label}: {title}", bob[2], bob[3], andy[2], andy[3]])
    collections = workbook.create_sheet(COLLECTIONS_SHEET)
    collections.append(["Collection Title", "Release Date", "Synopsis", "Timestamp",
                        "Story Description"])
    for title, date, synopsis in COLLECTIONS:
        collections.append([title, date, synopsis, None, None])
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
