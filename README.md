# Papierkram — LOCAL HACK (Copernicus Berlin × AMD, 11 Dec 2026)

A private, offline brain for your files: drop in letters, PDFs, menus, voice memos and meeting notes; a local model answers 20 questions about each, files it by category and date, and you find anything by chatting. The right half of the screen shows the answer: a grid, the file itself, or a generated view.

## Read first

- **Technical documentation:** [`docs/TECHNICAL.md`](docs/TECHNICAL.md): architecture, why each model, how we made it accurate and fast, with the measured numbers.
- **Pitch package:** [`Papierkram/pitch/README.md`](Papierkram/pitch/README.md): the final video, deck, script and submission document.

## Folder map

| Folder | What it holds | In git |
|---|---|---|
| [`Papierkram/`](Papierkram/README.md) | The project brain: plan, team, design, model notes, meetings, notes | yes |
| `papierkram-api/` | Python backend: ingest, 20 verticals, hybrid search, file serving | yes |
| `papierkram-web/` | Next.js app: assistant-ui chat (left) + canvas (right) | yes |
| `papierkram-models/` | Tested model setup: `MODELS_READY.md`, start scripts (chat, extract, embeddings, Qwen4 option, speech), test scripts and test clips. Copied from the model session on 11 Dec | yes |
| `scripts/` | **`up.sh`**, **`ask.sh`** (chat test from the terminal), (load all models once, warm, start API + web, status table), `down.sh`. Models: `start_models.sh`, `check_models.sh`, `stop_models.sh`. App: `start_all.sh` (API :8765 + web :3000, logs in /tmp), `seed_demo.sh` (upload demo-data/), `reset_brain.sh` (empty data/brain, asks for yes), `make_demo_data.py` (writes the synthetic demo files) | yes |
| `data/brain/` | The filed user data the app writes (category/YYYY-MM, digests, index) | skeleton only |
| `demo-data/` | The 10 invented demo files (household: letters, bills, menus, voice memos) | yes |
| `demo-data-plus/` | 21 invented files (invoices due soon, a patient file, a court case, scans, voice) + 8 public ZUGFeRD e-invoices; see `Papierkram/plan/DEMO_PLUS.md` | yes |
| `models/` | Symlink to `~/Models/hackathon`: the model weights (~30 GB), used by the start scripts | no |
| `security/` | Organisation self-check | yes |

## Start here
0. [`TEAM.md`](TEAM.md): who owns which folder, the branches, `./scripts/setup.sh`.
0. [`Papierkram/plan/BRAIN_HUB.md`](Papierkram/plan/BRAIN_HUB.md): **the plan for every client**: which model does what, search, the 8 tools, drop zone, pointing at files, the floating assistant, build list.
0. [`Papierkram/plan/V2_PLAN.md`](Papierkram/plan/V2_PLAN.md): **v2, the proactive brain**: drop a file, get a ready draft, with memory across files. Today's slice per person, demo, decisions.
0a. [`Papierkram/plan/API_GUIDE.md`](Papierkram/plan/API_GUIDE.md): **frontend team, start here.** How to build against the models and brain on Saif's laptop through one shared URL (`scripts/share.sh`), every route with real responses, voice modes.
0b. [`Papierkram/plan/POSITIONING.md`](Papierkram/plan/POSITIONING.md): who it is for (healthcare, law firms), competitors, pitch-deck outline. Owner: Gökhan.
0b2. [`Papierkram/plan/EXAMPLES_SUMMARISE_FIND_ORGANISE.md`](Papierkram/plan/EXAMPLES_SUMMARISE_FIND_ORGANISE.md): **what it does today, tested**: summarise, find and organise examples with the exact call, the real answer, the timing, what's safe to claim and the gaps.
0b3. [`Papierkram/plan/USE_CASES.md`](Papierkram/plan/USE_CASES.md): **four real-life stories** (Priya's Blue Card appointment, household bills, a GP practice, a law firm): steps in the web app, the bird and the API, real answers and timings, gaps.
0c. [`Papierkram/plan/DEMO_PLUS.md`](Papierkram/plan/DEMO_PLUS.md): the wider test set (invoices, patient file, court case) and the due-soon check. Test files only, never personal data.
1. [`Papierkram/plan/FULL_PLAN.md`](Papierkram/plan/FULL_PLAN.md): the day: what, who, when, the demo.
2. [`Papierkram/plan/RUNBOOK.md`](Papierkram/plan/RUNBOOK.md): start, check, reset, change, fix.
3. [`Papierkram/plan/ARCHITECTURE.md`](Papierkram/plan/ARCHITECTURE.md) and [`DESIGN.md`](Papierkram/plan/DESIGN.md): how it is built and how it looks.
4. [`Papierkram/plan/RULES.md`](Papierkram/plan/RULES.md): rules for people and agents.
5. Design canvas: https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL

## Run the models
```bash
./scripts/up.sh          # everything: 4 model servers, API :8765, web :3000
./scripts/up.sh status   # what runs, RAM per process
```
Test the chat from the terminal: `./scripts/ask.sh "bring me my food menus"`. Ports and memory: `Papierkram/plan/INFRA.md`. Chat stays on Qwen3.5-4B; other models are in `papierkram-models/MODELS_READY.md`.

## Run the app
```bash
./scripts/start_all.sh          # API on 127.0.0.1:8765, web on http://127.0.0.1:3000
./scripts/seed_demo.sh          # ingest demo-data/ (first: cd papierkram-api && uv run python ../scripts/make_demo_data.py)
(cd papierkram-api && uv run pytest -q)
```
