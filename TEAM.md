# Team: who works where, and how

**Repo:** private, one repo for everything: https://github.com/HeyitSaif/papierkram.
- One clone gets the web app, the API, the model scripts and the plan.
- Read first: [`Papierkram/plan/FULL_PLAN.md`](Papierkram/plan/FULL_PLAN.md) (the day) and [`Papierkram/plan/PITCH.md`](Papierkram/plan/PITCH.md) (the 2-minute submission).

## Who owns what

**Rule for people and AI agents: test files only.** Never use anyone's personal files; use `demo-data/`, `demo-data-plus/` or files the scripts generate.

| Area | Owner | Folders |
|---|---|---|
| **Backend**: brain API, models, model speed | Saif ([HeyitSaif](https://github.com/HeyitSaif)) | `papierkram-api/`, `papierkram-models/`, `scripts/`, `papierkram-web/app/api/` (chat agent + API proxy) |
| **Frontend**: chat UI, canvas, look | Lily ([creatiai](https://github.com/creatiai)) and Matteo ([Matteomio16](https://github.com/Matteomio16)) | `papierkram-web/components/`, `papierkram-web/app/{page,layout}.tsx`, `papierkram-web/app/globals.css`, `papierkram-web/styles/` |
| **Test data, use cases, pitch deck** | Gökhan ([gokhanpasli](https://github.com/gokhanpasli)) | `demo-data/`, `demo-data-plus/`, `scripts/make_demo_plus.py`, `Papierkram/plan/DEMO_PLUS.md`, `Papierkram/plan/POSITIONING.md`, `Papierkram/plan/PITCH.md` |
| **Shared contract**: change together | both | `papierkram-web/lib/brain.ts` (API types), `lib/blocks.ts` (canvas blocks), [`ARCHITECTURE.md`](Papierkram/plan/ARCHITECTURE.md) §5–6 |

Need a new field or route from the API? Say so in the chat and write it into ARCHITECTURE.md. Saif adds it on `backend`.

## Branches

```
main            demo-ready. Merges only with Saif's OK.
├─ backend      Saif: API, models, chat agent
└─ frontend     Lily and Matteo's shared branch
   ├─ frontend-<name>   your own branch; merge it into frontend when it works
```

- Start: `git switch frontend && git pull && git switch -c frontend-<yourname>`.
- **Commits:** small, at least every 30 min, pushed right after; pull before each task; stage only your own files. Same rule for AI agents on every laptop (`AGENTS.md` §Git).
- **Staying current:** `git pull origin main` into your branch now and then.
- **Merging:** `frontend` → `main`, and `backend` → `main`, with Saif's OK at the checkpoints (13:00, 14:00, 15:00, 16:00).
- **Never:** force-push or `--no-verify`.

## Setup on your Mac

**The models run only on Saif's laptop, which is also the demo machine.** Git holds code only: no model files, no brain data, no snapshots (all git-ignored).

```bash
git clone https://github.com/HeyitSaif/papierkram.git && cd papierkram
./scripts/setup.sh frontend     # everyone on the UI: installs the web app (npm, no install scripts)
```

`./scripts/setup.sh backend` exists for the demo laptop only. It checks the 6.5 GB of model files there.

## Seeing your UI with real answers

The UI needs the brain API (:8765) and the chat model (:8080). Both run only on Saif's laptop. Two options:

1. **Run the UI on Saif's laptop** (always works):
   - `git pull` your branch there;
   - run `cd papierkram-web && npm run dev -- -p 3002`, next to the demo app on :3000.
2. **From your own laptop:**
   - this needs Saif to open the API and chat model to the room network (by default they answer only on his laptop);
   - you then set `BRAIN_URL` / `CHAT_BASE_URL` in `papierkram-web/.env.local` to his address, and `npm run dev`.

Without either option, pure layout work still runs with `npm run dev`. The chat and canvas then show their error and empty states.

## Before you push

```bash
node security/selfcheck.mjs                 # must say CLEAN (organisation rule)
cd papierkram-web && npm run typecheck      # frontend
cd papierkram-api && uv run pytest -q       # backend
python3 scripts/demo_check.py               # on the demo Mac: the 5 demo answers still right
```

## Rules

Full list: [`Papierkram/plan/RULES.md`](Papierkram/plan/RULES.md).
- Everything on `127.0.0.1`, no cloud calls.
- Installs: `npm … --ignore-scripts`.
- Demo data is invented; no real documents.
- No secrets in git (`.env*` is ignored).
