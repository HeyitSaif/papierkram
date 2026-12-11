# Papierkram: 2-minute demo video story

Script only. Built at LOCAL HACK (Copernicus Berlin x AMD), 11 Dec 2026.

- Runtime: 1:59
- Narrator: 254 words. Tom's live line: 8 words. Total spoken: 262 words at about 140 words per minute.
- Persona and all data are invented test data (Tom Mathew, Krankenkasse Spree, amounts, IBAN).

## The three W's

- **What:** a private, proactive AI agent that manages your paperwork on your own laptop.
- **Why:** people like Tom paste official letters into a cloud chatbot. That sends their tax ID, health insurance number, salary and IBAN to a server abroad.
- **How:** every file is read, understood, filed, connected and turned into a ready draft by small open models on the laptop. 0 bytes uploaded.

## Structure

| Part | Time | Length |
|---|---|---|
| 1. Problem | 0:00-0:19 | 19 s |
| 2. Why we built it | 0:19-0:34 | 15 s |
| 3. How it solves it: Tom's story | 0:34-1:22 | 48 s |
| 4. How it works | 1:22-1:40 | 18 s |
| 5. Technologies | 1:40-1:55 | 15 s |
| Close | 1:55-1:59 | 4 s |

## Scenes

| # | Time | Part | On screen | Voice-over (exact) | Caption (max 8 words) |
|---|---|---|---|---|---|
| 1 | 0:00-0:06 | Problem | Problem text card. Large type: "Tom Mathew, software engineer". Second line types in: "Bengaluru to Berlin". | This is Tom. In September he moved from Bengaluru to Berlin for a job. | Bengaluru to Berlin, 1 September 2026 |
| 2 | 0:06-0:19 | Problem | Problem text cards, one per beat, stacking like envelopes on a doormat. Each shows the German word large with a small English gloss: Bürgeramt (registration), Steuer-ID (tax ID), Krankenkasse (health insurer), Rundfunkbeitrag (broadcasting fee), Ausländerbehörde (Blue Card appointment), Vermieter (landlord). The last two land during "All in German". On "by a date", a red stamp dot lands on every card. | Then the letters came. Registration. Tax ID. Health insurance. The broadcasting fee. All in German, which he can't read well. Each one wants something by a date. | Six senders. All in German. |
| 3 | 0:19-0:29 | Why | Problem text card. A phone photo of a letter drops into a chat box labelled "cloud chatbot". Four labels leave the frame one by one: Tax ID, health insurance number, salary, IBAN. Final text: "Server abroad". | Today, people like Tom paste each letter into a cloud chatbot. That hands his tax ID, salary and IBAN to a server abroad. | Tax ID, salary, IBAN: sent abroad |
| 4 | 0:29-0:34 | Why | Title/logo card. The folded paper bird with the red stamp dot, wordmark "Papierkram". | We built Papierkram so his papers never leave his laptop. | A private, proactive AI agent for paperwork |
| 5 | 0:34-0:43 | Story | App footage. Tom's desktop, the bird floating in the corner. He drags the Rundfunkbeitrag Zahlungserinnerung onto the bird. It reads the letter and files it. | A payment reminder arrives. Tom drops it on the paper bird. Papierkram reads it on the laptop and files it. | Drop a letter on the bird |
| 6 | 0:43-0:51 | Story | App footage. Dashboard with ready cards. Push in on "Pay 63,08 € to Beitragsservice" and the bank statement check. | Before he asks, cards are ready. Pay sixty-three euros and eight cents to Beitragsservice, checked against his bank statement. | Amount and IBAN match his bank statement |
| 7 | 0:51-0:56 | Story | App footage. Card "Appointment 12.01.2027: 4 of 7 documents ready". The Blue Card checklist against the papers he already has. | Blue Card appointment in January: four of seven documents ready. | 12.01.2027: 4 of 7 documents ready |
| 8 | 0:56-1:01 | Story | App footage. Card "Letter to Krankenkasse Spree: send latest payslip and passport photo". The German draft, then the English translation. | A reply to his health insurer, in German, with an English translation. | German draft, English translation |
| 9 | 1:01-1:07 | Story | App footage. Exports from the cards, three quick cuts: calendar file (.ics), bank transfer data (EPC QR), printable letter. | Cards export a calendar file, a transfer QR code or a printable letter. | Export: .ics, EPC QR, printable letter |
| 10 | 1:07-1:09 | Story | App footage. "What's due": overdue, this week, later this month, with amounts. | What's due shows his deadlines. | Overdue, this week, later this month |
| 11 | 1:09-1:12 | Story | App footage. Search: a few letters typed, the right file comes up. | Search finds the right file in milliseconds. | Search: 9 to 115 ms |
| 12 | 1:12-1:22 | Story | App footage with live sound. Tom clicks the mic on the bird and asks out loud. The bird answers in one or two spoken sentences. | NARRATOR: Then he clicks the mic. TOM (live, from the footage): "What do I have to do before Christmas?" NARRATOR, over the bird's spoken answer: It answers out loud, in a sentence or two. Offline. | Asked by voice. Answered offline. |
| 13 | 1:22-1:40 | How it works | How-it-works diagram. Five boxes inside a laptop outline light up in order: Read, Understand, File, Connect, Act (sub-labels below). On the last sentence, a red stamp: "0 bytes uploaded". | Every file takes five steps. Read: text, scans, photos, voice memos. Understand: a small model answers about twenty questions per document. File. Connect: the reminder to the bank statement. Act: drafts to pay, book or reply. Nothing leaves the machine. | Nothing leaves the machine. 0 bytes uploaded. |
| 14 | 1:40-1:55 | Technologies | Technology card (text below). Rows appear as they are named. | It runs on llama.cpp. Four open models share about four gigabytes of memory. Two Qwen models read and answer. EmbeddingGemma searches. Moonshine listens. Around them: FastAPI, SQLite, Next.js and Electron. | Four local models, about 4 GB memory |
| 15 | 1:55-1:59 | Close | Logo card. The paper bird, the red stamp dot lands last. Small line: "Built at LOCAL HACK, Copernicus Berlin x AMD, 11 Dec 2026". | Papierkram. Private. Proactive. Paperwork that stays on your laptop. | Private. Proactive. On your own laptop. |

