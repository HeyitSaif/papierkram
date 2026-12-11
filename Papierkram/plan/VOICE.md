# Voice: live chat, live transcript, voice-only mode

**Decided 11 Dec (Saif):** Papierkram stays our own build on our model stack. paperless-ai (MIT) is inspiration,
not a base (verdict and numbers: `../../notes/search-bench-2026-12-11/RESULTS.md` §4). What sets us apart: one laptop,
Wi-Fi off, every kind of file, and now you can talk to it.

Split: **backend = Saif** (speech server, API, chat route). **UI = teammates** (`components/chat/`, canvas).

## What the user gets

1. **Live transcript.** Press the mic: words appear while you speak (grey while a line is still changing, ink when final).
2. **Live chat.** When you stop, the transcript goes to the chat as your message; the answer streams in and the canvas
   opens the file, as in typed chat.
3. **Voice-only mode.** A full-screen mode with no typing: listen → answer is spoken aloud → listen again.
   Captions of both sides stay on screen; the canvas still shows the file. Speaking while it talks stops the voice (barge-in).
4. **Transcripts are files.** A finished conversation can be saved to the brain (`notes/`), so it is searchable like a voice memo.

## Models (all already loaded, nothing to download)

- Speech in: Moonshine `small-streaming-de` / `medium-streaming-en` on :8091, real streaming API
  (`Transcriber.create_stream`, `add_audio`, listeners with `TranscriptEvent`).
- Thinking: the chat route as today (Qwen3.5-4B on :8080 + tools). With `voice: true` the system prompt asks for
  ≤ 2 short sentences, no tables or lists, and names the file.
- Speech out: the browser's `speechSynthesis` with a macOS on-device voice (German: Anna; English: Samantha).
  Offline, no model. A local TTS model (Piper, Kokoro) only after the demo.

## Status: backend done (11 Dec, 13:55)

| Piece | Where | Tested |
|---|---|---|
| Live transcript | WS `/voice/live` in `papierkram-api/papierkram/voice.py` → Moonshine streaming in `papierkram-models/stt_server.py` (`/stream/*`) | demo memo (34 s, German) on :8765 and through the ngrok tunnel: first words after 0.8 s, 4 lines, one `final` per line; `tests/test_voice.py` |
| Voice answers | `"voice": true` in `papierkram-web/app/api/chat/route.ts` | 1–2 spoken sentences, no markdown or file ids, also for overviews and lists |
| Save conversation | `POST /voice/save` | becomes a markdown note in the brain, searchable; `tests/test_voice.py` |
| Health | `GET /voice/health` → `{"ok", "live", "engine", "streams"}` | |

The push-to-talk fallback below is no longer needed, but `/transcribe` still works.
Saif's own web on :3000 runs `next start`: it gets `voice: true` after `npm run build` and a restart.

## Contract (backend → UI)

**WebSocket `/voice/live?lang=de|en`** (`ws://127.0.0.1:8765/…` locally, `wss://<ngrok host>/…` through the tunnel)

Client → server:
- binary frames: 16 kHz mono PCM, Int16 little-endian, ~100–250 ms each (AudioWorklet; downsample from 48 kHz in the worklet)
- `{"type": "end"}` when the user stops (button up / silence ≥ 1.2 s in voice-only mode)

Server → client:
- `{"type": "ready", "lang": "de", "sample_rate": 16000, "format": "pcm_s16le"}` — first message; send audio after it
- `{"type": "partial", "line": 3, "text": "Wann muss ich die Steuer"}` — the line is still changing
- `{"type": "final", "line": 3, "text": "Wann muss ich die Steuererklärung abgeben?", "start_s": 4.1, "end_s": 6.8}`
- `{"type": "done", "text": "<all final lines joined>", "lines": [{line, text, start_s, end_s}], "audio_s": 34.1, "lang": "de"}`
  after `end`; the UI sends `text` to `/api/chat`
- then `ready` again: keep the socket open for the whole voice-only conversation, one `end` per turn
- `{"type": "error", "message": "..."}` — speech server down or the stream expired (idle > 2 min); the socket closes

`line` counts 0, 1, 2 … per turn. Key the transcript by it: a `partial` or `final` with the same `line` replaces the old text.
Each line gets exactly one `final`. One turn holds one model: while a live turn runs, an upload's transcription waits.

**Chat:** `POST /api/chat` as today plus `"voice": true` → at most 2 short spoken sentences, plain text (no `**`, lists or
file ids: the route strips them from the stream), dates and amounts written to be read aloud. The canvas still opens
the file. Send the text to `speechSynthesis` as it arrives, sentence by sentence.

**Save transcript:** `POST /voice/save` with
`{"title": "Voice chat about the Finanzamt", "lang": "de", "lines": [{"speaker": "Du", "text": "…", "start_s": 0.0}, {"speaker": "Papierkram", "text": "…"}]}`
→ the ingest card of a new note (`{"id": "f_…", "status": …}`), filed and searchable like an upload. `speaker` and
`start_s` are optional. Empty `lines` → 400.

Fallback if streaming is not stable by 15:30: push-to-talk with the one-shot `POST :8091/transcribe` that works today
(transcript appears when the user lets go, ~1 s).

## Ideas taken from paperless-ai

- Deadlines as an iCal feed (`GET /deadlines.ics`), so they show up in Calendar.
- Prompt rules per document kind (menu, letter, bill) instead of one prompt for all.
- Answers always cite their source files (we already do: the canvas opens the file).
