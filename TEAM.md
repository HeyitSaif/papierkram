# Team: who works where, and how

**Repo:** private, one repo for everything: https://github.com/HeyitSaif/papierkram.
- One clone gets the web app, the API, the model scripts and the plan.
- Read first: [`Papierkram/plan/FULL_PLAN.md`](Papierkram/plan/FULL_PLAN.md) (the day) and [`Papierkram/plan/PITCH.md`](Papierkram/plan/PITCH.md) (the 2-minute submission).

## Who owns what

| Area | Owner | Folders |
|---|---|---|
| **Backend**: brain API, models, model speed | Saif | `papierkram-api/`, `papierkram-models/`, `scripts/`, `papierkram-web/app/api/` (chat agent + API proxy) |
| **Frontend**: chat UI, canvas, look, slides | the team | `papierkram-web/components/`, `papierkram-web/app/{page,layout}.tsx`, `papierkram-web/app/globals.css`, `papierkram-web/styles/` |
| **Shared contract**: change together | both | `papierkram-web/lib/brain.ts` (API types), `lib/blocks.ts` (canvas blocks), [`ARCHITECTURE.md`](Papierkram/plan/ARCHITECTURE.md) §5–6 |

Need a new field or route from the API? Say so in the chat and write it into ARCHITECTURE.md. Saif adds it on `backend`.

## Branches

```
main            demo-ready. Merges only with Saif's OK.
├─ backend      Saif: API, models, chat agent
└─ frontend     the team's shared branch
   ├─ frontend-<name>   your own branch; merge it into frontend when it works
```

- Start: `git switch frontend && git pull && git switch -c frontend-<yourname>`.
- **Commits:** small, every 30–45 min.
- **Staying current:** `git pull origin main` into your branch now and then.
- **Merging:** `frontend` → `main`, and `backend` → `main`, with Saif's OK at the checkpoints (13:00, 14:00, 15:00, 16:00).
- **Never:** force-push or `--no-verify`.

## Setup on your Mac

```bash
git clone https://github.com/HeyitSaif/papierkram.git && cd papierkram
./scripts/setup.sh frontend     # UI people: installs the web app (npm, no install scripts)
./scripts/setup.sh backend      # API + models: uv venv, checks the 6.5 GB of model files
```

The script prints a `brew install …` line for any missing tool, and a list of any missing model files.

## Frontend without the models

The UI needs the brain API (:8765) and the chat model (:8080). These run on the demo Mac (Saif's). Pick one:

1. **Copy the models** (Apple Silicon, ≥ 16 GB RAM):
   - get the 6.5 GB folder from the demo Mac by AirDrop or a USB-C SSD;
   - run `ln -s ~/Models/hackathon models`, then `./scripts/setup.sh backend && ./scripts/up.sh`.
   - Everything then runs on your Mac.
2. **Use the demo Mac over the network**:
   - Saif starts the API and chat model so they listen on the network (they listen only on 127.0.0.1 by default; this needs his OK).
   - You set `BRAIN_URL` and `CHAT_BASE_URL` in `papierkram-web/.env.local` to the demo Mac's address, then `npm run dev`.
3. **Work at the demo Mac**: `cd papierkram-web && npm run dev` on another port (`-p 3002`), next to the running app.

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
