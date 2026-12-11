# The 15-second opening: all four stories in one cut

**What it is:** the first 15 s of the video, or a stand-alone teaser. One line per life, one real screen per line, then the promise.
**Rules:**
- Every screen is the real app on the story's own brain (`scripts/demo_brain.sh use <story>`); no mock-ups.
- Every fact on screen was tested in [USE_CASES.md](USE_CASES.md).
- Captions on every line.
- Invented test data only.

## Script (32 words, ≈ 14 s at a calm 135 words a minute)

| Time | Brain | Screen (spotlight the named thing) | Voice-over / caption |
|---|---|---|---|
| 0:00–0:02 | expat | Dashboard top: the pill **"On this Mac. Nothing leaves it."** | "Papierkram reads your paperwork on your own laptop." |
| 0:02–0:05 | expat | "Prepared for you": **Appointment 12.01.2027: 4 of 7 documents ready** (photo missing) | "A newcomer's Blue Card checklist." |
| 0:05–0:08 | household | Cards: **Pay 133,40 € to Stadtwerke Musterstadt** ready, next to **NetzPlus** blocked (IBAN fails its checksum) | "A household's bills, checked." |
| 0:08–0:11 | patient | Due soon: **02.01.2027 long-term ECG and echo** (referral + 4 weeks) and the card **Letter to Muster BKK** | "A patient's next appointments." |
| 0:11–0:13 | lawyer | Due soon: **23.12 written reply to the court**, 12 O 345/26 (served 09.12 + 2 weeks) | "A court deadline, worked out." |
| 0:13–0:15 | — | Paper-white card, red stamp mark, slogan | "Ready before you ask. Never uploaded." |

**Editing:**
- Hard cuts on the beat.
- Each shot is the screen already settled, so there is no wait to cut.
- A short zoom (1.0 → 1.08) on the spotlit card.
- The brain's story name sits small in the corner ("Priya · newcomer", "Erika · household", "Dr. Krüger's practice", "Kanzlei Hartmann") so the four lives read at a glance.

**For the 2-minute master:**
- This cut replaces the 0:00–0:15 hook in [PITCH_V2.md](PITCH_V2.md).
- Then the long Priya story follows.
- The "same engine, other lives" beat later can shrink to 5 s, because the opening already showed the other three.

## Check before recording

| Shot | Must be true on that brain | How to check |
|---|---|---|
| expat card | "4 of 7 documents ready" | `GET /drafts` after `demo_brain.sh today 2026-12-11` |
| household cards | Stadtwerke card ready, NetzPlus blocked with the checksum reason | `GET /drafts` |
| patient due list | 02.01.2027 entry (`data/brains/patient` already has the fixed dictation, no rebuild needed) | `GET /due-soon?today=2026-12-11&days=31` |
| lawyer due list | 23.12 entry; label in English (watch for "Mental hearing" on the 03.02 line, keep it out of frame) | same |

Stills for a slide version: the six shots exported as PNG, 16:9, same order.
