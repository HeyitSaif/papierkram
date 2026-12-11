# Brief for agy (gemini-4-neon-xhigh): optimise Papierkram's local inference infra and prompts

You are reviewing a hackathon project (LOCAL HACK, Berlin, 11 Dec 2026). Code freeze is 16:30 today, demo recording 17:15.
Everything runs offline on one MacBook M4 Pro, 48 GB, all servers bound to 127.0.0.1. Test data only (demo-data*/ folders,
all invented). DO NOT EDIT ANY FILE. Read the code, then print one report to stdout (markdown).

## Stack (read these files)
- Model servers: `papierkram-models/` (start scripts, `stt_server.py`), `scripts/start_models.sh`, `scripts/up.sh`.
  - :8080 chat + tools + vision: Qwen3.5-4B Q4_K_M + MTP (llama-server)
  - :8081 extraction: Qwen3.5-2B (20 fields per file, parallel calls in `papierkram-api/papierkram/extract.py`)
  - :8090 EmbeddingGemma 2 (768-d, text/image/audio)
  - :8091 Moonshine STT (de + en)
  - Your earlier flag recommendations are already applied (commit c496dc2; notes/agy-optimisation-2026-12-11/REPORT.md):
    memory 17.0 GB -> 3.4 GB, 80-check bench 79/80, median answer 6.6 s, slowest 10.1 s.
- Brain API: `papierkram-api/papierkram/` FastAPI + SQLite FTS5 + numpy vectors. Ingest pipeline `ingest.py`
  (OCR/STT -> extract -> rules.py -> filing -> embeddings -> memory.py links -> proactive.py cards).
- Chat: `papierkram-web/app/api/chat/route.ts` (AI SDK streamText, 8 tools, SYSTEM prompt, per-turn note, toModelOutput texts).
  Quick answers without the web app: `papierkram-api/papierkram/manage.py` (`/ask`), context builder `understand.py`.
- Extraction prompts: `papierkram-api/papierkram/extract.py` (another session is changing the TITLE prompt right now; review it anyway).

## Measured problems
- First German turn after an English one took 13.3 s to the first tool call (fixed today: language moved to the per-turn note, 9614e07).
- "Everything about Baufix" answers ~7.5 s and once mixed up who said what (client vs opposing party).
- Small model sometimes invents dates ("31. Februar") or copies prompt examples into titles ("Voice memo: call with the Finanzamt").
- STT: German short dictation came out as English nonsense (language detection).
- Bubble answers run longer than 3 sentences.

## What I want, ranked by gain for the demo, each with: file + exact change (diff or flag), expected gain (ms / GB / quality), risk
1. llama-server flags and slots for :8080 and :8081 under concurrent use (chat while 16 files ingest): ctx, --parallel, cache reuse,
   KV quant, batch/ubatch, MTP draft settings, prompt cache (`cache_prompt`, `--cache-reuse`), mlock, threads, flash attention.
2. Prompt-prefix stability for llama-server's cache in route.ts (what still changes per turn and breaks reuse).
3. The SYSTEM prompt and tool descriptions in route.ts for a 4B model: shorter, clearer, fewer ways to go wrong. Give the rewritten text.
4. The /ask prompt in manage.py and the context format in understand.py: grounding, attribution (who said what), dates only from files.
5. extract.py prompts for the 2B: field list, JSON format, examples that can leak, speed (tokens), parallel split.
6. Anything in ingest that wastes model time (re-embedding, duplicate calls, vision calls that could be skipped).
Keep it concrete and short. No new frameworks, no cloud, nothing that needs a download over 100 MB.
