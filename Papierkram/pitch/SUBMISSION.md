# Papierkram

**A private, proactive agent for your paperwork. On your own laptop.**

LOCAL HACK, Copernicus Berlin x AMD, 11 Dec 2026. Team: Saif, Lily, Matteo, Gökhan.

## The problem

Meet Tom Mathew (an invented persona). In September he moved from Bengaluru to Berlin for a job. Within weeks he had 16 German letters: Bürgeramt, tax ID, Krankenkasse, broadcasting fee, Blue Card appointment, landlord. All in German, all with a date.

So Tom pastes them into a cloud chatbot. That sends his tax ID, health insurance number, salary and IBAN to a server abroad. For doctors and lawyers it is worse: they may not upload client papers at all. And a chatbot only answers when you ask. It never tells you that something is due.

## What it does

Drop your files into Papierkram and it reads them. Then it acts without being asked. These are cards it prepares by itself:

- **Pay:** "Pay 63,08 €", checked against the bank statement, so you see the invoice and the matching payment side by side.
- **Blue Card appointment:** 4 of 7 required documents are on file, and the card lists the 3 missing ones.
- **Reply letter:** a German reply to the Krankenkasse, with an English summary so Tom knows what he is sending.
- **Due list:** every deadline from every letter in one place.
- **Search:** finds a file in 9 to 115 ms, by words, by photo or by audio.
- **Voice:** click the mic on the desktop bird, ask a question, and it answers out loud. Offline.

## How it works

**Read, Understand, File, Connect, Act.**

1. Read: text, scans, photos and audio come in. Scans are read by a vision model.
2. Understand: about 20 questions per document (sender, date, amount, IBAN, deadline, and so on).
3. File: each document gets a type and a place.
4. Connect: an invoice is linked to its bank line, a letter to its earlier letter.
5. Act: a plain pipeline turns each connection into a card or a draft.

Plain code, not the model, checks every date, amount and IBAN. **0 bytes are uploaded.** Every service listens on 127.0.0.1 only.

## How we built it

- **llama.cpp** runs all models as OpenAI-compatible servers on 127.0.0.1.
- **Qwen3.5-4B**: chat, tools and vision. 74 to 109 tokens/s; reads a letter scan in 3.6 s.
- **Qwen3.5-2B**: extraction. About 20 fields in 3 to 7 s.
- **EmbeddingGemma**: one search space for text, images and audio.
- **Moonshine**: speech to text, German and English.
- Memory: about 4 GB for all four models together.
- **FastAPI** brain with SQLite FTS5 and vectors (search 13 to 125 ms), a **Next.js** dashboard, and an **Electron** desktop bird with push-to-talk.

All numbers were measured on the team's laptop (Apple M4 Pro, 48 GB). The servers speak the standard OpenAI API, so the stack is built to move to AMD's Lemonade server on Ryzen AI. We have not run it on AMD hardware yet.

## Challenges we ran into

1. **Memory.** With everything up, the stack used 13.9 GB, because the chat server's prompt cache grew without limit. We capped it and now run all four models in 3.5 to 4.5 GB.
2. **Models misread photos.** The small model sometimes got numbers in a photographed letter wrong. So the 4B model reads the page into text, the 2B extracts from that text, and code validates every date, amount and IBAN.
3. **Proactive, not free-roaming.** A free agent is slow and unpredictable on a small model. We made it a fixed pipeline that runs after each file lands, so cards appear every time, and the same way.

## What we're proud of

- A full proactive loop (file in, card out) running with no internet.
- It fits in about 4 GB, on a laptop that is also running a browser.
- The checks are code, so a wrong amount does not slip through.

## What's next

- Run on AMD Lemonade server with Ryzen AI.
- More inboxes: e-mail and scanner folders.
- An office brain for GP practices and law firms, where uploading to the cloud is not allowed.

## Try it

```
./scripts/up.sh
```

Then open http://127.0.0.1:3000/dashboard. For the desktop bird:

```
cd papierkram-overlay && npm ci --ignore-scripts && node node_modules/electron/install.js && npm start
```

Demo data is in `demo-data-expat/`. It is all invented.

## Links and files

- GitHub: https://github.com/HeyitSaif/papierkram (branch main)
- Video (2 min): `Papierkram/pitch/video/papierkram_2min.mp4`
- Slides: `Papierkram/pitch/deck/Papierkram_pitch.pdf`
- Screenshots: `Papierkram/pitch/shots/`

## Team

Saif (backend and models), Lily and Matteo (frontend), Gökhan (test data, use cases, pitch deck).
