"""Offline tests: everything runs in pytest's temporary folders, never on real data."""

import csv
import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest

from mince.__main__ import main
from mince.build import DataError, build
from mince.csvfiles import Row
from mince.importer import ImportProblem, run_import
from mince.paths import PROJECT_ROOT, Paths, project_paths
from mince.sample import make_sample_workbook


@pytest.fixture
def paths(tmp_path: Path) -> Paths:
    """A project folder holding the sample sheet, imported into CSVs."""
    p = Paths.under(tmp_path)
    make_sample_workbook(p.source_xlsx)
    run_import(p)
    return p


def read(path: Path) -> list[Row]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(path: Path, rows: list[Row], columns: list[str] | None = None) -> None:
    columns = columns or list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def find(rows: list[Row], **match: str) -> Row:
    found = [r for r in rows if all(r[k] == v for k, v in match.items())]
    assert len(found) == 1, (match, found)
    return found[0]


# Paths -------------------------------------------------------------------------------

def test_every_path_stays_inside_the_root(tmp_path: Path) -> None:
    paths = Paths.under(tmp_path)
    assert len(paths.all_paths()) == len(vars(paths))  # every field is found
    for path in paths.all_paths():
        assert path.is_relative_to(tmp_path), path


def test_real_paths_stay_inside_the_project() -> None:
    for path in project_paths().all_paths():
        assert path.is_relative_to(PROJECT_ROOT), path


# Import ------------------------------------------------------------------------------

def test_import_statuses_and_labels(paths: Paths) -> None:
    episodes = read(paths.episodes_csv)
    assert [e["release_date"] for e in episodes] == sorted(e["release_date"] for e in episodes)
    first = find(episodes, series="Mince", label="1")
    assert (first["bob_status"], first["andy_status"]) == ("checked", "checked")
    p1 = find(episodes, series="Parsnips", label="1")
    assert (p1["bob_status"], p1["andy_status"], p1["access"]) == (
        "names_only", "unchecked", "patreon")
    both = find(episodes, series="Mince", label="104")
    assert (both["also_series"], both["also_label"], both["access"]) == (
        "Parsnips", "13", "public")
    assert find(episodes, series="Mince", label="12")["synopsis"] == (
        "A synopsis with odd spacing.")


def test_import_group_note_and_mismatch(paths: Paths) -> None:
    episodes = read(paths.episodes_csv)
    names = read(paths.names_csv)
    e22 = find(episodes, series="Mince", label="22")
    assert (e22["andy_status"], e22["andy_note"]) == ("checked", "Light and breezy names today")
    assert all(n["description"] == "" for n in names if n["label"] == "22")
    assert find(names, label="22", name="Breezy Two")["chosen"] == "yes"
    e27 = find(episodes, series="Mince", label="27")
    assert e27["andy_status"] == "names_only"
    assert [n["name"] for n in names if n["label"] == "27"] == [
        "Mr. Conker", "The Horse Chestnut", "Hot Dog Ron"]
    assert all(n["description"] == n["chosen"] == "" for n in names if n["label"] == "27")


def test_import_descriptions_chosen_regulars_and_twists(paths: Paths) -> None:
    names = read(paths.names_csv)
    pebble = find(names, label="12", name="A Pebble")
    assert (pebble["order"], pebble["description"]) == ("2", "Round and smooth")
    assert find(names, label="12", name="A Pasty")["description"] == ""
    assert find(names, label="12", name="Honky Tonk")["chosen"] == "yes"
    assert find(names, label="12", name="Honky Tonk")["regular"] == "Honky Tonk"
    assert find(names, label="27", name="Hot Dog Ron")["regular"] == "Ronnie Hot Dogs"
    hotpot = find(names, label="21", name="Ronnie Hotpot")
    assert (hotpot["regular"], hotpot["twist_of"]) == ("", "Ronnie Hot Dogs")
    assert find(names, label="1", series="Parsnips", name="Dog")["description"] == ""


