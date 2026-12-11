# Build on open source? Search, embeddings, analysis — bench of 11 Dec 2026

All runs on the live demo brain (11 files: 3 letters, 2 bills, 3 menus, 2 voice memos, 1 meeting note), read-only.
Scripts: `bench.py` (search), `understand.py` (embeddings + analysis), `prompt_fix.py` (re-score + prompt test).
Raw numbers: `results.json`, `understand_results.json`. Candidate libraries were installed in a scratch venv only.

## 1. Search: no library beats ours; one built-in SQLite tokenizer helps

30 hand-labelled queries (4 ids, 6 DE↔EN, 7 German compounds, 5 typos, 8 meaning).

| Setup | right file in top 3 | right file first | MRR |
|---|---|---|---|
| **ours today** (FTS5 + EmbeddingGemma + RRF + synonyms) | **30/30** | 26/30 | 0.928 |
| FTS5 `trigram` + FTS5 `unicode61` + dense (offline copy, no synonyms) | 30/30 | **27/30** | **0.944** |
| FTS5 trigram + dense | 30/30 | 26/30 | 0.933 |
| LanceDB hybrid (tantivy FTS + vectors, RRF) | 29/30 | 25/30 | 0.889 |
| bm25s + German Snowball stemmer + dense | 28/30 | 24/30 | 0.881 |
| dense only | 28/30 | 26/30 | 0.914 |
| BM25 only: FTS5 unicode61 / trigram / bm25s / LanceDB | 25 / 26 / 23 / 24 | | |

Speed on a synthetic 20,000-doc corpus (query median): FTS5 0.18 ms, FTS5 trigram 0.70 ms, bm25s 0.08 ms,
LanceDB FTS 1.3 ms; vectors 768-d flat: **numpy 0.5 ms**, sqlite-vec 11 ms, LanceDB 17 ms.

- Keep SQLite FTS5 + numpy. LanceDB/bm25s are worse on German and add ~350 MB of packages; no vector DB is needed below ~100k files.
- Worth adding: a second FTS5 table with the **built-in `trigram` tokenizer** (substring match: *Zuschlag* finds
  *Verspätungszuschlag*, catches typos), fused as a third RRF list. No new dependency.
- rapidfuzz typo correction added nothing: the dense vectors already absorb typos.
- Our 4 "not first" queries are near-ties between two similar files (the two Finanzamt letters). The tool for that is a
  reranker: llama-server `--rerank` with `ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF` (other GGUF conversions give wrong
  scores, llama.cpp issue #16407). Not tested: needs a model download.

## 2. Embeddings: EmbeddingGemma 2 stays; the 2B digest makes it better

48 queries (the 30 above + 18 fact questions such as "how many kWh did I use in November", "Termin Ausländerbehörde absagen").
Dense only, one vector per view.

| Model | view | first | top 3 | MRR | fact questions first |
|---|---|---|---|---|---|
| EmbeddingGemma 2 UD-Q4_K_XL (live) | raw text | 37/48 | 46/48 | 0.859 | 15/18 |
| | 2B digest | 39/48 | 45/48 | 0.879 | 14/18 |
| | **raw + digest** (what the app stores) | **40/48** | 45/48 | **0.893** | 15/18 |
| EmbeddingGemma 2 Q8_0 (176 → 310 MB) | raw + digest | 41/48 | 46/48 | 0.908 | 15/18 |
| potion-multilingual-128M (model2vec, static) | raw text | 31/48 | 43/48 | 0.763 | 9/18 |
| | raw + digest | 38/48 | 46/48 | 0.871 | 13/18 |

- The analysis feeds understanding: embedding the 2B digest next to the raw text adds 3 first hits on Q4.
- Q8_0 is +1 query out of 48 at the same speed. Not worth re-embedding the brain and restarting :8090 today.
- potion is ~280× faster (0.1 ms/doc) but weak on raw German text: fallback only, as SEARCH.md already says.
- **EmbeddingGemma 2 understands media without the transcript**: the stored image vectors alone put the right photo
  first for 34/38 queries; audio vectors alone 9/10. paperless-ai and Paperless-ngx have nothing like this.

## 3. Analysis: LLM for meaning, rules for facts

Hand-labelled key dates (12), amounts (7) and reference ids (10) across the 11 files.

| System | key dates | amounts | ids (junk) | doc date | s/file |
|---|---|---|---|---|---|
| Qwen3.5-2B, live extractor | 10/12 | **1/7** | 8/10 (3) | 5/6 | 11 |
| Qwen3.5-4B, same prompt | 11/12 | 1/7 | 8/10 (1) | 6/6 | 21 |
| rules: regex + python-stdnum (+ dateparser) | 11/12 | **7/7** | 9/10 (1) | – | **0.01** |
| **2B + rules** | **12/12** | 7/7 with rules' amounts | 9/10 | 5/6 | 11 |
| 2B with a reworded prompt | 11/12 | 1/7 | 8/10 (7) | 6/6 | 19 |

Findings:
- **Regression: the extractor no longer fills `money`.** The brain (ingested 04:22) has 7/7 amounts; today's code returns
  `[]` for the 25 € fee, the 100 € fee and the 186.40 € back payment. Cause: money sits 8th in the 10-field card call and
  the 2B drops it there; asked for `deadlines + money` alone it returns them (3 of 4 files). Rewording the prompt does
  not fix it. A brain rebuilt from scratch would lose the amounts on its cards.
- Both models miss the **Blue Card appointment (8 Jan 2027)**: the schema has deadlines but no appointments. The regex finds it.
- The 2B gave the second Finanzamt letter today's date as doc date; the 4B and the reworded prompt get 6/6.
- Ids: the 2B lists "2025" and "IBAN …3000" as ids; nobody recovers the Steuernummer from the voice memo because the
  speech-to-text splits it across two segments ("27 1235." / "4, 5, 6, 7, 8").
- The 4B is 2× slower for +1 date and +1 doc date. Keep the 2B.
- dateparser added nothing (it could not read "Ende Februar"); plain regex did the dates, python-stdnum validated the IBAN.

Recommendation: a ~60-line rules pass next to the 2B (regex for dates/amounts/labelled ids, python-stdnum for IBAN
checks) that fills empty fields and drops ids that are not in the text; ask money together with deadlines.

Not tested (torch or model downloads): GLiNER (zero-shot names/orgs), Docling (tables and layout in complex PDFs),
LangExtract (ties every value to its span in the text; our "drop ids not in the text" check is the cheap version).

## 4. paperless-ai (github.com/clusterzx/paperless-ai): same idea for paper, different product

6.2k stars, MIT, TypeScript, v4.9.3 on 6 Dec 2026. Paperless-ngx add-on or standalone archive: titles/tags/sender/type/
date, hybrid RAG chat with sources, PaddleOCR, iCal of deadlines, MCP server; any OpenAI-compatible model.
Its README mentions no audio, voice memos or multimodal embeddings, and it is a Docker server app meant to sit behind a VPN.

Verdict: do not rebuild on it today. Papierkram's case is the laptop-only, Wi-Fi-off brain for every kind of file
(voice, photos, scans) with plain folders and a canvas. Borrow ideas (MIT): iCal deadline feed, prompt rules per document kind.
