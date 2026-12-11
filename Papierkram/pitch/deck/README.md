# Papierkram pitch deck (LOCAL HACK, 11 Dec 2026)

`index.html` is the deck: ten 1920x1080 slides, one `<section class="slide">` each. Open it in a browser and use the arrow keys, or open `Papierkram_pitch.pdf`. `slide-01.png` to `slide-10.png` are previews.

Slides 2 to 5 follow the wording of `Papierkram/plan/VIDEO_2MIN_STORY.md`. All people, firms, letters and numbers are invented test data (Tom's brain in `demo-data-expat/`, the household, patient and lawyer test brains). Every screenshot is the real app; nothing is a drawn mock.

## Slides and speaker lines

| # | Slide | Speaker line |
|---|---|---|
| 1 | **Papierkram**: a private, proactive agent for your paperwork. On your own laptop. (bird logo, real dashboard with Tom's cards) | "This is Papierkram: a private, proactive agent for your paperwork, running on your own laptop." |
| 2 | **The problem**: German paperwork in a language and bureaucracy many can't follow; each letter wants something by a date, deadlines get missed, fines follow; people paste each letter into a cloud chatbot (tax ID, health insurance number, salary, IBAN to a server abroad). | "German paperwork comes in a language and a bureaucracy many people can't follow. Each letter wants something by a date; deadlines get missed and fines follow. Today, people paste each letter into a cloud chatbot. That hands their tax ID, salary and IBAN to a server abroad." |
| 3 | **Meet Tom**: 16 German letters in 3 months (thumbnail wall of his real test files, dated; six senders with English glosses). | "This is Tom, an invented persona. In September he moved from Bengaluru to Berlin for a job. Then the letters came. Registration. Tax ID. Health insurance. The broadcasting fee. His Blue Card appointment. His landlord. All in German, which he can't read well." |
| 4 | **Why we built it**: the files that matter most are the ones you should not upload; small open models got fast enough for a normal laptop this year. So we built Papierkram: his papers never leave his laptop. | "The files that matter most are exactly the ones you should never upload. And this year, small open models became fast enough to read them on a normal laptop. We built Papierkram so his papers never leave his laptop." |
| 5 | **How it solves it**: a reminder arrives; before he asks, the cards are ready. Real before → after of the payment card (55,08 €, 57d overdue, no IBAN → 63,08 € with IBAN and 8,00 + 55,08 = 63,08); text lists the three cards; cards export a calendar file or a printable letter, and the transfer details to copy. | "A payment reminder arrives. Tom drops it in, and Papierkram reads it on the laptop and files it. Before, the card said 55 euros, overdue, no IBAN. After: pay sixty-three euros and eight cents to Beitragsservice, with the IBAN, the late fee added up, and his bank statement showing no payment. His Blue Card appointment in January: four of seven documents ready. A reply to his health insurer, in German, with an English translation. Cards export a calendar file or a printable letter, and the transfer details to copy." |
| 6 | **Ask in plain language, or by voice**: "What do I have to do before Christmas?" Real bird screenshots on Tom's brain: listening (mic on), then the answer (six tasks, 63,08 € on 15 Dec, the due rows). | "He clicks the mic on the paper bird and asks: what do I have to do before Christmas? It answers out loud, from his own files, offline: six tasks, and the only payment is the sixty-three euros on the fifteenth. He can also type a question, like did I pay the Rundfunkbeitrag, and it answers with the files it used. Search finds the right file in 9 to 115 milliseconds." |
| 7 | **How it works**: Read → Understand → File → Connect → Act; plain code checks every date and amount; 0 bytes uploaded. | "Under the hood it's a pipeline. Read text, scans, photos and voice memos. A small model answers about twenty questions per document. File it by category and date. Connect it to related files, like the reminder and the bank statement. Then act: prepare the payment, the booking, the reply. Plain code checks every date and amount, and zero bytes leave the laptop." |
| 8 | **Technologies**: four local open models on llama.cpp (Qwen3.5-4B, Qwen3.5-2B, EmbeddingGemma, Moonshine) with measured numbers; FastAPI brain, Next.js dashboard, Electron bird; OpenAI-compatible endpoints on 127.0.0.1; built to move to AMD's Lemonade server. | "Four open models run on llama.cpp behind OpenAI-compatible endpoints on 127.0.0.1: Qwen 3.5 4B chats and reads scans, Qwen 3.5 2B extracts, EmbeddingGemma searches text, images and audio, Moonshine listens. All four take about 4 gigabytes. No cloud, no API keys, and it's built to move to AMD's Lemonade server. These numbers are from our laptop." |
| 9 | **How we made it trustworthy and fast**: models read, plain code decides. Accurate: amounts 1/7 → 7/7 and key dates 10/12 → 12/12 with the rules pass, chat 80/80, search top-3 30/30. Fast: memory 13.9 → 4.1 GB, scan 8.7 → 3.6 s, extraction 8.9 → 4.2 s per file, search 13–125 ms. Why these models. | "We don't trust a small model with numbers. It reads; plain code checks every date, amount and IBAN against the letter. That took amounts from one in seven to seven in seven. Then we tuned every server flag by flag: the whole stack went from fourteen gigabytes to four, and a scan reads in under four seconds." |
| 10 | **Same engine, other lives**: a household's bills, a patient's next appointments, a lawyer's court deadline. Close: "Private. Proactive. Never uploaded." | "The same engine works for a household's bills, a patient's next appointments and a lawyer's court deadline: anyone whose papers must not leave the room. Papierkram. Private. Proactive. Never uploaded." |

## Re-export

```bash
node Papierkram/pitch/deck/export.mjs
```

It opens `index.html` in headless Chrome for Testing (Playwright from `simple-ai/node_modules/playwright-core`, Chrome from `~/Library/Caches/ms-playwright/chromium-1223/`), prints a layout check (elements outside their slide, text under 24 px), writes `slide-01.png` ... `slide-09.png` and `Papierkram_pitch.pdf` (1920x1080 pages, backgrounds on). No server needed.

## Assets (`assets/`)

| File | Source |
|---|---|
| `bird.svg`, `bird-white.svg`, `lockup.svg`, `lockup-white.svg` | `Papierkram/design/brand/logo/` |
| `dashboard-tom.png` | dashboard screenshot with Tom's cards (scratchpad `bird/dash2-top.png`) |
| `pay-before.jpg`, `pay-after.jpg` | crops of `Papierkram/pitch/shots/dash-before.jpg` and `dash-card.jpg` (payment card just before and after the reminder is dropped) |
| `bird-listening.png`, `bird-answer.png` | `Papierkram/pitch/shots/` (the real bird on Tom's brain: listening, then the spoken answer) |
| `life-household.jpg`, `life-patient.jpg`, `life-lawyer.jpg` | crops of `stills/03_o_household.jpg`, `04_o_patient.jpg`, `05_o_lawyer.jpg` |
| `letters/*` | first pages of Tom's files in `demo-data-expat/` (`pdftoppm -r 50`, photos resized) |

## Numbers on the slides and where they come from

74–109 tokens/s, letter scan 3.6 s, 20 fields in 3–7 s, Moonshine 0.6 s for a 6 s clip, search 13–125 ms, ≈ 4 GB for the four models: `Papierkram/plan/INFRA.md` (stack table, 11 Dec). Search 9–115 ms with no model: `Papierkram/plan/USE_CASES.md`. All measured on the team's MacBook (M4 Pro), not on AMD hardware; Lemonade is "built to move to", not tried.
