# brain/

The data. One folder per category (vertical 3 in `../VERTICALS.md`), then one per month:
`brain/<category>/<YYYY-MM>/<YYYY-MM-DD>_<slug>.<ext>` + `<same name>.digest.md`.

- `inbox/` holds uploads until they are filed.
- `INDEX.md` has one row per file.
- `.index/brain.sqlite` is the search index; rebuild it from the files at any time.
- `.brainignore` lists paths that are catalogued by name only, never opened.