def test_import_collections(paths: Paths) -> None:
    collections = read(paths.collections_csv)
    episodes = read(paths.episodes_csv)
    gift = find(collections, title="A Christmas Gift To You AKA Mince 36")
    assert (gift["episode_series"], gift["episode_label"], gift["access"]) == (
        "Mince", "36", "public")
    assert find(collections, title="The Beardsley Collection Vol. 1")["access"] == "unknown"
    e36 = find(episodes, series="Mince", label="36")
    assert (e36["title"], e36["bob_status"]) == ("A Christmas Gift To You", "unchecked")
    assert find(episodes, series="Mince", label="98")["release_date"] == "2020-01-01"


def test_import_report(paths: Paths) -> None:
    report = paths.import_report.read_text(encoding="utf-8")
    assert "Mince 27, Andy: 3 names, 2 description lines" in report
    assert "Hot Dog Ron   [regular name]" in report
    assert "Mince 40, Bob: chosen name(s): Long Name" in report
    assert "Mince 22, Andy: Light and breezy names today" in report
    # the sample has only one of the five known twists
    assert "expected the twist name 'Ronnie Hot Tits'" in report


def test_import_refuses_to_overwrite(paths: Paths) -> None:
    before = paths.names_csv.read_bytes()
    with pytest.raises(ImportProblem, match="already exist"):
        run_import(paths)
    assert paths.names_csv.read_bytes() == before


# Build -------------------------------------------------------------------------------

def test_build_loads_imported_data(paths: Paths) -> None:
    summary = build(paths)
    assert (summary.episodes, summary.collections, summary.regular_names) == (10, 3, 3)
    con = sqlite3.connect(paths.database)
    try:
        labels = con.execute("SELECT count(*) FROM labels").fetchone()[0]
        chosen = con.execute("SELECT name FROM names WHERE chosen = 1 AND label = '12'"
                             ).fetchall()
    finally:
        con.close()
    assert labels == 11  # 10 episodes + Parsnips 13
    assert chosen == [("Honky Tonk",)]


type Breaker = Callable[[Paths], None]


def edit(file: str, change: Callable[[list[Row]], None]) -> Breaker:
    def breaker(paths: Paths) -> None:
        path: Path = getattr(paths, file)
        rows = read(path)
        change(rows)
        write(path, rows)
    return breaker


def set_value(file: str, match: dict[str, str], column: str, value: str) -> Breaker:
    return edit(file, lambda rows: find(rows, **match).__setitem__(column, value))


def add_column(paths: Paths) -> None:
    rows = read(paths.names_csv)
    for r in rows:
        r["colour"] = ""
    write(paths.names_csv, rows)


def drop_column(paths: Paths) -> None:
    rows = read(paths.names_csv)
    for r in rows:
        del r["chosen"]
    write(paths.names_csv, rows)


def short_row(paths: Paths) -> None:
    with paths.episodes_csv.open("a", encoding="utf-8") as f:
        f.write("Mince,500,,\n")


def duplicate_episode(rows: list[Row]) -> None:
    rows.append(dict(rows[0]))


def parsnips_13_row(rows: list[Row]) -> None:
    rows.append({**rows[0], "series": "Parsnips", "label": "13", "access": "patreon"})


M1 = {"series": "Mince", "label": "1"}
P1 = {"series": "Parsnips", "label": "1"}
PEBBLE = {"label": "12", "name": "A Pebble"}

