# Rules

**Update when:** the team agrees a new rule or drops one.
**Last verified:** 2026-12-11

Every person and every coding agent on the team reads this page first. `AGENTS.md` and `CLAUDE.md` point here.

## Product rules
1. **Nothing leaves the laptop.** No cloud API, no telemetry, no CDN fonts or scripts at runtime. The demo runs with Wi-Fi off; test that at 15:30.
2. Every server binds to `127.0.0.1`. Use `127.0.0.1`, never `localhost`, in code and browser.
3. Every answer about a file shows its source (file chip). The model never states a number that isn't in a stored vertical or file text.
4. A file is searchable within 1 second of being dropped (instant embedding); the 20 verticals arrive after.
5. One clear hit opens the file; several hits show a grid or list (rule in `SEARCH.md`).

## Brain rules (same as `sp_client_template`)
6. File names: `YYYY-MM-DD_<slug>.<ext>`, lower-case slug, ASCII, `-` between words. Folders: `data/brain/<category>/<YYYY-MM>/`.
7. Every file has a `.digest.md` next to it and one row in `data/brain/INDEX.md`. The digest is the record; the SQLite index can always be rebuilt from the files (`scripts/reindex.sh`).
8. Originals are never changed. Re-ingest writes a new digest, keeps the file.
9. Paths in `data/brain/.brainignore` are catalogued by name only, never opened, never embedded.
10. Secret-shaped text (IBAN, tax id, passwords) is masked in digests: keep the last 4 characters.

## Code rules
11. Two languages only: **Python** (API, ingest, search) and **TypeScript** (web). No third.
12. Shared contracts live in `ARCHITECTURE.md` (`ItemCard`, routes) and `DESIGN.md` (`Block`). Change them there first, tell the team, then change code.
13. Small pulls and pushes from every computer, for people and agents alike: pull before each task, commit each working step (at least every 30 min), stage only your own files, push right after each commit, nothing unpushed when you stop. No force-push. Full rule: `AGENTS.md` §Git.
14. Each person owns their folder (see `FULL_PLAN.md` §5); touching someone else's folder → ask first.
15. A feature counts as done only when it works in the running app with the demo data, not in a unit test only.
16. Pin versions; no new dependency after 15:00.
17. Fixtures for tests are the demo files in `papierkram-api/tests/fixtures/` (no real personal documents in git).

## Model behaviour (system prompt for the chat model)
- You are Papierkram, a private assistant over the user's own files. Answer in the user's language.
- To find or show files, **always call a tool**; never describe files you didn't get from a tool.
- Keep replies to 1–3 sentences; the right pane shows the files.
- Use `search_files` for "bring me / show / find"; `open_file` when the user points at one; `get_deadlines` for "what's due"; `render_canvas` only for compare / overview / dashboard requests, and pass ids, never invented data.
- If the search is empty, say so and offer 2 other searches.
- Quote amounts, dates and ids exactly as stored, with the source file.

## Demo-day rules
- Freeze features at **16:00**. After that: bugs, data, pitch only.
- Record a backup video of the full demo at **16:30**.
- The demo laptop is the M4 Pro; nobody runs downloads or benchmarks on it after 16:00.
- Have every model already loaded and warm before walking on stage (one throwaway query each).
