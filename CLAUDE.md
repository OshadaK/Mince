# CLAUDE.md — Athletico Mince fan site

Unofficial fan site for the Athletico Mince podcast: every episode's names and
descriptions, searchable, as a static site on GitHub Pages. Read `README.md`
(layout, how it builds), `PLAN.md` (tasks) and `HANDOFF.md` (where work is up
to) at the start of each session.

## Rules for this repo

- **The repo is public.** No personal information in any tracked file or
  commit message: no real names except the hosts', no home-folder, machine
  or drive paths, no account details. Private paths and secrets live in
  `~/.config/mince/config.toml` (`chmod 600`): the audio archive's location
  and the Patreon feed URL (contains a private token; the subscription has
  ended, so the feed may no longer work).
- Before committing: `pyright`, `ruff check` and `hintcheck names` report no
  errors, `uv run pytest -q` and `uv run python -m mince --selftest` pass, and
  `uv run python -m mince build` succeeds on the real data.

## Decisions

- **Data:** CSV files in `data/` are the master copy (edited by hand in
  LibreOffice or a text editor). The build loads them into SQLite (foreign
  keys, checks), then generates the static site. The SQLite file is a build
  output and is git-ignored.
- **Code:** a `mince/` package, run as `uv run python -m mince <command>`
  (`build` and `import` in task 2, `validate` in task 6).
- **Hosting:** public repo + GitHub Pages (a free account needs a public repo
  for Pages). The built site goes in `docs/`, is committed, and Pages serves
  it from `main` / `docs`. Rebuild before committing data changes. All site
  content is public anyway.
- **Episode IDs:** labels are text, never integers ("Parsnips 50 And A Half"
  exists). Series: Mince, Parsnips. Sort by release date. "104 (P13)" in
  the old sheet is one episode that is both Mince 104 and Parsnips 13
  (public). Collections live in `collections.csv`; Mince 36 and 98 are both
  a main episode and a collection (linked).
- **Titles:** never change an episode or collection title based on any
  source (feeds, file names, Patreon) without showing me first. Odd
  spellings can be correct: "Instanbul" (Mince 39) is talked about in the
  episode itself.
- **Regular names:** Honky Tonk and Thin Richmond (Bob) and Ronnie Hot Dogs
  (Andy; also spelled Ronnie Hot Dog, Hot Dog Ron, Hot Dog Ronnie) are marked
  in `names.csv` `regular`. Explicit twists on them (Ronnie Hotpot, Ronnie
  Hot Tits, the three Mince 76 names) go in `twist_of`. Other "Ron" names
  are standalone.
- **Statuses:** each host's names per episode are `unchecked`, `names_only`
  or `checked`, with an optional per-host note (often the names' theme).
- **Patreon:** Parsnips episodes are Patreon-only. Their names and
  descriptions are shown and searchable like all others. Their audio,
  transcripts and transcript snippets never go on the site or in the repo.
- **Transcripts:** never published in full (copyright). Whisper transcripts
  stay private in a separate git-ignored database. The site only gets an
  index (timestamps + short snippets + link) for public episodes.
- **Disclaimer:** the site says it's an unofficial fan site and the content
  belongs to Bob Mortimer and Andy Dawson.
- **Audio archive:** a local copy of the episodes (public and Patreon mixed);
  its path is in the config file above. Read only, never copied into the repo.
- **Unchecked episodes:** names are entered by hand after relistening.
  Claude never guesses names.
