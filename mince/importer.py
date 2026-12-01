"""`import`: turn the old spreadsheet into the CSV master files (a one-off).

It never guesses: when a sheet row can't be read cleanly, the names are kept, the
uncertain part is left out, and the row is listed in the import report for a decision.
"""

import datetime as dt
import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl
from openpyxl.worksheet.worksheet import Worksheet

from .csvfiles import Row, write_csv
from .model import (
    COLLECTION_COLUMNS,
    EPISODE_COLUMNS,
    NAME_COLUMNS,
    REGULAR_NAME_COLUMNS,
    YES,
)
from .paths import Paths

NAMES_SHEET = "Mince Names"
COLLECTIONS_SHEET = "Collection Timestamps"

# Column positions (counting from 0) in the "Mince Names" sheet.
COL_LABEL, COL_TITLE, COL_SYNOPSIS, COL_DATE = 0, 1, 2, 3
# Per host: names, descriptions, chosen name, chosen description.
HOST_COLUMNS = {"Bob": (4, 5, 9, 10), "Andy": (6, 7, 11, 12)}

# The regular names, and every spelling of them in the sheet.
REGULAR_NAMES = (("Bob", "Honky Tonk"), ("Bob", "Thin Richmond"), ("Andy", "Ronnie Hot Dogs"))
REGULAR_SPELLINGS = {
    ("Bob", "Honky Tonk"): "Honky Tonk",
    ("Bob", "Thin Richmond"): "Thin Richmond",
    ("Andy", "Ronnie Hot Dogs"): "Ronnie Hot Dogs",
    ("Andy", "Ronnie Hot Dog"): "Ronnie Hot Dogs",
    ("Andy", "Hot Dog Ron"): "Ronnie Hot Dogs",
    ("Andy", "Hot Dog Ronnie"): "Ronnie Hot Dogs",
}
# Names that are explicit twists on a regular name (series, label, host, name).
TWISTS = {
    ("Mince", "21", "Andy", "Ronnie Hotpot"): "Ronnie Hot Dogs",
    ("Mince", "23", "Andy", "Ronnie Hot Tits"): "Ronnie Hot Dogs",
    ("Mince", "76", "Andy", "Ronnie Long Legs"): "Ronnie Hot Dogs",
    ("Mince", "76", "Andy", "Ronnie Hard Hats"): "Ronnie Hot Dogs",
    ("Mince", "76", "Andy", "Ronnie Hip Op"): "Ronnie Hot Dogs",
}
# Collections that are also main episodes: collection title -> (series, label, title).
COLLECTION_EPISODES = {
    "A Christmas Gift To You AKA Mince 36": ("Mince", "36", "A Christmas Gift To You"),
    "A Song Collection Vol. 1": ("Mince", "98", "A Song Collection Vol. 1"),
}


class ImportProblem(Exception):
    """Something that stops the import altogether."""


@dataclass
class Report:
    mismatches: list[str] = field(default_factory=list[str])
    chosen_conflicts: list[str] = field(default_factory=list[str])
    notes: list[str] = field(default_factory=list[str])
    other: list[str] = field(default_factory=list[str])

    def needs_decision(self) -> int:
        return len(self.mismatches) + len(self.chosen_conflicts) + len(self.other)

    def text(self) -> str:
        parts = [
            "Import report: rows from the old sheet that need a decision",
            "",
            "Nothing here was guessed. Fix these by hand in the CSV files in data/,",
            "then run `uv run python -m mince build` to check them.",
        ]
        sections = (
            ("Name and description line counts don't match",
             "The names were imported without descriptions, and the host is set to\n"
             "names_only in episodes.csv. Fill in description and chosen in names.csv,\n"
             "put any group note in bob_note/andy_note, then set the status to checked.",
             self.mismatches),
            ("The chosen description differs from the description next to the name",
             "The description from the names column was imported. Edit names.csv if the\n"
             "chosen column's text is the right one.",
             self.chosen_conflicts),
            ("Other things the import left out",
             "", self.other),
            ("Group notes (done automatically; listed only for checking)",
             "One description line covered several names, so it went into\n"
             "bob_note/andy_note and the names have no description.",
             self.notes),
        )
        for title, explanation, items in sections:
            parts += ["", "", f"## {title} ({len(items)})"]
            if explanation:
                parts += ["", explanation]
            parts += ["", *(items or ["None."])]
        return "\n".join(parts) + "\n"


@dataclass
class Imported:
    episodes: list[Row]
    names: list[Row]
    collections: list[Row]
    regular_names: list[Row]
    report: Report


def tidy(value: object) -> str:
    """A one-line cell as clean text: runs of spaces and line breaks become one space."""
    if value is None:
        return ""
    return " ".join(str(value).split())


def cell_lines(value: object) -> list[str] | None:
    """A multi-line cell as its lines, or None for a blank cell."""
    if value is None:
        return None
    text = str(value).replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return None
    return [" ".join(line.split()) for line in text.split("\n")]