## Text for the how-it-works diagram (scene 13)

- **Read:** text, scans and photos, voice memos
- **Understand:** about 20 questions per document (who sent it, what it wants, amount, deadline, reference numbers)
- **File:** by category and date
- **Connect:** links between files (the reminder and the bank statement)
- **Act:** prepared drafts (pay, book, reply)
- Under the row: "Then ask in plain language or by voice"
- Footer line: "Same steps for a household's bills, a patient's appointments, a lawyer's court deadline"

## Text for the technology card (scene 14)

- llama.cpp running local open models
- Qwen3.5-4B: chat, tools, reads scans and photos
- Qwen3.5-2B: extraction, about 20 fields in 3 to 7 s
- EmbeddingGemma: search across text, images and audio in one space
- Moonshine: speech to text, German and English
- All four models together: about 4 GB of memory
- Chat: 74 to 109 tokens per second. Letter scan read in 3.6 s
- FastAPI brain, SQLite full-text search plus vectors
- Next.js dashboard, Electron desktop bird for Mac
- Small print: "Measured on the team's laptop"

## Full voice-over

Narrator: 254 words. With Tom's live line (8 words): 262 words.

> This is Tom. In September he moved from Bengaluru to Berlin for a job.
>
> Then the letters came. Registration. Tax ID. Health insurance. The broadcasting fee. All in German, which he can't read well. Each one wants something by a date.
>
> Today, people like Tom paste each letter into a cloud chatbot. That hands his tax ID, salary and IBAN to a server abroad.
>
> We built Papierkram so his papers never leave his laptop.
>
> A payment reminder arrives. Tom drops it on the paper bird. Papierkram reads it on the laptop and files it.
>
> Before he asks, cards are ready. Pay sixty-three euros and eight cents to Beitragsservice, checked against his bank statement.
>
> Blue Card appointment in January: four of seven documents ready.
>
> A reply to his health insurer, in German, with an English translation.
>
> Cards export a calendar file, a transfer QR code or a printable letter.
>
> What's due shows his deadlines. Search finds the right file in milliseconds.
>
> Then he clicks the mic.
>
> *(Tom, live from the footage: "What do I have to do before Christmas?")*
>
> It answers out loud, in a sentence or two. Offline.
>
> Every file takes five steps. Read: text, scans, photos, voice memos. Understand: a small model answers about twenty questions per document. File. Connect: the reminder to the bank statement. Act: drafts to pay, book or reply. Nothing leaves the machine.
>
> It runs on llama.cpp. Four open models share about four gigabytes of memory. Two Qwen models read and answer. EmbeddingGemma searches. Moonshine listens. Around them: FastAPI, SQLite, Next.js and Electron.
>
> Papierkram. Private. Proactive. Paperwork that stays on your laptop.

## Notes for the editor

- **Scene 12 sound:** Tom's question is the real recording from the footage, not the narrator. Let the start of the bird's answer be heard, then lower it under the narrator. Subtitle only what the app really says in the take.
- **Say it like this:** Papierkram = "pah-PEER-krahm". Beitragsservice = "BYE-trahgs-service". Qwen = "kwen". llama.cpp = "llama C P P". Next.js = "next J S".
- **Numbers:** use only the numbers in this script and on the two cards above. They were measured on the team's laptop. Do not say or show that anything was benchmarked on AMD hardware.
- **If the cut runs long:** first drop the sentence "Around them: FastAPI, SQLite, Next.js and Electron." (it stays on the card, saves about 4 s). Next, drop the voice-over of scenes 10 and 11 and keep their captions (saves about 5 s).
