# Handoff — 2026-12-02

## Task
Task 2 of `PLAN.md`: data model + import.

## Done
- CSV master files in `data/`: `episodes.csv` (161), `names.csv` (471),
  `collections.csv` (34), `regular_names.csv` (3). Columns and rules: README.
- `uv run python -m mince import` (one-off, refuses to overwrite) and
  `uv run python -m mince build` (CSVs -> `build/mince.sqlite`, lists every
  problem with file and line, keeps the last good database).
- Tests (pytest, 43, offline) and `--selftest`; pyright, ruff, hintcheck names
  clean; `hintcheck sums` showed test runs change no real files.
- Packages: openpyxl; dev: pytest, types-openpyxl.
- Added Mince to uv-updater's `projects.toml` and hintcheck's `hintcheck.toml`
  (only these lines committed there; other sessions' uncommitted changes in
  those repos were left as they were).

## Half-done
- The import report (`data/source/import-report.txt`, git-ignored) lists rows
  for the owner to fix by hand in the CSVs: 3 line-count mismatches (Mince 27,
  28, 47, Andy) and 11 chosen-description differences (Mince 29, 40, 50, 54,
  65–69, 74). Run `build` after each edit.

## Next step
Task 3: full episode list (feeds, archive file names); add missing episodes as
unchecked.

## Decisions made (move lasting ones into CLAUDE.md)
All moved into CLAUDE.md except the whitespace tidy-up (a one-off).
- Collections in their own `collections.csv`; Mince 36 ("A Christmas Gift To
  You") and Mince 98 ("A Song Collection Vol. 1") are both a main episode and a
  collection (linked; collection access public). Other collections' access is
  `unknown` until task 3 checks the feeds.
- Mince 104 / Parsnips 13 is one episode, public.
- Regular names: Honky Tonk and Thin Richmond (Bob; Thin Richmond was wanted
  for about 8 episodes and came back later) and Ronnie Hot Dogs (Andy;
  spellings Ronnie Hot Dog, Hot Dog Ron, Hot Dog Ronnie) are marked in
  names.csv `regular`.
  Ronnie Hotpot (21), Ronnie Hot Tits (23) and the three Mince 76 names are
  explicit twists (`twist_of`). Other "Ron" names are standalone.
- Per-host status `unchecked` / `names_only` / `checked`, and a per-host note
  (e.g. a theme) on the episode. One description line for several names became
  the note (Mince 22, 29).
- Titles and synopses had runs of spaces and line breaks collapsed to one space
  (e.g. a stray line break in Parsnips 38's synopsis).

## Open questions for me
- None.
