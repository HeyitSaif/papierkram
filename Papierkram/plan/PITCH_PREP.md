# Pitch prep: what to say, what to show, what they'll ask

**Update when:** the video, the deck or a number changes.
**Last verified:** 2026-12-11 evening. Story: [VIDEO_2MIN_STORY.md](VIDEO_2MIN_STORY.md) (Fable, 1:59). Numbers and claims: [PITCH_V2.md §5](PITCH_V2.md) and [INFRA.md](INFRA.md). Deck: `Papierkram/pitch/deck/` (HTML + PDF).

The rule ([PITCH.md](PITCH.md)): a PDF or video of at most 2:00, plus a short presentation. It must explain the project, the technical side, and how every API runs **locally**.

## 1. The three answers (learn these by heart)

| | One sentence |
|---|---|
| **What** | Papierkram is a private, proactive agent that manages your paperwork on your own laptop. |
| **Why** | People paste German letters into cloud chatbots, and that sends their tax ID, salary, health data and IBAN to a server abroad. |
| **How** | Four small open models on the laptop read every letter, file it, link it to the others and prepare the next step (pay, book, reply), before you ask. Nothing is uploaded. |

Backup slogan if you blank: **"Ready before you ask. Never uploaded."**

## 2. Run order (about 3 minutes in total)

| Time | Who / what | Say or do |
|---|---|---|
| 0:00–0:20 | Saif, live, no slide or the title slide | The opener (§3). Eye contact, no laptop. |
| 0:20–2:20 | Play the 2-minute video (built-in voice) | Stand to the side and say nothing. Point at the screen once, at the "Pay 63,08 €" card. |
| 2:20–2:45 | Saif, live, on the technology or close slide | The close (§3). |
| then | Q&A | §4. One sentence, then stop. Offer to show it live. |

If there is no time for the video, present the PDF instead: one slide every 12 to 15 seconds, saying the speaker line from the deck's README.

## 3. Live lines

**Opener (20 s, about 50 words):**
> "Who here has had a letter from a German authority and needed help to understand it? *(pause, hands go up)* Tom moved from Bengaluru to Berlin in September. Since then: sixteen letters, all in German, each with a deadline. Watch what happens when the next one arrives."

**Close (25 s, about 60 words):**
> "Everything you saw runs on this laptop: four open models, about four gigabytes of memory, no cloud, no API keys. Tom is one life. The same engine handles a family's bills, a patient's appointments and a lawyer's court deadline. Papierkram: ready before you ask, never uploaded. Happy to show it live."

Delivery:
- Slow down on the numbers: "sixty-three euros eight", "four of seven documents", "zero bytes uploaded".
- One breath before "never uploaded". It is the line people will remember.
- Don't apologise for anything on screen. If something is slow, say "that's the real wait, on this laptop".

## 4. Judge questions (answer in one sentence, then stop)

| Question | Answer |
|---|---|
| Does it run on AMD? | Every model sits behind an OpenAI-compatible endpoint, the same API AMD's Lemonade server offers on Ryzen AI, so it moves over by changing one URL. We built and measured it on our own laptop today and haven't run it on Lemonade yet. |
| What if the model gets a number wrong? | The model reads; plain code checks every date, amount and IBAN (checksum). A card with a failed check is blocked and says why. |
| Does it pay or send anything by itself? | No. It prepares the work; you press Copy, Calendar, Print or Mark paid. |
| Why not just use ChatGPT? | Tax ID, salary, health data. Doctors and lawyers often aren't allowed to upload at all (§203 StGB), and private people shouldn't have to. |
| How fast is it? | A letter is read and the card is ready in seconds on this laptop. Search takes 9 to 115 ms. Chat runs at 74 to 109 tokens a second. |
| How much memory? | About 4 GB for all four models together. |
| Which models? | Qwen3.5-4B to chat and read scans, Qwen3.5-2B to extract about 20 fields per letter, EmbeddingGemma to search text, images and audio, Moonshine for speech, all on llama.cpp. |
| What's "proactive" exactly? | When a file arrives, it links it to what you already have (the reminder to the bank statement, the checklist to your papers) and writes the next step as a ready card. You don't ask first. |
| What about scans and photos? | The 4B model reads images directly; a phone photo of a letter is read in about 3.6 s. |
| Voice? | Click the mic on the bird and ask in English or German. Moonshine transcribes locally and the answer is spoken back with the Mac's offline voice. |
| Is the data real? | No. Every letter, IBAN and person is invented test data, made to look real (IBANs pass the checksum). |
| Who pays? | First the professionals who may not upload at all: GP practices and solo lawyers ([POSITIONING.md](POSITIONING.md)). The data stays on their machine. |
| What's next? | Run it on AMD Ryzen AI through Lemonade, add e-mail and scanner inboxes, and a shared office brain. |
| What is yours, what is open source? | The models and llama.cpp are open source. The pipeline, the brain, the cards, the dashboard, the bird and the voice flow are ours. |

If you don't know: "Good question. I don't want to guess. Let me show you what it does." Then open the dashboard.

## 5. Before you walk up (5-minute checklist)

- [ ] Laptop on power, Do Not Disturb on, other apps closed, notifications off.
- [ ] `./scripts/up.sh status`: all ports UP (8080, 8081, 8090, 8091, 8765, 3000).
- [ ] The video file opened in QuickTime and paused on frame 1; volume tested.
- [ ] The PDF deck open as the backup, in full screen.
- [ ] The dashboard open on `127.0.0.1:3000/dashboard` with Tom's brain; the bird running (`cd papierkram-overlay && npm start`).
- [ ] For the live demo, one file ready to drop. Use a file that is NOT already in the brain, or it says "already in your brain".
- [ ] Water. Timer on your phone.

## 6. Rehearsal (3 runs, 10 minutes)

1. **Run 1:** read the opener and close from this page with the video playing. Time it (target: 2:45 or less).
2. **Run 2:** without the page. Note any word you trip on and replace it with a simpler one.
3. **Run 3:** a teammate asks 3 questions from §4 in random order; one sentence each.
