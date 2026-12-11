# papierkram-web

Next.js 16 (App Router) + assistant-ui + AI SDK 7 + Tailwind 4 on 127.0.0.1:3000: chat left, canvas right.
Spec: `../Papierkram/plan/DESIGN.md`, `ARCHITECTURE.md` (chat tools). Model rules: `RULES.md` § "Model behaviour".

## Run
```bash
npm install --ignore-scripts --no-audit --no-fund   # organisation rule; the build needs no install scripts
npm run dev        # http://127.0.0.1:3000 (telemetry off, bound to 127.0.0.1)
npm run build && npm run start                      # production
npm run typecheck
```
Needs the API on 127.0.0.1:8765 and the chat model on 127.0.0.1:8080 (`../scripts/start_all.sh` starts both app servers).
Config (`.env.example`): `BRAIN_URL`, `CHAT_BASE_URL` (http://127.0.0.1:8080/v1), `CHAT_MODEL`.

Test the chat without a browser:
```bash
curl -s -N -X POST 127.0.0.1:3000/api/chat -H 'content-type: application/json' \
  -d '{"messages":[{"id":"m1","role":"user","parts":[{"type":"text","text":"Bring me my food menus"}]}]}'
```

## How it fits together
| Path | Does |
|---|---|
| `app/api/chat/route.ts` | `streamText` against llama-server with 5 tools (`search_files`, `open_file`, `browse_folder`, `get_deadlines`, `render_canvas`) that call the brain API; the model sees a compact text summary of each result (`toModelOutput`) |
| `app/api/brain/[...path]/route.ts` | Streaming same-origin proxy to the API (SSE, multipart upload, Range for audio seeking) |
| `components/chat/` | Thread written by hand from assistant-ui primitives; tool chips (`tool-ui.tsx`); drop-to-ingest attachment adapter; ingest toasts from SSE |
| `lib/canvas-store.ts` | zustand: the canvas view + back/forward history. Set from TOOL RESULTS (once per toolCallId) and from a speculative `/search` on submit, never from model text |
| `components/canvas/` | grid/list cards, folder, timeline, empty state, generated blocks, viewers (image zoom/pan + OCR text, PDF iframe `#page=`, audio waveform + transcript seek to `hit.start_s`, markdown), facts drawer with question chips |
| `lib/blocks.ts` | zod catalogue for `render_canvas`; invalid blocks are dropped one by one and counted ("could not draw one part") |
| `styles/tokens.css` | The one tokens file (CSS custom properties: neutral greys, accent #ED1C24, Inter); `app/globals.css` maps them into Tailwind |
