# Quick script for the presenter: after the video (about 2 minutes)

**Order:** play the video first and say nothing while it runs. Then open `Papierkram_pitch.pdf` and talk.

## 1. Short intro, right after the video (15 s, slide 1)

> "That was Papierkram. We're a team of four, and we built it today. In one sentence: it's a private agent that reads your paperwork, files it and prepares what to do next, and it runs completely on your own laptop. Nothing is uploaded. Let me show you how it works."

## 2. The slides (jump to slide 7; about 20 s each)

**Slide 7, "How it works":**
> "Every document goes through five steps: read, understand, file, connect, act. A small model reads the letter and answers about twenty questions: who sent it, what they want, how much, by when. Then it links it to the other files, like the bank statement, and prepares the next step: the payment, the appointment, the reply."

**Slide 8, "Technologies":**
> "It's four small open models, all on this laptop through llama.cpp: Qwen 4B for chat and reading scans, Qwen 2B for pulling out the facts, EmbeddingGemma for search across text, photos and audio, and Moonshine for voice. Together about four gigabytes of memory. No cloud, no API keys, and it's built to move to AMD's Lemonade server."

**Slide 9, "Models read. Plain code decides.":**
> "We don't trust a small model with numbers. The model reads; normal code checks every date, amount and IBAN against the letter. That took amounts from one in seven right to seven in seven. And we made it fast: memory went from fourteen gigabytes to four, and a scanned letter is read in under four seconds."

**Slide 10, close:**
> "Tom is just one example. The same engine works for a family's bills, a doctor's patients or a lawyer's deadlines: anyone whose papers can't leave the room. Papierkram: private, proactive, never uploaded. Thank you, happy to show it live."

## 3. If the judges ask (one sentence, then stop)

| Question | Answer |
|---|---|
| Does anything go to the cloud? | "No. Everything runs on the laptop; nothing is uploaded." |
| What if the AI gets a number wrong? | "Code checks every number against the letter, and each card shows the line it came from." |
| Why small models? | "They fit together on a normal laptop and answer in seconds. Our 4B passed 80 of 80 test checks." |
| Does it run on AMD? | "It's built for AMD's Lemonade server, which uses the same API. We measured on our laptop; we haven't run it on AMD hardware yet." |
| Is Tom real? | "No, Tom and all his letters are made-up test data." |
| What's next? | "E-mail and scanner inboxes, and a version for doctors' practices and law firms." |

**Tips:**
- Speak slowly on the numbers.
- If you're unsure, say: "It's all on GitHub, with the technical docs."
