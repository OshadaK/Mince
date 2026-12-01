# Handoff — 2026-12-02

## Task
Task 3 of `PLAN.md`: full episode list (sources, compare with the CSVs, add
missing episodes as unchecked).

## Done
- Sources checked:
  - Public feed (Acast; URL from Apple's podcast directory): Mince 1–125,
    collections (with their public dates), side shows, Boiled Parsnips.
  - Patreon feed as saved on 27 Sep 2026: `Code/feed.xml` in the audio
    archive. Titles, Patreon dates and descriptions for everything up to
    25 Aug 2026. **Its links contain the private token: read titles, dates
    and descriptions only, in place; never copy the file.**
  - Patreon's public post list (no login): titles, dates and types of all
    418 posts. Only source for White Harts Vol. 4 (2026-10-31) and Vol. 5
    (2026-11-30).
  - The config file's Patreon feed URL is empty; `episode_manifest.tsv` in
    the archive only holds download links. Neither is needed.
- Comparison report and one-off scripts in `data/source/task3/`
  (git-ignored): `report.txt`, `tools/load.py` + `tools/compare.py`
  (run: `python3 -I compare.py ../report.txt` from `tools/`), and the
  public downloads in `dl/`.
- No changes to `data/` or code yet.

## Half-done
- All decisions made (below); none applied yet.

## Next step
Apply the decisions with one-off scripts (kept in `data/source/task3/`):
1. `collections.csv`: add a `public_date` column (blank = never public);
   `access` becomes `public`/`patreon`, no `unknown`. Update `model.py`,
   build checks, tests, sample data and README in the same commit.
2. Dates: UK date (Europe/London, from the feeds' GMT times) = earliest of
   Patreon and public. Fixes 117 episode rows (all one day earlier) and the
   collections' dates.
3. Titles and synopses as decided below.
4. Add Mince 122–125 (public) and Parsnips 42–62 + 50 And A Half (patreon),
   all `unchecked`; add 21 collections. Show the owner every new row (title,
   dates, synopsis) before writing.
5. Run every check in CLAUDE.md, `hintcheck sums save/check` around test
   runs, and check `git ls-files`.

## Decisions made (move lasting ones into CLAUDE.md)
- Release date = first release anywhere (earliest of Patreon and public),
  as the UK date. Patreon had 3 days' early access; the old sheet used that
  date, but in a different time zone, so afternoon (UK) releases were one
  day later there. Patreon's back-catalogue dates (bulk upload, e.g. Mince
  1–50 on 2019-04-10) are later than public, so "earliest" handles them.
- Exception: Homeowner Collection Vol. 1 and 2 keep their CSV dates
  (2020-04-01, 2021-11-25) unchanged; the original Patreon posts were
  replaced in 2024 and no other source has the date.
- Boiled Parsnips (edited public re-releases, no new content), Reheated
  Mince and the side shows (Topics Of Interest, Unidents, Questions, Bonus
  Episode, pilot) are left out. Later maybe: own CSVs, or collections with a
  flag.
- Collections keep both dates (`release_date` = first release,
  `public_date`).
- One-off ingest scripts, not a reusable command (the show has wrapped up).
- Titles (wording): take the sources' title for Mince 2 "The Reverse
  Toilet", 8 "Mickey Drink Retrieves The Keys", 48 "Milk's Off!",
  54 "Crunch Crunch Ooops", 57 "Ping Ping!", 80 "Mrs Beardsley’s Sister";
  collections "The White Harts Collection Vol.1", "The Alderman Collection
  Vol.2", "The South African Collection Vol. 2". Keep the CSV for Mince 7,
  11, 35, 37, 75 ("Bananarama"). New Mince 124 is "No Fighting" (not
  "(Extended Version)").
- Titles (punctuation only): match the Patreon feed. That changes Mince 90,
  Parsnips 19, 22, 25, 32 (curly apostrophes) and Parsnips 40 ("Fingers Of
  Richmond"); the others differ only from the public feed or file names,
  where Patreon already matches the CSV.
- Synopses: keep CSV for Mince 26 ("Robson Green"), 104, 109 and Crime
  Files Vol. 1; Parsnips 39 gets "Tyne cream"; Homeowner Vol. 1 gets
  "episodes 41 to 66" without the "(Updated…)" note.
- New synopses: drop housekeeping notes (release notes in brackets,
  apologies, "new stuff coming", the doubled sentence in Crime Files
  Vol. 4). White Harts Vol. 4: "More adventures with Harry Kane and others
  from episodes 95 to 114…" (its public Patreon page). White Harts Vol. 5:
  blank; the owner fills it in.

## Open questions for me
- Proposed CLAUDE.md additions, not yet approved: release dates = UK date
  of first release anywhere; left-out content (Boiled Parsnips, Reheated
  Mince, side shows, videos); the saved Patreon feed's links hold the token
  (titles, dates, descriptions only; never copy it).
