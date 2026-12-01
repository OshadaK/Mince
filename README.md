# Athletico Mince fan site

An unofficial fan site for the *Athletico Mince* podcast. It lists every
episode with the names Bob and Andy are given in it (and their descriptions),
with a name search and a random-name button. It's a static site hosted on
GitHub Pages.

The podcast and its content belong to Bob Mortimer and Andy Dawson. This site
isn't connected to them.

**Status:** setup only. The data import, build script and site come in later
tasks (see `PLAN.md`).

## How it works

1. **CSV files in `data/` are the master copy.** They're edited by hand in
   LibreOffice or a text editor: episodes, names, collections.
2. **A build step** (`uv run python -m mince build`, coming in task 2) loads
   the CSVs into a SQLite database, which checks them with foreign keys
   (links between tables, e.g. every name belongs to a real episode) and
   other rules. The database is a build output, so it isn't committed.
3. **The build then writes the static site into `docs/`.** That folder is
   committed, and GitHub Pages serves it straight from the `main` branch.
   After changing the data, rebuild before committing.

## Layout

| Path | What it is |
|---|---|
| `data/` | CSV master files (empty until task 2) |
| `data/source/` | the old spreadsheet the CSVs are imported from; git-ignored |
| `mince/` | Python package with the build code (empty until task 2) |
| `docs/` | the built site that GitHub Pages serves (empty until task 4) |
| `PLAN.md` | task checklist |
| `HANDOFF.md` | short note on where work is up to |
| `CLAUDE.md` | rules and decisions for Claude Code sessions |

## Running it

Python 3.14.10, managed by [uv](https://docs.astral.sh/uv/). uv uses its own
Python (`python-preference = "only-managed"`), never the system one.

```
uv sync          # create .venv with the pinned Python and packages
```

The `build`, `import` and `validate` commands arrive in tasks 2 and 6.

## Private files (never in the repo)

- `~/.config/mince/config.toml` (`chmod 600`): the location of the local
  audio archive, and later the Patreon feed URL, which contains a private
  token.
- Whisper transcripts (task 7) live in a separate git-ignored database. Only a
  short index of public episodes ever goes on the site.
- Audio files are never copied into the repo; `.gitignore` blocks them.

## Checks

Before committing, Python code must pass these with no errors:

```
pyright
ruff check
```

## Troubleshooting

Nothing yet.
