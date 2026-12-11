# Papierkram: what to say over the demo

Two versions: one to read while the 40-second demo plays, and a 90-second spoken version for the stage or a judge's question.

## 1. Over the 40-second demo (play it, talk lightly)

| Time | On screen | You say |
| --- | --- | --- |
| 0:00 | Bird logo, "Your paperwork, read and handled." | "This is Papierkram. It handles your paperwork, and it runs only on your laptop." |
| 0:05 | 1 · A letter is dragged in | "Tom moved to Berlin and gets German letters every week. He just drops one in." |
| 0:09 | 2 · Read and filed | "It reads the letter right here and files it. Nothing goes to the cloud." |
| 0:13 | 3 · Pay 63,08 € | "It doesn't just file it. It prepares the payment and checks the amount against his bank statement." |
| 0:18 | 4 · Appointment, 4 of 7 | "It knows his Blue Card appointment and which documents are still missing." |
| 0:21 | 5 · German reply | "It writes the German reply to his health insurer and explains it in English." |
| 0:25 | 6 · Summary tiles | "Everything he has, and what's due this week, on one page." |
| 0:29 | 7 · He asks out loud | "And he can just ask. It answers out loud, from his own files, offline." |
| 0:35 | Logo, "Private. Proactive. Never uploaded." | "Private, proactive, never uploaded." |

## 2. The 90-second spoken pitch

**The problem (20 s).**
"Meet Tom. He's a software engineer who moved from Bengaluru to Berlin. In three months he got sixteen German letters: registration, tax ID, health insurance, the broadcasting fee, the immigration office, his landlord. Each one has a deadline, and he can't read most of them. The obvious fix is a chatbot, but that means uploading his tax ID, salary and bank details to someone else's server. And people like doctors and lawyers aren't allowed to do that at all."

**What we built (25 s).**
"Papierkram is a private agent for your paperwork. You drop in a letter, a photo or a voice memo. It reads it, files it, and then does the work before you ask. It prepares the payment and checks it against your bank statement. It tracks the appointment and the documents you still need. It drafts the reply in German and explains it in English. And you can ask it out loud."

**How it works (20 s).**
"Every document goes through five steps: read, understand, file, connect and act. A small model asks about twenty questions of each document: who sent it, what they want, the amount, the deadline. Then plain code checks every date, amount and IBAN, so the model never invents a number. Zero bytes leave the laptop."

**Technology (15 s).**
"There are four open models on llama.cpp:
- Qwen 3.5 4B for chat and reading scans;
- Qwen 3.5 2B for extraction;
- EmbeddingGemma for search;
- Moonshine for speech.

All four together use about four gigabytes of memory. They sit behind a FastAPI brain with SQLite search, a Next.js dashboard and a small desktop bird. Everything runs on 127.0.0.1, and it's built to move to AMD's Lemonade server."

**Close (10 s).**
"The same engine works for anyone whose papers must not leave the room: a household, a GP practice, a law firm. Papierkram: private, proactive, never uploaded."

## 3. Short answers if a judge asks

- **"Is anything sent to the cloud?"** "No. Every model runs on the laptop, on 127.0.0.1. You can pull the network cable and it still works."
- **"What if the model gets a number wrong?"** "Plain code checks every date, amount and IBAN against the source before a card is shown."
- **"Does it run on AMD?"** "It's built for AMD's Lemonade server, which serves the same API. We measured it on our laptop and haven't run it on AMD hardware yet."
- **"Is Tom real?"** "No. Tom and all his letters are invented test data."
