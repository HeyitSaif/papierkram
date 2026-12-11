# The 20 verticals

**Update when:** a vertical is added, renamed or its type changes (then also change `papierkram-api/papierkram/extract.py` and the zod type in `papierkram-web/`).
**Last verified:** 2026-12-11

Every file gets the same 20 questions. The answers drive filing (category + date), search (keywords, questions, entities), filters (people, orgs, money, dates) and the generated views (deadlines → timeline, money → table).

| # | Key | Question asked of the file | Type | Used for |
|---|---|---|---|---|
| 1 | `title` | What is a short human title (≤ 8 words)? | string | Card title, BM25 weight 5 |
| 2 | `summary` | What is it about, in 2 sentences? | string | Card text, BM25 weight 3, digest embedding |
| 3 | `category` | Which brain folder? one of: `letters`, `bills`, `contracts`, `ids`, `health`, `tax`, `work`, `meetings`, `food`, `travel`, `home`, `receipts`, `photos`, `notes`, `other` | enum | Folder `data/brain/<category>/` |
| 4 | `doc_type` | What kind of document is it (letter, invoice, menu, voice memo, meeting notes, screenshot, photo, form…)? | string | Filter, icon |
| 5 | `doc_date` | What date is the document from (ISO)? | date \| null | Folder `<YYYY-MM>/`, sorting, timeline |
| 6 | `sender` | Who sent or made it? | string \| null | Facet, BM25 |
| 7 | `people` | Which people are named? | string[] | Facet "people" |
| 8 | `orgs` | Which companies, offices, restaurants? | string[] | Facet "orgs" |
| 9 | `places` | Which addresses or places? | string[] | Facet, map block (stretch) |
| 10 | `deadlines` | Which dates must something happen by, and what? | `{date, what}[]` | `deadlines` table, timeline |
| 11 | `money` | Which amounts are mentioned, and what for? | `{amount, currency, what}[]` | Table block, totals |
| 12 | `reference_ids` | Which numbers identify it (Aktenzeichen, invoice no., customer no., IBAN last 4 only)? | string[] | Exact-match search (BM25 weight 4) |
| 13 | `actions` | What must the reader do? | string[] | "What do I need to do?" answers |
| 14 | `decisions` | What was decided (meetings)? | string[] | Meeting digest |
| 15 | `items` | Which line items are listed (menu dishes, invoice lines)? | `{name, price?}[]` | Menus, comparison block |
| 16 | `keywords` | 8–15 search words in **German and English**, with synonyms | string[] | BM25 weight 4 (lexical expansion at index time) |
| 17 | `language` | Which languages is it in? | string[] | Answer language |
| 18 | `urgency` | How urgent: `none`, `low`, `high`, `overdue`? | enum | Badge, sort |
| 19 | `sensitivity` | Does it hold personal data: `public`, `personal`, `sensitive`? | enum | Blur thumbnail when `sensitive`; never sent anywhere (nothing is) |
| 20 | `questions` | 5 questions a person would ask that this file answers | string[] | BM25 weight 3 + embedded (doc2query: matches how people ask) |

## How extraction runs

- **Two calls per file** on the same cached prompt (Fable review: one 900-token call is ~17 s at 54 tok/s): first a **card** of 8 fields (1–5, 10, 11, 18) in ~2–3 s so the UI fills fast, then the other 12. Both use `response_format: {type: "json_schema", …}`, temperature 0, thinking off, on the chat server's second slot.
- Images: first read to plain text with the vision model (fallback: macOS on-device OCR), then extract from that text.
- Input = extracted text (first ~6,000 tokens) + for images and scanned PDFs the image itself (vision). Long PDFs and transcripts: the first 4,000 tokens + the last 1,000 (the end of letters holds deadlines and signatures).
- Write the prompt in English; tell the model to keep names, ids and quotes in the original language and give `keywords` in DE + EN.
- Missing facts are `null` or `[]`, never invented. Dates are ISO `YYYY-MM-DD`; "15.01." without a year → the next 15 Jan after `doc_date`.
- **Must (tested):** list the allowed `category`, `urgency` and `sensitivity` values in the system prompt too (the grammar alone filed a tax letter under `food`), and give **every array a `maxItems`** (without it the 2B loops until max_tokens). Working schema: `~/Models/hackathon/akte-models/scripts/test_llm.py`.
- Validate with the schema; on failure retry once, then store what parsed and set `status = needs_review`.

## The digest page (next to every file)

`data/brain/letters/2026-12/2026-12-03_finanzamt-steuerbescheid.digest.md`

```markdown
---
id: f_7k2m
file: 2026-12-03_finanzamt-steuerbescheid.jpg
kind: image
category: letters
doc_date: 2026-12-03
status: ready
ingested: 2026-12-11T13:42:10+01:00
sha256: 9f2c…
---
# Finanzamt: tax assessment 2025

Tax office Berlin-Mitte sends the 2025 assessment; 412.50 € back-payment due by 15.01.2027.

| Vertical | Answer |
|---|---|
| Sender | Finanzamt Berlin-Mitte |
| Deadlines | 2027-01-15: pay 412.50 € |
| Reference ids | St.-Nr. 34/123/45678 |
| Actions | Pay or object (Einspruch) within one month |
| … | … |

## Questions this file answers
- How much tax do I owe for 2025?
- …
```

The digest is a normal markdown file: the kit's `tools/brain_index.py` can index it, and a person can read the brain without the app.
