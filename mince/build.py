"""`build`: load the CSV master files into SQLite, refusing bad data.

Every problem found is listed (with its file and line), and the old database is kept
until a build succeeds.
"""

import os
import sqlite3
from collections import defaultdict
from dataclasses import dataclass

from .csvfiles import CsvRow, read_csv
from .model import (
    COLLECTION_COLUMNS,
    EPISODE_COLUMNS,
    HOSTS,
    NAME_COLUMNS,
    REGULAR_NAME_COLUMNS,
    SCHEMA,
    YES,
)
from .paths import Paths


class DataError(Exception):
    def __init__(self, problems: list[str]) -> None:
        super().__init__(f"{len(problems)} problem(s) in the data")
        self.problems = problems


@dataclass(frozen=True)
class BuildSummary:
    episodes: int
    names: int
    collections: int
    regular_names: int


def _explain(error: sqlite3.IntegrityError) -> str:
    text = str(error)
    if text.startswith("CHECK constraint failed: "):
        rule = text.removeprefix("CHECK constraint failed: ")
        return "breaks the rule: " + rule.replace("_", " ")
    if text.startswith("UNIQUE constraint failed: "):
        return "is a duplicate of an earlier row (" + text.split(": ", 1)[1] + ")"
    return text


def _cell_problems(rows: list[CsvRow], shown_as: str, errors: list[str]) -> None:
    for row in rows:
        for column, value in row.values.items():
            if "\n" in value or "\r" in value:
                errors.append(f"{shown_as} line {row.line}: {column} contains a line break")
            elif value != value.strip():
                errors.append(f"{shown_as} line {row.line}: {column} has spaces at the "
                              "start or end")


def _optional(value: str) -> str | None:
    return value if value else None


def _flag(row: CsvRow, column: str, where: str, errors: list[str]) -> int:
    value = row.values[column]
    if value == YES:
        return 1
    if value == "":
        return 0
    errors.append(f"{where}: {column} must be '{YES}' or blank, not {value!r}")
    return 0


def _insert(con: sqlite3.Connection, table: str, values: dict[str, object], where: str,
            errors: list[str]) -> bool:
    columns = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    try:
        con.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", list(values.values()))
    except sqlite3.IntegrityError as e:
        errors.append(f"{where}: {_explain(e)}")
        return False
    return True


def build(paths: Paths) -> BuildSummary:
    errors: list[str] = []
    files = {
        "regular": (paths.regular_names_csv, REGULAR_NAME_COLUMNS),
        "episodes": (paths.episodes_csv, EPISODE_COLUMNS),
        "names": (paths.names_csv, NAME_COLUMNS),
        "collections": (paths.collections_csv, COLLECTION_COLUMNS),
    }
    shown = {key: paths.short(path) for key, (path, _) in files.items()}
    rows = {key: read_csv(path, columns, shown[key], errors)
            for key, (path, columns) in files.items()}
    for key, file_rows in rows.items():
        _cell_problems(file_rows, shown[key], errors)

    paths.build_dir.mkdir(parents=True, exist_ok=True)
    temporary = paths.database.with_name(paths.database.name + ".new")
    temporary.unlink(missing_ok=True)
    con = sqlite3.connect(temporary)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript(SCHEMA)
        summary = _load(con, rows, shown, errors)
        if not errors:
            con.commit()
    finally:
        con.close()
    if errors:
        temporary.unlink(missing_ok=True)
        raise DataError(errors)
    os.replace(temporary, paths.database)
    return summary


