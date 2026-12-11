# Demo

**Update when:** the demo data, the script or the pitch changes.
**Last verified:** 2026-12-11 11:55

## Demo data (`demo-data/`, invented, not in git)

10 files, made by `scripts/make_demo_data.py`. All names, numbers and letters are invented.

| File | Kind | Plays this part |
|---|---|---|
| `2026-11-28_brief_finanzamt_erinnerung.png` | letter photo | **The live drop** (keep it in `demo-data/live/`, see RUNBOOK §3); tax number 27/123/45678, Frau Schneider |
| `2026-12-01_rechnung_stromwerk.pdf` | PDF bill | Deadline on 20 Dec |
| `2026-12-02_brief_hausverwaltung_nebenkosten.png` | letter photo | Nebenkosten, landlord |
| `2026-12-04_meeting_hausverwaltung.md` | meeting note | Decisions with the landlord |
| `2026-12-05_brief_auslaenderbehoerde_termin.png` | letter photo | Appointment |
| `2026-12-08_sprachnotiz_finanzamt.m4a` | voice memo (DE) | "Frau Schneider hat gesagt…" at 0:19 |
| `2026-12-09_voice_memo_weekend_ideas.m4a` | voice memo (EN) | Thai place, heating |
| `menu_baan_siam_thai.jpg`, `menu_pho_saigon_vietnam.jpg`, `menu_trattoria_luna.pdf` | menus | Grid of 3; compare "vegan under 12 €" |

## 3-minute script

The tested script, with timings, is in **[FULL_PLAN.md §7](FULL_PLAN.md#7-the-show-3-minute-demo-detail-and-judging-angles-demomd)**. Every step there passed on 11 Dec.

Rehearse with: `./scripts/ask.sh "<line>"` for each question, then the full run in the browser with the Wi-Fi off.

## Judging angles to say out loud
- **Local & private**: Wi-Fi off on stage; sensitive files blurred; nothing to upload.
- **AMD fit**: OpenAI-compatible endpoints → runs on Lemonade (NPU/GPU) unchanged; small quantised models chosen for laptops.
- **Technical depth**: one embedding space for text, image and audio; hybrid BM25 + vectors; 20-question extraction; generative UI with a validated block catalogue.
- **Usefulness**: everyone in Germany has the Finanzamt drawer.

## Backup plan
- Backup video (16:30) on two laptops.
- If the LLM stalls on stage: pre-ingested brain (all 9 files done before the demo), so search and viewers still work without new extraction.
