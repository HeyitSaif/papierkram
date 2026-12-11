# Papierkram overlay: the floating paper bird

A small always-on-top bird you drag anywhere. Away from an edge it is glass; drop it on a screen edge and it becomes an ink tab. Owner: Matteo (frontend + form filling). Talks to `127.0.0.1` by default.

**Teammates: start with [TRY.md](TRY.md)** (`npm run try`: the bird + dashboard against Saif's shared test brain). `npm run shared` starts only the bird against it; `--api=<url>` points it anywhere. Over a non-local URL the bird says "shared test brain" instead of "on this Mac", and media load through a `brain://` protocol in the main process (sends `ngrok-skip-browser-warning`).

| Do | How |
|---|---|
| Ask | Click the bird (or ⌥Space). Streams from the web app's chat agent (`:3000/api/chat`, `client: "bubble"` for short panel answers), shows the files it used. ⤢ opens `/dashboard?q=…` |
| File something | Drop files on the bird, or put them in `~/Papierkram Inbox`. Uses `POST :8765/ingest` and the `/events` stream (Received → Reading → Filed + EINGEGANGEN stamp) |
| What's due | Calendar icon: `/deadlines` for the next 45 days |
| Fill a PDF form | Drop a fillable PDF: fields are filled from `/search` + `/context` + the 4B via the hub's `/v1`, each value shows its source file, gaps are marked; numbers not found in your files are dropped; masked IBANs are never filled. "Save filled PDF" writes `<name>_filled.pdf` next to it |
| Fill a field in any app (macOS) | Click into the field, then the form icon: "my tax number" → value + source → "Put it in Safari" pastes it |
| Fill a whole form in any app (macOS) | "Fill the whole form": screenshot → 4B vision reads the labels in Tab order → plan with sources → you confirm → pasted field by field with Tab. You submit |
| Speak | Mic button in the ask pill: click, talk, it stops when you pause (⇧-click for German). Audio goes over the main process to the hub's WebSocket `/voice/live` (16 kHz Int16), the words appear as you speak, the question goes to `:3000/api/chat` with `voice: true`, and the short answer is read aloud with the Mac's offline voices (Samantha, Anna). Test or record without a person: `PAPIERKRAM_FAKE_MIC=<file.wav>` or `node scripts/drive.mjs --wav=<file.wav> [--mock]` |
| Ask about your screen | Eye button in the ask pill: screenshot (the bird excluded) → `POST /screen/context` → matching files; the next questions go to `/api/chat` with `screen: {screen_id}` |
| Dashboard | Last icon, or right-click → Open Papierkram: `http://127.0.0.1:3000/dashboard` in a native window |

## Run on the Mac

```bash
cd papierkram-overlay
npm ci --ignore-scripts
node node_modules/electron/install.js   # downloads the Electron binary (the one install step that needs Wi-Fi)
npm start                               # real brain: needs ./scripts/up.sh
npm run mock                            # demo data, no brain needed
```

**Permissions (once, for the fill-anywhere features):** System Settings → Privacy & Security → **Accessibility** and **Screen Recording**: allow the app you launch from (Terminal / iTerm) and `Electron`. Restart the overlay after granting.

Follows `Papierkram/plan/BRAIN_HUB.md`: talks only to the hub (`:8765`, model calls via its `/v1` gateway) and the agent (`:3000/api/chat` with `client: "bubble"`), never to a model port.

Env: `PAPIERKRAM_API` (default `http://127.0.0.1:8765`), `PAPIERKRAM_WEB` (`:3000`), `PAPIERKRAM_CHAT_URL` (default: the hub), `PAPIERKRAM_INBOX`.

Demo form: `fixtures/2026-12-11_antrag_fristverlaengerung_formular.pdf` (invented data; regenerate with `npm run make-form`).

## Files
- `src/main.js`: window, drag, edge dock, API bridge, events, inbox watcher
- `src/forms.js`: PDF form read / fill / save (pdf-lib)
- `src/fill.js`: frontmost app, paste into other apps, form screenshot (macOS)
- `src/chat.js`: streams `/api/chat`
- `src/mock.js`: demo data for `--mock`
- `src/renderer/`: the bird, the glass and the cards