def _load(con: sqlite3.Connection, rows: dict[str, list[CsvRow]], shown: dict[str, str],
          errors: list[str]) -> BuildSummary:
    # Regular names
    regular: set[tuple[str, str]] = set()
    for row in rows["regular"]:
        v = row.values
        if _insert(con, "regular_names", {"host": v["host"], "name": v["name"]},
                   f"{shown['regular']} line {row.line}", errors):
            regular.add((v["host"], v["name"]))

    # Episodes, and every label they're known by
    episodes: dict[tuple[str, str], dict[str, str]] = {}
    also_labels: dict[tuple[str, str], tuple[str, str]] = {}
    for row in rows["episodes"]:
        v = row.values
        where = f"{shown['episodes']} line {row.line} ({v['series']} {v['label']})"
        values: dict[str, object] = {
            c: (_optional(v[c]) if c in ("also_series", "also_label", "bob_note", "andy_note")
                else v[c])
            for c in EPISODE_COLUMNS
        }
        if not _insert(con, "episodes", values, where, errors):
            continue
        key = (v["series"], v["label"])
        episodes[key] = v
        labels = [key]
        if v["also_series"] and v["also_label"]:
            labels.append((v["also_series"], v["also_label"]))
            also_labels[(v["also_series"], v["also_label"])] = key
        for series, label in labels:
            try:
                con.execute("INSERT INTO labels VALUES (?, ?, ?, ?)", (series, label, *key))
            except sqlite3.IntegrityError:
                errors.append(f"{where}: the label {series} {label} already belongs to "
                              "another episode")

    # Names
    positions: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    rejected: set[tuple[str, str, str]] = set()  # their order gaps would only be knock-ons
    name_count = 0
    for row in rows["names"]:
        v = row.values
        key = (v["series"], v["label"])
        where = f"{shown['names']} line {row.line} ({v['series']} {v['label']}, {v['host']})"
        problems_before = len(errors)
        episode = episodes.get(key)
        if episode is None:
            if key in also_labels:
                main = also_labels[key]
                errors.append(f"{where}: use the episode's main label, {main[0]} {main[1]}")
            else:
                errors.append(f"{where}: there's no such episode in {shown['episodes']}")
        for column in ("regular", "twist_of"):
            if v[column] and (v["host"], v[column]) not in regular:
                errors.append(f"{where}: {column} {v[column]!r} isn't one of {v['host']}'s "
                              f"names in {shown['regular']}")
        if not v["order"].isdigit():
            errors.append(f"{where}: order must be a whole number, not {v['order']!r}")
        chosen = _flag(row, "chosen", where, errors)
        if episode is not None and v["host"] in HOSTS:
            status = episode[f"{v['host'].lower()}_status"]
            if status == "unchecked":
                errors.append(f"{where}: {v['host']}'s names are marked unchecked in "
                              f"{shown['episodes']}, so there should be no names here")
            elif status == "names_only" and (v["description"] or chosen):
                errors.append(f"{where}: {v['host']}'s names are marked names_only in "
                              f"{shown['episodes']}, so description and chosen must be "
                              "blank (set the status to checked once they're filled in)")
        group = (v["series"], v["label"], v["host"])
        if len(errors) > problems_before:
            rejected.add(group)
            continue
        position = int(v["order"])
        if not _insert(con, "names", {
            "series": v["series"], "label": v["label"], "host": v["host"],
            "position": position, "name": v["name"],
            "description": _optional(v["description"]), "chosen": chosen,
            "regular": _optional(v["regular"]), "twist_of": _optional(v["twist_of"]),
        }, where, errors):
            rejected.add(group)
            continue
        positions[group].append(position)
        name_count += 1
    for (series, label, host), found in positions.items():
        if (series, label, host) not in rejected and sorted(found) != list(range(1, len(found) + 1)):
            numbers = ", ".join(str(n) for n in sorted(found))
            errors.append(f"{shown['names']} ({series} {label}, {host}): order numbers are "
                          f"{numbers}; they must run 1, 2, 3… with no gaps")

    # Collections
    collection_count = 0
    for row in rows["collections"]:
        v = row.values
        where = f"{shown['collections']} line {row.line} ({v['title']})"
        link = (v["episode_series"], v["episode_label"])
        if all(link):
            episode = episodes.get(link)
            if episode is None:
                errors.append(f"{where}: there's no episode {link[0]} {link[1]} in "
                              f"{shown['episodes']}")
                continue
            if episode["release_date"] != v["release_date"]:
                errors.append(f"{where}: release_date {v['release_date']} differs from "
                              f"{link[0]} {link[1]}'s ({episode['release_date']})")
        values = {c: (_optional(v[c]) if c in ("episode_series", "episode_label") else v[c])
                  for c in COLLECTION_COLUMNS}
        if _insert(con, "collections", values, where, errors):
            collection_count += 1

    return BuildSummary(len(episodes), name_count, collection_count, len(regular))
