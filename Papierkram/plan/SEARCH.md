# Search

**Update when:** a weight, a threshold, the fusion method or the expansion rule changes.
**Last verified:** 2026-12-11

Goal: an answer on the right pane in **under 150 ms** after the tool call, without an extra LLM call in the normal case.

## Pipeline for `GET /search?q=…`

| Step | What | Time |
|---|---|---|
| 1 | **Parse** the query cheaply: kind words (`photo, bild, audio, memo, pdf, menu`) → `kind` filter; dates (`december`, `last week`, `2026`) → `from/to`; category words → `category`. The chat model may also pass these as tool arguments. | < 1 ms |
| 2 | **Lexical expansion** from a small static synonym map (DE ↔ EN, ~200 pairs: `menu ↔ speisekarte`, `bill ↔ rechnung`, `tax ↔ steuer`, `letter ↔ brief/schreiben`…). Indexed `keywords` (vertical 16) already carry synonyms, so this is a cheap second net. | < 1 ms |
| 3 | **BM25** over `files_fts` with column weights `title 5, keywords 4, reference ids/entities 4, questions 3, summary 3, full_text 1` → top 50 | 1–5 ms |
| 4 | **Dense**: embed the query with EmbeddingGemma 2 (`task: search result \| query: <q>`), cosine against all vectors (text, image, audio share one space) → top 50, best chunk per item | ~20 ms |
| 5 | **Fuse** with RRF (k = 60, same as the kit's `query.py`), then apply filters from step 1 | < 1 ms |
| 6 | **Decide the mode** (rule below) and return `ItemCard`s with `why[]` and `hit` (audio second, PDF page, snippet) | < 1 ms |

**Static fast path (optional):** model2vec `blink-multilingual-64M` (MMTEB 51.6, better than potion-multilingual's 47.7; 1,000 texts in ~1 ms) vectors for the digest text, < 1 ms per query, used while EmbeddingGemma 2 is busy ingesting or not started. Same RRF, swap only step 4.

**LLM query expansion:** only when steps 3+4 return nothing above the floor. Ask the chat model for 3 rewrites, search again, fuse. Never on the first try (it costs ~1 s).

## When one hit opens directly (`mode: "single"`)

Open the dedicated viewer when **any** is true:
1. An exact match on `reference_ids` or the exact file name.
2. The top item is first in **both** BM25 and dense lists.
3. Its fused score ≥ 1.6 × the second item's and its dense cosine ≥ 0.55.
4. Only one item is left after filters.

Otherwise `mode: "many"` (grid/list, best first). If nothing passes a cosine floor of 0.35 and has no BM25 hit: `mode: "none"`. Check the numbers on the real demo set at 14:00 and adjust; write the final values here.

## Grouping into folders

When ≥ 60% of the hits share one `category/YYYY-MM` folder and there are > 6 hits, return the folder as one card first ("food / 2026-12, 5 files") with the files after it.

## Embedding rules (EmbeddingGemma 2)

- Documents: `title: <title> | text: <summary + keywords + questions + first 1,500 chars>`.
- Queries: `task: search result | query: <q>`.
- Images: embed the image itself through the mmproj (media marker from `GET /props`). Audio: 30 s windows, 5 s overlap, keep `start_s` for seeking.
- Truncate to the first 256 dims (Matryoshka) and re-normalise; store as float16.
- Never run the model in fp16. Use the GGUF Q4 or Q8 weights only.

## Quality check (run at 14:00 and before the demo)

`papierkram-api/tests/test_search.py`: 15 query → expected-file pairs from the demo set (DE + EN, one per kind). Pass = expected file in top 3 for ≥ 13/15, and the 5 "single" queries open the right file directly.
