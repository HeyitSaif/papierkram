# Runbook: how to make it work

**Update when:** a command, script, check or fix below changes.
**Last verified:** 2026-12-11 11:50 on the demo Mac (M4 Pro 48 GB). Every command on this page was run once.

All commands run from the project root:

```bash
cd ~/Documents/Work/hackathons/papierkram-local-hack
```

## 1. Start everything (one command, ~1–2 min cold)

```bash
./scripts/up.sh
```

It starts the four model servers, waits for each `/health`, warms each model with a throwaway request, starts the brain API and the web app, then prints:

```
PORT   ROLE             MODEL                                          RAM_GB
8080   chat + vision    Qwen3.5-4B Q4_K_M MTP + mmproj F16               4.12
8081   extraction       Qwen3.5-2B Q4_K_M MTP + mmproj                   2.25
8090   embeddings       EmbeddingGemma 2 Q4 + mmproj Q8                  0.63
8091   speech-to-text   moonshine (loaded once)                          0.89
8765   brain API        FastAPI + SQLite + numpy                         0.10
3000   web              Next.js + assistant-ui                           0.04
```

Open **http://127.0.0.1:3000** (never `localhost`).

| Command | Does |
|---|---|
| `./scripts/up.sh status` | Status table only |
| `./scripts/down.sh` | Stop web, API and all four model servers |
| `WEB_MODE=dev ./scripts/up.sh` | Web in dev mode (hot reload) instead of build + start |
| `STT_ENGINE=parakeet ./scripts/up.sh` | Parakeet speech-to-text (stop :8091 first) |
| `tail -f /tmp/papierkram-api.log` | API log; models: `/tmp/papierkram-<port>.log`; web: `/tmp/papierkram-web.log` |

## 2. Check it works (2 minutes)

```bash
./scripts/check_models.sh                                   # 8080 ok, 8081 ok, 8090 ok, 8091 ok
curl -s 127.0.0.1:8765/stats | python3 -m json.tool | head  # file counts, queue empty
./scripts/ask.sh "bring me my food menus"                   # search_files -> many, 3 menus
./scripts/ask.sh "Was hat Frau Schneider am Telefon gesagt?" # single -> the memo at 19.14 s, German answer
./scripts/ask.sh "What do I have to do this month?"         # get_deadlines -> 7 deadlines
./scripts/ask.sh "Compare my food menus: which has vegan dishes under 12 euros?"  # search, then compare drawn
python3 scripts/demo_check.py                                # the 5 demo questions as ONE conversation (~45 s); compare with PITCH.md §1
```

Put the brain back to the checked demo state at any time (seconds, no re-seeding): `./scripts/restore_demo.sh`. Save a new state with `./scripts/restore_demo.sh save` (stops and restarts the API).

Then in the browser: ask "bring me my food menus" → grid on the right; click a menu → viewer + facts; ◀ goes back.

## 3. Reset the brain for the demo (do it once, before 16:00)

The QA run left an 11th file (a second Finanzamt letter with the same tax number). Start the demo from the 9 seeded files and drop the Finanzamt letter live:

```bash
kill $(lsof -tiTCP:8765 -sTCP:LISTEN)               # stop the API (reset refuses while it runs)
./scripts/reset_brain.sh                            # type: yes
mkdir -p demo-data/live && mv demo-data/2026-11-28_brief_finanzamt_erinnerung.png demo-data/live/
./scripts/start_all.sh                              # API back up (models are still running)
./scripts/seed_demo.sh                              # 9 files; all ready in ~1.5–2 min
curl -s 127.0.0.1:8765/stats | python3 -m json.tool # wait until nothing is processing
```

On stage, drag `demo-data/live/2026-11-28_brief_finanzamt_erinnerung.png` into the chat; it is read and filed in ~15–25 s.

## 4. Team setup (11:15–12:00)

**Make the repo (Saif, once). Done 11 Dec, commit e4f781b. Kept for reference:**

```bash
node security/selfcheck.mjs                         # must say CLEAN
git commit -m "Papierkram: plan, brain API, web app, model scripts"
gh repo create papierkram --private --source . --push   # then invite the team on GitHub
```

`data/`, `demo-data/`, `models/`, `.env*`, `node_modules`, `.next` and `.venv` are git-ignored.

**Where teammates run things:** models listen on the demo Mac's `127.0.0.1` only, so a teammate's laptop can't reach them. Pick one:
1. **Code on your laptop, run on the demo Mac** (simplest): push to your branch; Saif pulls and runs `./scripts/up.sh`.
2. **Run the whole stack on your own Mac** (Apple Silicon, ≥ 16 GB): copy the 6.5 GB of models from the demo Mac (USB-C SSD or AirDrop; list below), `brew install llama.cpp ffmpeg poppler uv node`, then `./scripts/up.sh`.
3. UI-only work (canvas, design): `WEB_MODE=dev ./scripts/up.sh` on the demo Mac and work at that keyboard, or on your laptop against mock data.

