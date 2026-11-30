# TODO — site pipeline

1. **Stop committing renders twice.** MP3/PDF/MIDI live in both `data/` and `web/public/assets/` (~117 MB dup).
   Gitignore `web/public/assets/`; copy from `data/` in `deploy-site.yml` before `npm run build`, and in a
   `predev`/`prebuild` script for local dev.
2. **Draft niggunim stay unpublished.** Add a `% DRAFT` marker to `tools/templates/niggun_template.ly`;
   `build_metadata.py` skips dirs whose `.ly` has it. Make `update_website.sh` stage only generated files,
   not `git add data/`.
3. **Fail on stale renders.** `update_website.sh` errors (naming the dir) if a `.ly` is newer than its PDF/MP3.
4. **Better publish commit messages.** Accept a message arg, or default to listing the changed niggun dirs.
5. Small: run `npm test` in `deploy-site.yml`; use `uv run` in `update_website.sh` (local python3.13 vs CI 3.12).
