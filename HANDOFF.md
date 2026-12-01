# Handoff — 2026-12-02

## Task
Task 1 of `PLAN.md`: project setup (git, uv, layout, README/CLAUDE.md, publish).

## Done
- git repo on `main`; uv project `mince` (Python 3.14.10, `only-managed`),
  pyright/ruff settings; no packages yet. pyright and ruff pass.
- Layout: `data/` (CSV master files, empty), `mince/` (build code, empty),
  `docs/` (built site, served by GitHub Pages later).
- `.gitignore`: environment, logs, SQLite files, `data/source/`, transcripts,
  audio files.
- Private paths moved out of the repo into `~/.config/mince/config.toml`.

## Half-done
- README.md and CLAUDE.md written (planning decisions now in CLAUDE.md).
  First commit made; waiting for me to publish, then switch to public.

## Next step
Finish task 1.

## Decisions made (move lasting ones into CLAUDE.md)
- Built site goes in `docs/` and is committed (Pages serves `main` / `docs`).
- Build code is a `mince/` package, run as `uv run python -m mince <command>`.
- The repo is public: no personal information in any tracked file.
- Earlier planning decisions (data, hosting, episode IDs, Patreon,
  transcripts, disclaimer, audio archive, unchecked episodes) go into
  CLAUDE.md in this task.

## Notes on the old sheet (for task 2)
- Tab "Mince Names": one row per episode. Columns: Episode #, Episode Name,
  Synopsis, Release Date, Names for Bob, Descriptions for Bob, Names for Andy,
  Descriptions for Andy, (formula title column), Bob's name, Bob description,
  Andy's name, Andy description. The last four are the "chosen" name → a
  chosen flag on the name row.
- Names are multi-line cells; description cells line up with them line by line,
  `-` on a line = no description. A single `-` for several names = none have
  descriptions.
- `-` in a Names cell = checked, no names given. Blank = not checked yet.
- Existing names and descriptions are already checked. Only rows where the
  name and description line counts differ need a decision from me (seen so
  far: Mince 27, 28, 47). Many later rows have names but blank description
  cells (descriptions not entered yet → unchecked for descriptions).
- The sheet stops at Parsnips 41 (Jan 2023); the podcast went on after that.
- Tab "Collection Timestamps": compilation episodes with dates and synopses; the
  timestamp columns are empty.
- Tab "Random calculations": episodes-per-year stats; not needed.
- Tab "Home": the old lookup page (dropdown + INDEX/MATCH). Reference only.

## Open questions for me
- None.
