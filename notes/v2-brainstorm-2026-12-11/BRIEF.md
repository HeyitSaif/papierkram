# Brief: Papierkram v2 — the proactive brain (brainstorm, 11 Dec 2026)

You are one of two independent brainstorms (the other runs on a different model). Think freely, be concrete, and
argue from what is in this repository and what runs on this laptop. Do **not** edit any file except the one output
file you are told to write. Use **test data only** (`demo-data/`, `demo-data-plus/`); never read personal files.

## Where we are (v1, works today)

Papierkram is a local, private AI file brain built at LOCAL HACK (Copernicus Berlin × AMD, local AI). Everything
runs on one laptop (M4 Pro, 48 GB; ~8 GB used by the stack), nothing goes to the cloud. Read these for detail:
`Papierkram/plan/ARCHITECTURE.md`, `INFRA.md`, `API_GUIDE.md`, `VOICE.md`, `VERTICALS.md`, `SEARCH.md`, `POSITIONING.md`,
`DEMO_PLUS.md`, and the code in `papierkram-api/papierkram/` and `papierkram-web/app/api/chat/route.ts`.

- Models (llama-server, each loaded once): Qwen3.5-4B Q4_K_M + MTP (chat, tools, vision, ~50 tok/s) on :8080;
  Qwen3.5-2B (extraction of 20 "verticals" per file, ~95 tok/s) on :8081; EmbeddingGemma 2 (text/image/audio, 768-d)
  on :8090; Moonshine streaming STT DE+EN on :8091 (live transcript over WebSocket). Tesseract OCR. Qwen3.5-9B on disk.
- Brain API (FastAPI, SQLite FTS5 + numpy vectors): ingest → OCR/STT → extraction → filing into folders → digest →
  embeddings; hybrid search; deadlines; `/context`; SSE events. Next.js web: chat (AI SDK, 6 tools) + canvas.
- Known weak spots: the 2B extraction gets some dates wrong (court deadline 17.12 instead of 23.12, "by Monday"
  resolved to the wrong date, invented today's-date deadlines); English-only OCR misreads "O" as "0" in case numbers.

## What v2 must be (Saif's words, cleaned up)

"Make it proactive: a dashboard where you drop a file, it processes the file and has a **ready-made draft** waiting
(the reply letter, the payment, the calendar entry), and it **keeps context and memory** for it (the case, the person,
the history). Tools, memory and skills should plug in **automatically on the backend**, and the AI should handle tools,
memory and skills by itself, while staying **lean, fast and optimised**." Target users from POSITIONING.md:
households, law firms (Kanzlei), medical practices — all with German paperwork.

## Questions to answer

1. **Landscape.** Which local / open-source projects exist today for: agent memory (e.g. mem0, Letta, Zep/Graphiti,
   cognee, MemOS…), agent runtimes and tool calling (smolagents, PydanticAI, LangGraph, MCP servers, Agent Skills…),
   document parsing (Docling, Marker, MinerU, olmOCR, PaddleOCR…), local stacks (Ollama, LM Studio, AnythingLLM,
   Open WebUI, Khoj, paperless-ngx/-gpt/-ai…), and **AMD's own local-AI stack** (GAIA, Lemonade Server, Ryzen AI NPU,
   ROCm/Vulkan llama.cpp). For each relevant one: what we'd take (code, idea or nothing), licence, and the cost in
   memory/latency/complexity. Prefer ideas over new dependencies.
2. **Proactive pipeline.** What happens after a file is dropped: triage → which "skill" applies → draft → where it
   appears on the dashboard → how the user approves/edits/sends. Which drafts are worth it (reply letter, objection
   with deadline, payment, calendar, task, hand-off to an advisor…)? Event-driven or scheduled?
3. **Memory.** How to keep context per case / person / organisation / thread across files and chats, locally and
   cheaply (we already have SQLite + extracted entities + reference ids). Entity graph? Case files? Summaries that
   roll up? What does the model see at each step, and how many tokens?
4. **Tools and skills that plug in automatically.** A skill format (folder with a SKILL.md + template + checks?) that
   the backend discovers at start; how the router picks a skill without a big model (rules + embeddings + the 2B/4B
   with JSON schema); how to keep the tool list the 4B sees small; MCP or not.
5. **Lean, fast, optimised.** Latency budget per step on this laptop, what runs in the background vs on click,
   KV-cache/prefix reuse, which model does which job (2B vs 4B vs 9B), batching, what to precompute at ingest.
   What must NOT be added.
6. **Winning the hackathon.** The 3-minute demo story for v2, the AMD angle, and the "wow" moment.
7. **Build plan.** Phases with hours and owners (backend Saif, frontend Lily + Matteo, test data/pitch Gökhan),
   what to cut, and the risks.

Write in plain English, with tables where they help. Be opinionated: give one recommendation per question, not a survey.
