# Agent instructions

1. Run `node security/selfcheck.mjs` before any work and before every commit or push. Non-zero exit: stop and tell the user (rules in `security/AGENT_SECURITY_RULES.md`).
2. **Frontend and test-data work (Lily, Matteo, Gökhan and their agents): read `Papierkram/plan/BRAIN_HUB.md` and `Papierkram/plan/API_GUIDE.md` first**: how to call the models and the brain on Saif's laptop through the shared URL. Then read `Papierkram/plan/RULES.md`, then `Papierkram/plan/ARCHITECTURE.md` (routes, `ItemCard`) and `Papierkram/plan/DESIGN.md` (`Block`). Change a contract there first, then code.
3. Work only in your owner's folder (`Papierkram/plan/FULL_PLAN.md` §5, roles). Code goes in `papierkram-api/` or `papierkram-web/`; decisions and notes go in `Papierkram/`.
4. Everything runs on `127.0.0.1`. No cloud APIs, no telemetry. **Test files only:** use `demo-data/`, `demo-data-plus/` or files the scripts generate; never anyone's personal files. Never commit `data/`, `models/`, `.env*`, or real personal documents.
5. No force-push, no `--no-verify`. Merges to `main` and anything sent to people need the owner's go-ahead.

## Git: small pulls and pushes, on every computer, for every person and agent

Applies to every AI agent and every person, on every laptop that has a clone.

6. **Start of every task:** `git pull --rebase origin <your branch>` (Saif's laptop: `main`; others: your branch from `TEAM.md`).
7. **Commit each working step**, at least every 30 minutes, with a message that says what works now.
8. **Stage only your own files:** `git add <paths>`. Never `git add -A` or `git add .` when another person or agent works in the same folder.
9. **Push right after each commit.** If the push is rejected: `git pull --rebase`, re-run the tests you touched, push again.
10. **Before you stop** (end of an agent turn, laptop closed, hand-over): nothing of yours is uncommitted or unpushed. Check with `git status -sb`: no `ahead`, no own changes.
11. Never force-push, never `--no-verify`, never rewrite pushed history. A conflict you can't resolve: stop and ask the owner of that folder.
12. Commit e-mail: use your GitHub no-reply address, not a personal one: `git config user.email "<id>+<login>@users.noreply.github.com"` (GitHub → Settings → Emails).
