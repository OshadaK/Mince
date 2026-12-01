# Athletico Mince fan site

An unofficial fan site for the *Athletico Mince* podcast. It lists every
episode with the names Bob and Andy are given in it (and their descriptions),
with a name search and a random-name button. It's a static site hosted on
GitHub Pages.

The podcast and its content belong to Bob Mortimer and Andy Dawson. This site
isn't connected to them.

**Status:** the data is in CSV files and the build loads it into SQLite. The
site itself comes in a later task (see `PLAN.md`).

## How it works

1. **CSV files in `data/` are the master copy.** They're edited by hand in
   LibreOffice or a text editor (save as CSV, UTF-8, comma-separated).
2. **`build`** loads the CSVs into a SQLite database (`build/mince.sqlite`).
   SQLite checks them with foreign keys (links between tables, e.g. every name
   belongs to a real episode) and other rules, and the build adds a few checks
   of its own. Every problem is listed with its file and line. The database is
   a build output, so it isn't committed, and a failed build keeps the last
   good one.
3. **Later (task 4):** the build will also write the static site into `docs/`.
   That folder is committed, and GitHub Pages serves it from the `main` branch.
   After changing the data, rebuild before committing.

## Usage

```
uv run python -m mince build       # check data/*.csv and load them into SQLite
uv run python -m mince import      # one-off: old spreadsheet -> data/*.csv
uv run python -m mince --selftest  # offline self-test in a temporary folder
uv run python -m mince --help
```

`import` reads `data/source/Athletico Mince.xlsx` (the old spreadsheet,
git-ignored). It refuses to run if any of the CSV files already exist, so it
can't overwrite hand edits. It never guesses: rows it can't read cleanly are
imported without the doubtful part and listed in
`data/source/import-report.txt` for a decision.

## The data files

**`data/episodes.csv`**: one row per episode, sorted by release date.

| Column | Meaning |
|---|---|
| `series`, `label` | `Mince` or `Parsnips`, and the episode's label. Labels are text, e.g. `50 And A Half` |
| `also_series`, `also_label` | a second label for the same episode (Mince 104 is also Parsnips 13); else blank |
| `title`, `synopsis` | the episode's title and description |
| `release_date` | `YYYY-MM-DD` |
| `access` | `public` or `patreon` (Parsnips episodes must be `patreon`) |
| `bob_status`, `andy_status` | `unchecked` (names not entered yet), `names_only` (names entered, descriptions and chosen name not yet), `checked` (all done; no names in names.csv means none were given) |
| `bob_note`, `andy_note` | optional note on that host's names, e.g. a theme ("Light and breezy names today") |

**`data/names.csv`**: one row per name.

| Column | Meaning |
|---|---|
| `series`, `label` | the episode (its main label) |
| `host` | `Bob` or `Andy` |
| `order` | 1, 2, 3… in the order given, no gaps |
| `name`, `description` | description blank = none given |
| `chosen` | `yes` if the host chose this name; else blank |
| `regular` | if this is a spelling of a regular name (Honky Tonk, Thin Richmond, Ronnie Hot Dogs), that name; else blank |
| `twist_of` | if this is an explicit twist on a regular name (e.g. Ronnie Hotpot), that name; else blank |

**`data/regular_names.csv`**: the regular names (`host`, `name`), which
`regular` and `twist_of` must match.

**`data/collections.csv`**: compilation episodes: `title`, `release_date`,
`access` (`public`, `patreon` or `unknown`), `synopsis`, and
`episode_series` + `episode_label` when the same audio is also a main episode
(Mince 36 and 98). A linked collection must have the episode's release date.

Rules every file shares: no line breaks inside a cell, no spaces at the start
or end of a cell, no extra or missing columns.

## Layout

| Path | What it is |
|---|---|
| `data/` | the CSV master files |
| `data/source/` | the old spreadsheet and the import report; git-ignored |
| `mince/` | Python package: `build.py`, `importer.py`, `model.py` (columns and SQLite schema), `paths.py` (every file path), `selftest.py`, `sample.py` (made-up test sheet) |
| `tests/` | offline tests (pytest) |
| `build/` | the SQLite database; git-ignored |
| `docs/` | the built site that GitHub Pages serves (empty until task 4) |
| `PLAN.md` | task checklist |
| `HANDOFF.md` | short note on where work is up to |
| `CLAUDE.md` | rules and decisions for Claude Code sessions |

## How it runs

Python 3.14.10, managed by [uv](https://docs.astral.sh/uv/). uv uses its own
Python (`python-preference = "only-managed"`), never the system one. Packages:
`openpyxl` (reads the old .xlsx); for development `pytest`, and
`types-openpyxl` (type hints for openpyxl). No timers, services or launchers.

```
uv sync          # create .venv with the pinned Python and packages
```

## Private files (never in the repo)

- `~/.config/mince/config.toml` (`chmod 600`): the location of the local
  audio archive, and later the Patreon feed URL, which contains a private
  token. Not read by any code yet.
- `data/source/`: the old spreadsheet and the import report.
- Whisper transcripts (task 7) live in a separate git-ignored database. Only a
  short index of public episodes ever goes on the site.
- Audio files are never copied into the repo; `.gitignore` blocks them.

## Updating and testing

Before committing, Python code must pass these with no errors:

```
pyright
ruff check
hintcheck names                    # every name used in a type hint exists at runtime
uv run pytest -q                   # offline; temporary folders only
uv run python -m mince --selftest
uv run python -m mince build       # the real data still builds
```

The tests and self-test only ever use temporary folders: every file path comes
from `Paths` in `mince/paths.py`, and a test fails if any path points outside
the folder it was given. To prove a test run left real files alone, wrap it in
`hintcheck sums save NAME` / `hintcheck sums check NAME` (Mince's config and
untracked files are in hintcheck's list).

uv-updater updates the packages monthly and runs the self-test and pytest
(see its `projects.toml`).

## Troubleshooting

| Problem | Fix |
|---|---|
| `build failed: … must be 'yes' or blank` | LibreOffice auto-capitalised `yes`; turn off AutoCorrect's "Capitalise first letter" or fix the cell |
| `build failed: … has spaces at the start or end` | remove the stray space in that cell |
| `build failed: … use the episode's main label` | a name refers to e.g. Parsnips 13; use Mince 104 |
| `build failed: … order numbers are 1, 3` | renumber that host's names 1, 2, 3… |
| `build failed: … marked names_only` | fill in the descriptions and set the status to `checked` first |
| `import failed: these files already exist` | import is a one-off; delete the CSVs only if you really mean to start again |
| LibreOffice shows odd characters (’ –) | open the CSV as UTF-8 in the import dialog |