Model files for option 2 (paths under `~/Models/hackathon/`): `akte-models/qwen35-4b-mtp/`, `bench/qwen/mmproj-Qwen3.5-4B-F16.gguf`, `akte-models/qwen35-2b-mtp/`, `akte-models/qwen35-2b-mmproj/`, `embeddinggemma-2/{embeddinggemma-2-UD-Q4_K_XL,mmproj-Q8_0}.gguf`, `moonshine/download.moonshine.ai/model/{small-streaming-de,medium-streaming-en}/`, and the `.venv` with moonshine-voice. Then make the `models` symlink point at the copy.

**Repo and branches (done 11 Dec, 13:10):** [github.com/HeyitSaif/papierkram](https://github.com/HeyitSaif/papierkram) (private).
- **`backend`** belongs to Saif: API, models and the chat agent.
- **`frontend`** is the team's branch, with `frontend-<name>` branches off it.
- Teammate setup is `./scripts/setup.sh frontend|backend`.
- Small commits every 30–45 min; merge into `main` only with Saif's OK. No force-push, no `--no-verify`.
- Who owns which folder: [`../../TEAM.md`](../../TEAM.md).

## 5. How to change common things (and test the change)

| I want to… | Edit | Test with |
|---|---|---|
| Add or fix one of the 20 verticals | `papierkram-api/papierkram/extract.py` (schema + prompt + `normalize`), note it in `VERTICALS.md` | `curl -X POST 127.0.0.1:8765/items/<id>/reingest`, then `curl 127.0.0.1:8765/items/<id>` |
| Add a synonym (Speisekarte ↔ menu) | `papierkram-api/papierkram/search.py` (`expand`) | `curl "127.0.0.1:8765/search?q=Speisekarte"` |
| Tune single / many | `search.py` floors and the mode block | the queries in §2 + your test list in `SEARCH.md` |
| Change what the chat says or which tool it picks | `papierkram-web/app/api/chat/route.ts` (`SYSTEM`, tool descriptions) | `./scripts/ask.sh "…"` |
| Add a tool | `route.ts` (`tools`) + a chip and view in `components/chat/tool-ui.tsx` | `ask.sh`, then the browser |
| Add a canvas block | `lib/blocks.ts` (zod) + `components/canvas/generated-view.tsx` + the tool description in `route.ts` | ask for a view that needs it |
| Restyle | `styles/tokens.css` values come from `Papierkram/design/TOKENS.md`; components in `components/` | browser |

After API changes: restart the API (`kill $(lsof -tiTCP:8765 -sTCP:LISTEN); ./scripts/start_all.sh`) and run `cd papierkram-api && uv run pytest -q` (13 tests, ~35 s).
After web changes: dev mode reloads by itself; in prod mode run `./scripts/start_all.sh` after killing :3000 (it rebuilds).

## 6. When something breaks

| Symptom | Look at | Fix |
|---|---|---|
| A port is DOWN in `up.sh status` | `tail /tmp/papierkram-<port>.log` | `./scripts/up.sh` again (it starts only what is missing) |
| Top bar says "brain API offline" | `/tmp/papierkram-api.log` | `./scripts/start_all.sh` |
| A file stays "processing" | `curl 127.0.0.1:8765/stats` (queue), API log | `curl -X POST 127.0.0.1:8765/items/<id>/reingest` |
| Chat answers without opening anything | `./scripts/ask.sh "<same question>"`: which tool, which query? | Tighten the system prompt or tool description in `route.ts` |
| Wrong file for a search | `curl "127.0.0.1:8765/search?q=…"`: look at `why` and the scores | Synonym, floor or field weight in `search.py` |
| Compare says "unknown ids" | expected when no search ran first | The model recovers by searching; if not, ask "bring me my menus" first |
| Mac slows down, swap | `./scripts/up.sh status` (free memory) | Close Chrome tabs and other apps; never start the Qwen4 script next to the others |
| Port already in use by something else | `lsof -nP -iTCP:<port> -sTCP:LISTEN` | Stop that process, then `./scripts/up.sh` |
| Web build fails | `/tmp/papierkram-web-build.log` | Fix the TypeScript error it names; `cd papierkram-web && npx tsc --noEmit` |

## 7. Demo hour checklist (16:00–17:15)

1. 16:00 feature freeze. Commit and merge what works.
2. Reset and reseed the brain (§3) if not done.
3. 16:15 Wi-Fi off. Run the demo script from [DEMO.md](DEMO.md) end to end; check nothing breaks offline.
4. 16:30 Record the backup video (QuickTime screen recording) and copy it to a second laptop.
5. 16:45 `./scripts/up.sh` (warms the models), then one throwaway question in the browser.
6. Close everything else. Browser zoom 110 %, Do Not Disturb on, charger plugged in.
7. Rehearse twice; ≤ 3:00.