BROKEN: dict[str, tuple[Breaker, str]] = {
    "bad series": (set_value("episodes_csv", M1, "series", "Minse"),
                   "series must be mince or parsnips"),
    "impossible date": (set_value("episodes_csv", M1, "release_date", "2016-02-30"),
                        "release date must be a real yyyy mm dd date"),
    "date in another format": (set_value("episodes_csv", M1, "release_date", "09/03/2016"),
                               "release date must be a real"),
    "bad status": (set_value("episodes_csv", M1, "bob_status", "done"),
                   "bob status must be unchecked names only or checked"),
    "public Parsnips": (set_value("episodes_csv", P1, "access", "public"),
                        "parsnips episodes must be patreon"),
    "also series without label": (set_value("episodes_csv", M1, "also_series", "Parsnips"),
                                  "also series and also label go together"),
    "duplicate episode": (edit("episodes_csv", duplicate_episode), "duplicate"),
    "label used twice": (edit("episodes_csv", parsnips_13_row),
                         "label Parsnips 13 already belongs to another episode"),
    "empty title": (set_value("episodes_csv", M1, "title", ""), "title must not be empty"),
    "unknown episode": (set_value("names_csv", PEBBLE, "label", "999"), "no such episode"),
    "also label used": (edit("names_csv", lambda rows: find(rows, label="12", name="A Pebble")
                             .update(series="Parsnips", label="13")),
                        "use the episode's main label, Mince 104"),
    "chosen spelled Yes": (set_value("names_csv", PEBBLE, "chosen", "Yes"),
                           "chosen must be 'yes' or blank"),
    "gap in order": (set_value("names_csv", PEBBLE, "order", "3"), "no gaps"),
    "order not a number": (set_value("names_csv", PEBBLE, "order", "two"),
                           "order must be a whole number"),
    "repeated order": (set_value("names_csv", PEBBLE, "order", "1"), "duplicate"),
    "bad host": (set_value("names_csv", PEBBLE, "host", "Rob"),
                 "host must be bob or andy"),
    "unknown regular": (set_value("names_csv", PEBBLE, "regular", "Ronnie Hotdogs"),
                        "isn't one of Andy's names"),
    "other host's regular": (set_value("names_csv", PEBBLE, "regular", "Honky Tonk"),
                             "isn't one of Andy's names"),
    "regular and twist": (edit("names_csv", lambda rows: find(rows, name="Ronnie Hotpot")
                               .update(regular="Ronnie Hot Dogs")),
                          "regular and twist of must not both be set"),
    "names for unchecked host": (
        set_value("episodes_csv", {"series": "Mince", "label": "12"}, "andy_status",
                  "unchecked"), "marked unchecked"),
    "description while names_only": (
        set_value("names_csv", {"series": "Parsnips", "name": "Dog"}, "description", "x"),
        "marked names_only"),
    "chosen while names_only": (
        set_value("names_csv", {"series": "Parsnips", "name": "Dog"}, "chosen", "yes"),
        "marked names_only"),
    "space at end": (set_value("names_csv", PEBBLE, "name", "A Pebble "),
                     "spaces at the start or end"),
    "line break": (set_value("names_csv", PEBBLE, "description", "Round\nsmooth"),
                   "line break"),
    "empty name": (set_value("names_csv", PEBBLE, "name", ""), "name must not be empty"),
    "extra column": (add_column, "unknown column(s): 'colour'"),
    "missing column": (drop_column, "missing column(s): chosen"),
    "row with too few cells": (short_row, "has 4 cells, the header has 12"),
    "collection for missing episode": (
        set_value("collections_csv", {"title": "A Song Collection Vol. 1"},
                  "episode_label", "97"), "no episode Mince 97"),
    "collection date differs": (
        set_value("collections_csv", {"title": "A Song Collection Vol. 1"},
                  "release_date", "2020-01-02"), "differs from Mince 98's"),
    "bad collection access": (
        set_value("collections_csv", {"title": "The Beardsley Collection Vol. 1"},
                  "access", "free"), "access must be public patreon or unknown"),
    "missing file": (lambda p: p.regular_names_csv.unlink(), "file is missing"),
}


@pytest.mark.parametrize("case", BROKEN)
def test_build_rejects_broken_csv(paths: Paths, case: str) -> None:
    breaker, expected = BROKEN[case]
    build(paths)
    good_db = paths.database.read_bytes()
    breaker(paths)
    with pytest.raises(DataError) as caught:
        build(paths)
    assert any(expected in p for p in caught.value.problems), caught.value.problems
    assert paths.database.read_bytes() == good_db  # the last good build is kept
    assert not paths.database.with_name("mince.sqlite.new").exists()


def test_build_lists_every_problem(paths: Paths) -> None:
    set_value("names_csv", PEBBLE, "chosen", "Yes")(paths)
    set_value("episodes_csv", M1, "series", "Minse")(paths)
    with pytest.raises(DataError) as caught:
        build(paths)
    assert len(caught.value.problems) >= 2


def test_help_shows_usage(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    out = capsys.readouterr().out
    assert "import" in out and "build" in out and "--selftest" in out
