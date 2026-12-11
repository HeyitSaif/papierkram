# Papierkram: final pitch script

The whole pitch is about 3 minutes, plus questions. All numbers were measured on our laptop and are explained in [`docs/TECHNICAL.md`](../../docs/TECHNICAL.md). Tom and all his letters are invented test data.

**Learn these three lines by heart:**
- **What:** Papierkram is a private, proactive agent that manages your paperwork on your own laptop.
- **Why:** people paste German letters into cloud chatbots, and that sends their tax ID, salary and IBAN to someone else's server.
- **How:** four small open models on the laptop read every letter, file it, link it to the others and prepare the next step before you ask. Nothing is uploaded.

---

## A. Run order with the video (recommended)

| Time | What happens | You |
|---|---|---|
| 0:00–0:20 | Title slide, or nothing on screen | The opener, live |
| 0:20–~1:50 | Play `pitch-video/papierkram_pitch.mp4` (or the 40 s `demo/papierkram_demo.mp4` if time is short) | Stand to the side. Say nothing. Point once at the "Pay 63,08 €" card |
| then 25 s | Slide 9 "Models read. Plain code decides." | Trust and speed, live |
| then 20 s | Slide 10 "Same engine, other lives" | The close, live |
| then | Questions | One sentence per answer, then offer to show it live |

**Opener (20 s):**
> "Who here has got a letter from a German authority and needed help to understand it? *(pause)* Tom moved from Bengaluru to Berlin in September. Since then: sixteen letters, all in German, each with a deadline. And the easy fix, a cloud chatbot, means uploading his tax ID, his salary and his bank details. Watch what happens when the next letter arrives."

**Trust and speed (25 s, on slide 9):**
> "We don't trust a small model with numbers. The model reads; plain code checks every date, amount and IBAN against the letter. That took amounts from one in seven right to seven in seven. Then we tuned every server, flag by flag: the whole stack went from fourteen gigabytes to four, and a scanned letter reads in under four seconds."

**Close (20 s, on slide 10):**
> "Everything you saw runs on this laptop: four open models, about four gigabytes, no cloud, no API keys. Tom is one life. The same engine handles a family's bills, a patient's appointments and a lawyer's court deadline. Papierkram: private, proactive, never uploaded. Happy to show it live."

---

## B. Run order with slides only (no video)

About 15 seconds per slide. File: `deck/Papierkram_pitch.pdf`.

| # | Slide | Say |
|---|---|---|
| 1 | Papierkram | "This is Papierkram: a private, proactive agent for your paperwork, running on your own laptop." |
| 2 | The problem | "German paperwork comes in a language and a bureaucracy many people can't follow. Each letter wants something by a date. Today people paste them into cloud chatbots, which hands their tax ID, salary and IBAN to a server abroad." |
| 3 | Meet Tom | "Tom, an invented persona, moved from Bengaluru to Berlin. Sixteen letters in three months: registration, tax ID, health insurance, the broadcasting fee, his Blue Card appointment, his landlord." |
| 4 | Why we built it | "The files that matter most are the ones you should never upload. And this year, small open models got fast enough to read them on a normal laptop." |
| 5 | How it solves it | "A payment reminder arrives. Before Tom asks, the card is ready: pay sixty-three euros and eight cents, with the IBAN, the late fee added up and checked against his bank statement. His Blue Card appointment: four of seven documents ready. A reply to his health insurer, in German, explained in English." |
| 6 | Ask, or speak | "He clicks the mic on the paper bird and asks what he has to do before Christmas. It answers out loud, from his own files, offline." |
| 7 | How it works | "Read, understand, file, connect, act. A small model answers about twenty questions per document; plain code checks every date and amount; zero bytes leave the laptop." |
| 8 | Technologies | "Four open models on llama.cpp: Qwen 3.5 4B chats and reads scans, Qwen 3.5 2B extracts, EmbeddingGemma searches text, images and audio, Moonshine listens. About four gigabytes in total, all on 127.0.0.1, built to move to AMD's Lemonade server." |
| 9 | Trustworthy and fast | Say the "trust and speed" lines from A. |
| 10 | Other lives + close | Say the close from A. |

---

## C. Questions judges may ask (one sentence each)

| Question | Answer |
|---|---|
| Is anything sent to the cloud? | "No. Every model runs on the laptop on 127.0.0.1; it is built to work with the network off." |
| Why not one big model? | "A big model doesn't fit next to the others on a laptop and answers too slowly; four small ones, one per job, fit in about four gigabytes." |
| Why Qwen3.5-4B? | "Against a 3B rival on the same demo it passed 80 of 80 checks at 6.4 seconds an answer; the rival passed 74 at 22 seconds, and it can't read scans." |
| What if the model gets a number wrong? | "Code checks every date, amount and IBAN against the letter, and every number on a card shows the line it came from." |
| How accurate is it? | "With the rules pass, 7 of 7 amounts and 12 of 12 key dates on our labelled set, and the right file in the top three for 30 of 30 test searches." |
| How did you make it fast? | "One small model per job, loaded once, and server flags tuned one at a time: a capped prompt cache, a compressed KV cache, and speculative draft heads." |
| How much memory? | "About four gigabytes for all four models, down from 13.9 before tuning." |
| Does it run on AMD? | "It's built for AMD's Lemonade server, which serves the same API; we measured on our laptop and haven't run it on AMD hardware yet." |
| How is it proactive? | "Each new file runs skills (pay an invoice, check an appointment, reply to a letter) that build a card only if their checks pass." |
| Why your own search instead of a library? | "On our 30 test searches it beat LanceDB and bm25s, especially on German compound words, with no extra 350 MB of packages." |
| Is Tom real? | "No. Tom and every letter are invented test data." |
| What's next? | "E-mail and scanner inboxes, Lemonade on a Ryzen AI laptop, and an office version for GP practices and law firms." |

---

## D. Delivery notes

- Slow down on the numbers: "sixty-three euros eight", "four of seven", "zero bytes".
- Take a breath before "never uploaded". It's the line people remember.
- If something is slow during a live demo, say "that's the real wait, on this laptop", and don't apologise.