def parse_label(raw: object) -> tuple[str, str, str, str]:
    """Sheet label -> (series, label, also_series, also_label)."""
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        if float(raw).is_integer():
            return ("Mince", str(int(raw)), "", "")
    text = tidy(raw)
    if re.fullmatch(r"\d+", text):
        return ("Mince", text, "", "")
    if match := re.fullmatch(r"P(\S+)", text):
        return ("Parsnips", match[1], "", "")
    if match := re.fullmatch(r"(\d+) \(P(\S+)\)", text):
        return ("Mince", match[1], "Parsnips", match[2])
    raise ImportProblem(f"can't read the episode number {raw!r}")


def parse_date(raw: object, where: str) -> str:
    if isinstance(raw, dt.datetime):
        return raw.date().isoformat()
    if isinstance(raw, dt.date):
        return raw.isoformat()
    raise ImportProblem(f"{where}: release date {raw!r} isn't a date")


def _not_blank(lines: list[str] | None) -> bool:
    return lines is not None and lines != ["-"]


def _numbered(lines: list[str] | None, marks: dict[str, str] | None = None) -> list[str]:
    if lines is None:
        return ["    (blank)"]
    marks = marks or {}
    return [f"    {i}. {line}{marks.get(line, '')}" for i, line in enumerate(lines, 1)]


@dataclass
class HostResult:
    status: str
    note: str = ""
    names: list[Row] = field(default_factory=list[Row])


def import_host(series: str, label: str, host: str, cells: tuple[object, ...],
                report: Report, twists_used: set[tuple[str, str, str, str]]) -> HostResult:
    names, descs, chosen, chosen_desc = (cell_lines(c) for c in cells)
    where = f"{series} {label}, {host}"

    if names is None:
        if any(_not_blank(x) for x in (descs, chosen, chosen_desc)):
            report.other.append(f"{where}: the names cell is blank but other cells aren't, "
                                "so it was imported as unchecked and they were left out.")
        return HostResult("unchecked")
    if names == ["-"]:
        if any(_not_blank(x) for x in (descs, chosen, chosen_desc)):
            report.other.append(f"{where}: the names cell is '-' (no names) but other "
                                "cells aren't blank; they were left out.")
        return HostResult("checked")

    status, note = "checked", ""
    descriptions = [""] * len(names)
    if "-" in names or "" in names:
        report.other.append(f"{where}: the names cell has '-' or blank lines among the "
                            "names; those lines were skipped and the host set to "
                            "names_only.")
        names = [n for n in names if n not in ("-", "")]
        status = "names_only"
    elif descs is None:
        status = "names_only"
    elif descs == ["-"]:
        pass
    elif len(descs) == len(names):
        descriptions = ["" if d == "-" else d for d in descs]
    elif len(descs) == 1:
        note = descs[0]
        report.notes.append(f"{where}: {note}")
    else:
        status = "names_only"
        regular_marks = {n: "   [regular name]" for n in names
                         if (host, n) in REGULAR_SPELLINGS}
        report.mismatches.append("\n".join([
            f"{where}: {len(names)} names, {len(descs)} description lines",
            "  names:", *_numbered(names, regular_marks),
            "  description lines:", *_numbered(descs),
            "  chosen name:", *_numbered(chosen),
            "  chosen description:", *_numbered(chosen_desc),
            "",
        ]))

    flags = [False] * len(names)
    if status == "checked" and _not_blank(chosen):
        assert chosen is not None
        for c in chosen:
            if c in names:
                flags[names.index(c)] = True
            else:
                report.other.append(f"{where}: the chosen name {c!r} isn't in the names "
                                    "list, so no name was marked as chosen for it.")
        expected = [descriptions[i] or "-" for i, flag in enumerate(flags) if flag]
        given = chosen_desc or ["-"]
        if expected and given != expected and not (note and given == [note]):
            report.chosen_conflicts.append("\n".join([
                f"{where}: chosen name(s): {', '.join(n for n, f in zip(names, flags) if f)}",
                "  next to the name:", *_numbered(expected),
                "  in the chosen column:", *_numbered(given),
                "",
            ]))
    elif status == "checked" and _not_blank(chosen_desc):
        report.other.append(f"{where}: there's a chosen description but no chosen name; "
                            "it was left out.")
    elif status == "names_only" and descs is None and (_not_blank(chosen)
                                                       or _not_blank(chosen_desc)):
        report.other.append(f"{where}: a chosen name is given but the descriptions aren't "
                            "entered yet, so chosen was left out.")

    rows: list[Row] = []
    for i, name in enumerate(names):
        twist_key = (series, label, host, name)
        if twist_key in TWISTS:
            twists_used.add(twist_key)
        rows.append({
            "series": series, "label": label, "host": host, "order": str(i + 1),
            "name": name,
            "description": descriptions[i] if status == "checked" else "",
            "chosen": YES if flags[i] else "",
            "regular": REGULAR_SPELLINGS.get((host, name), ""),
            "twist_of": TWISTS.get(twist_key, ""),
        })
    return HostResult(status, note, rows)


def _sheet(workbook: openpyxl.Workbook, name: str) -> Worksheet:
    if name not in workbook.sheetnames:
        raise ImportProblem(f"the spreadsheet has no {name!r} tab")
    return workbook[name]


