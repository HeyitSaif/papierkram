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

## Contract (backend → UI)

**WebSocket `ws://127.0.0.1:8765/voice/live?lang=de|en`**

Client → server:
- binary frames: 16 kHz mono PCM, Int16 little-endian, ~100–250 ms each (AudioWorklet; downsample from 48 kHz in the worklet)
- `{"type": "end"}` when the user stops (button up / silence ≥ 1.2 s in voice-only mode)

Server → client:
- `{"type": "partial", "line": 3, "text": "Wann muss ich die Steuer"}` — the line is still changing
- `{"type": "final", "line": 3, "text": "Wann muss ich die Steuererklärung abgeben?", "start_s": 4.1, "end_s": 6.8}`
- `{"type": "done", "text": "<all final lines joined>", "lines": [...]}` after `end`; the UI sends `text` to `/api/chat`
- `{"type": "error", "message": "..."}`

**Chat:** `POST /api/chat` as today plus `"voice": true` → short spoken-style answer.

**Save transcript:** `POST /voice/save {"lines": [...], "title": "..."}` → ingested like a text note, returns the file id.

Fallback if streaming is not stable by 15:30: push-to-talk with the one-shot `POST :8091/transcribe` that works today
(transcript appears when the user lets go, ~1 s).

## Ideas taken from paperless-ai

- Deadlines as an iCal feed (`GET /deadlines.ics`), so they show up in Calendar.
- Prompt rules per document kind (menu, letter, bill) instead of one prompt for all.
- Answers always cite their source files (we already do: the canvas opens the file).
