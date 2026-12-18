# PLAN — Athletico Mince fan site

Repo: `Mince` on GitHub (public) · Host: GitHub Pages

- [x] 1. Setup: folder, git, uv (Python 3.14), README/CLAUDE.md, `.gitignore`,
        `gh-publish`, switch repo to public
- [x] 2. Data model + import: CSV master files for episodes (series, text label
        e.g. "50 And A Half", title, synopsis, date, public/Patreon, names checked
        yes/no), names (one row per name: who for, order, description or none,
        chosen yes/no) and collections. Build step loads them into SQLite with
        foreign keys and checks. Import the old .xlsx into the CSVs; list
        mismatched rows for me to decide
- [ ] 3. Full episode list: find the most efficient sources (public feed, the
        Patreon feed, archive file names) to get every episode's correct label,
        date and access; add missing episodes as unchecked
- [ ] 4. Site v1: episode picker, names + descriptions, random-name button, name
        search (all episodes, Patreon included), disclaimer/about, Patreon
        episodes labelled; phone-friendly
- [ ] 5. Publish on GitHub Pages; check on phone
- [ ] 6. Fill unchecked episodes by relistening (me; several sessions), with a
        validate command to catch typos and misalignment
- [ ] 7. Transcripts with Whisper, public episodes only, in a separate
        git-ignored database; check GPU first
- [ ] 8. Transcript index on the site: topics with timestamps, short snippets,
        link to episode; public episodes only
- [ ] 9. Collections page (compilations + synopses; timestamps later if wanted)

Small fix for the next session:

- [ ] Add a pyright `exclude` for the git-ignored one-off scripts in
      `data/source/task3/tools/`: a plain `pyright` reports 26 errors there (the
      commit check passes, as it skips git-ignored files). Found 2026-12-17.
