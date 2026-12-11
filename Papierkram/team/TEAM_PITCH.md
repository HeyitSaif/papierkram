# PAPIERKRAM — wanted: 3 accomplices

*Papierkram* (German, noun): the pile of paperwork everyone dreads. Also: the AI that finally deals with it.

## The scene

It's 23:40. A yellow envelope has been sitting on your kitchen table for nine days. *Finanzamt.* You know there's a deadline in there somewhere. You also know there's a voice memo on your phone where someone at the office told you exactly what to do. Where is it? Somewhere between 400 screenshots, a photo of last week's pizza menu and a PDF called `scan0034_final_FINAL.pdf`.

You could upload it all to a cloud AI.
Your tax number, your rental contract, your health insurance letters, your private meeting notes.
To a server you've never seen. Run by people you've never met.

**No.**

## What we're building

**Papierkram** is a brain for your paperwork that lives **only on your laptop**. It does what a brilliant, discreet assistant would do, with the Wi-Fi switched off.

- **You drop in anything.** A letter photo, a PDF, a menu, a voice memo, meeting notes.
- **Papierkram reads it** and answers 20 questions about it: who sent it, what it wants, how much, by when, what you have to do.
- **It files it** like a perfectionist librarian: by topic, by month, with a one-page summary next to every file.
- **You just ask.**
  - *"Bring me my food menus."* Five menus fan out across the screen.
  - *"What's due this month?"* A timeline of every deadline from every letter.
  - *"Did I talk to anyone about the tax letter?"* The voice memo starts playing **at the exact second** you said it.

Half the screen is a chat. The other half changes shape to fit the answer: a grid, the letter itself, an audio player, or a comparison table the AI puts together on the spot. Every number on screen links back to the file it came from. No made-up answers.

## Why this, why now

The files that matter most are exactly the ones we'd never hand to a cloud AI. Until recently, privacy meant giving up the smart part. Not anymore. Small open models now run on a normal laptop, and fast. That's the whole point of an AMD **local AI** hackathon, and we'll prove it on stage by **turning the Wi-Fi off** before the demo starts.

## Why this team will ship (and not just slide-ware)

We don't start at 12:00 with a blank page. I've spent the night on it:
- **Models are picked, benchmarked and running on my machine:** Qwen3.5 for chat and reading letters, EmbeddingGemma 2 for search across text, images *and* audio, Moonshine for speech. All tested, all offline.
- **The architecture, the UI designs and a minute-by-minute plan are done.** An independent review is already folded in.
- **Five hours of building, not planning.**

## Who I'm looking for

| You are... | You'll build... |
|---|---|
| **The Search Whisperer** (Python) | The engine: FastAPI, SQLite, hybrid search that finds "Speisekarte" when you type "menu" |
| **The Chat Conductor** (TypeScript) | The left half: Next.js, assistant-ui, an AI that picks the right tool and drives the screen |
| **The Canvas Artist** (React + taste) | The right half: viewers that feel like magic, generated layouts, and a 3-minute demo people remember |

No need to be an AI expert. Bring curiosity, a laptop and a high tolerance for German bureaucracy jokes.

**Find Saif.** We're the table with the yellow envelope.

---

## Short versions

**For chat or Luma (3 lines):**
> 📮 **Papierkram**: a private AI brain for your letters, contracts, menus, voice memos and meeting notes. It runs 100% on your laptop, and we'll demo it with the Wi-Fi off. Ask "what's due this month?" and the right file opens; ask about a phone call and the memo plays from the exact second. Models, design and plan are ready. Looking for a Python search person, a Next.js chat person and a UI/demo person. Find Saif.

**Out loud (20 seconds):**
> "Everyone has a drawer of letters they'd never upload to ChatGPT. We're building the AI that reads them anyway, without them ever leaving your laptop. Models are running, design is done, plan is ready. I need three people who want to win this. You in?"

**One-liner:**
> *Papierkram: your paperwork, understood. Never uploaded.*