def read_workbook(xlsx: Path) -> Imported:
    with warnings.catch_warnings():
        # The sheet uses an Excel extension openpyxl skips; it holds no data we need.
        warnings.filterwarnings("ignore", message="Unknown extension is not supported")
        workbook = openpyxl.load_workbook(xlsx, data_only=True)
    report = Report()
    twists_used: set[tuple[str, str, str, str]] = set()
    episodes: list[Row] = []
    names_by_episode: dict[tuple[str, str], list[Row]] = {}

    for cells in _sheet(workbook, NAMES_SHEET).iter_rows(min_row=2, values_only=True):
        if not cells or cells[COL_LABEL] is None:
            continue
        cells = tuple(cells) + (None,) * (13 - len(cells))
        series, label, also_series, also_label = parse_label(cells[COL_LABEL])
        where = f"{series} {label}"
        if (series, label) in names_by_episode:
            raise ImportProblem(f"{where} appears twice in the sheet")
        episode: Row = {
            "series": series, "label": label,
            "also_series": also_series, "also_label": also_label,
            "title": tidy(cells[COL_TITLE]),
            "release_date": parse_date(cells[COL_DATE], where),
            "access": "patreon" if series == "Parsnips" else "public",
            "synopsis": tidy(cells[COL_SYNOPSIS]),
        }
        episode_names: list[Row] = []
        for host, columns in HOST_COLUMNS.items():
            result = import_host(series, label, host, tuple(cells[c] for c in columns),
                                 report, twists_used)
            episode[f"{host.lower()}_status"] = result.status
            episode[f"{host.lower()}_note"] = result.note
            episode_names += result.names
        episodes.append(episode)
        names_by_episode[(series, label)] = episode_names

    for missing in sorted(set(TWISTS) - twists_used):
        report.other.append(f"{missing[0]} {missing[1]}, {missing[2]}: expected the twist "
                            f"name {missing[3]!r} but it isn't in the sheet.")

    collections: list[Row] = []
    for cells in _sheet(workbook, COLLECTIONS_SHEET).iter_rows(min_row=2, values_only=True):
        if not cells or cells[0] is None:
            continue
        cells = tuple(cells) + (None,) * (5 - len(cells))
        title = tidy(cells[0])
        release_date = parse_date(cells[1], title)
        synopsis = tidy(cells[2])
        if cells[3] is not None or cells[4] is not None:
            report.other.append(f"Collection {title}: the timestamp columns aren't empty; "
                                "they weren't imported.")
        link = COLLECTION_EPISODES.get(title)
        collection: Row = {
            "title": title, "release_date": release_date, "synopsis": synopsis,
            "access": "unknown", "episode_series": "", "episode_label": "",
        }
        if link is not None:
            series, label, episode_title = link
            if (series, label) in names_by_episode:
                raise ImportProblem(f"{series} {label} is both a sheet row and the "
                                    f"collection {title!r}")
            collection.update(access="public", episode_series=series, episode_label=label)
            episodes.append({
                "series": series, "label": label, "also_series": "", "also_label": "",
                "title": episode_title, "release_date": release_date, "access": "public",
                "bob_status": "unchecked", "andy_status": "unchecked",
                "bob_note": "", "andy_note": "", "synopsis": synopsis,
            })
            names_by_episode[(series, label)] = []
        collections.append(collection)
    for title in COLLECTION_EPISODES:
        if title not in {c["title"] for c in collections}:
            raise ImportProblem(f"the collection {title!r} isn't in the sheet")

    episodes.sort(key=lambda e: (e["release_date"], e["series"], e["label"]))
    collections.sort(key=lambda c: (c["release_date"], c["title"]))
    names = [n for e in episodes for n in names_by_episode[(e["series"], e["label"])]]
    regular_names: list[Row] = [{"host": h, "name": n} for h, n in REGULAR_NAMES]
    return Imported(episodes, names, collections, regular_names, report)


def run_import(paths: Paths) -> Imported:
    targets = (paths.episodes_csv, paths.names_csv, paths.collections_csv,
               paths.regular_names_csv)
    existing = [paths.short(p) for p in targets if p.exists()]
    if existing:
        raise ImportProblem("these files already exist, and import won't overwrite your "
                            "edits: " + ", ".join(existing) + ". Delete them first if you "
                            "really want to import again.")
    if not paths.source_xlsx.exists():
        raise ImportProblem(f"{paths.short(paths.source_xlsx)} is missing")
    result = read_workbook(paths.source_xlsx)
    write_csv(paths.episodes_csv, EPISODE_COLUMNS, result.episodes)
    write_csv(paths.names_csv, NAME_COLUMNS, result.names)
    write_csv(paths.collections_csv, COLLECTION_COLUMNS, result.collections)
    write_csv(paths.regular_names_csv, REGULAR_NAME_COLUMNS, result.regular_names)
    paths.import_report.parent.mkdir(parents=True, exist_ok=True)
    paths.import_report.write_text(result.report.text(), encoding="utf-8")
    return result
