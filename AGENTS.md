# Agent instructions

1. Run `node security/selfcheck.mjs` before any work and before every commit or push. Non-zero exit: stop and tell the user (rules in `security/AGENT_SECURITY_RULES.md`).
2. Read `Papierkram/plan/RULES.md`, then `Papierkram/plan/ARCHITECTURE.md` (routes, `ItemCard`) and `Papierkram/plan/DESIGN.md` (`Block`). Change a contract there first, then code.
3. Work only in your owner's folder (`Papierkram/plan/FULL_PLAN.md` §5, roles). Code goes in `papierkram-api/` or `papierkram-web/`; decisions and notes go in `Papierkram/`.
4. Everything runs on `127.0.0.1`. No cloud APIs, no telemetry. Never commit `data/`, `demo-data/`, `models/`, `.env*`, or real personal documents.
5. No force-push, no `--no-verify`. Merges to `main` and anything sent to people need the owner's go-ahead.
