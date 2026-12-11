# Quick script for the presenter (about 3 minutes)

**Files:** the video is `papierkram_demo_40s.mp4` (or the 2-minute story video). The deck is `Papierkram_pitch.pdf`.

## 1. Before the video (15 s, title slide on screen)

> "Hi, we're Papierkram. Quick question: who has had a German letter they couldn't understand? *(pause)* Our user Tom moved from India to Berlin and got sixteen of them in three months. Pasting them into ChatGPT means uploading his tax ID, salary and bank details. Watch what our app does instead."

**Play the video. Say nothing while it plays.**

## 2. After the video: three slides, about 20 s each

**Slide 7, "How it works":**
> "Under the hood, every document goes through five steps: read, understand, file, connect, act. A small model reads the letter and answers about twenty questions: who sent it, what they want, how much, by when. Then it connects it to his other files and prepares the next step."

**Slide 8, "Technologies":**
> "It's four small open models, all running on this laptop through llama.cpp: Qwen 4B for chat and reading scans, Qwen 2B for pulling out the facts, EmbeddingGemma for search, and Moonshine for voice. Together they use about four gigabytes of memory. No cloud, no API keys, and it's built to move to AMD's Lemonade server."

**Slide 9, "Models read. Plain code decides.":**
> "We don't trust a small model with numbers. The model reads; normal code checks every date, amount and IBAN against the letter. That took amounts from one in seven right to seven in seven. And we tuned it to be fast: memory went from fourteen gigabytes to four, and a scanned letter is read in under four seconds."

## 3. Close (15 s, slide 10)

> "Tom is just one example. The same engine works for a family's bills, a doctor's patients or a lawyer's deadlines: anyone whose papers can't leave the room. Papierkram: private, proactive, never uploaded. Thank you, happy to show it live."

## 4. If the judges ask (one sentence, then stop)

| Question | Answer |
|---|---|
| Does anything go to the cloud? | "No. Everything runs on the laptop; nothing is uploaded." |
| What if the AI gets a number wrong? | "Code checks every number against the letter, and each card shows the line it came from." |
| Why small models? | "They fit together on a normal laptop and answer in seconds. Our 4B passed 80 of 80 test checks." |
| Does it run on AMD? | "It's built for AMD's Lemonade server, which uses the same API. We measured on our laptop; we haven't run it on AMD hardware yet." |
| Is Tom real? | "No, Tom and all his letters are made-up test data." |
| What's next? | "E-mail and scanner inboxes, and a version for doctors' practices and law firms." |

**Tips:**
- Speak slowly on the numbers: "sixty-three euros", "four of seven", "zero bytes".
- If you're unsure, say: "It's all on GitHub, with the technical docs."
