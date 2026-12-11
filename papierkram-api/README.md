# papierkram-api

Python backend (uv + FastAPI) on 127.0.0.1:8765. Spec: `../Papierkram/plan/ARCHITECTURE.md`, `VERTICALS.md`, `SEARCH.md`.

## Run
```bash
../scripts/start_models.sh                # chat :8080, extract :8081, embeddings :8090 (if not running)
uv sync                                   # Python 3.12 venv from uv.lock
uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8765
../scripts/seed_demo.sh                   # upload demo-data/ (make it: uv run python ../scripts/make_demo_data.py)
curl -s -G 127.0.0.1:8765/search --data-urlencode 'q=food menu' | python3 -m json.tool
```
Or start API + web together: `../scripts/start_all.sh`. Env overrides: `PAPIERKRAM_BRAIN` (default `../data/brain`),
`PAPIERKRAM_CHAT_URL`, `PAPIERKRAM_EXTRACT_URL`, `PAPIERKRAM_IMAGE_EXTRACT_URL`, `PAPIERKRAM_EMBED_URL`, `PAPIERKRAM_WORKERS` (2).

## Test
```bash
uv run pytest -q          # 8 unit tests (no models) + 5 end-to-end tests on a temp brain (~50 s)
```
The end-to-end tests use `../papierkram-models/test/` (letter_de.png, longdoc.txt, tts_de.wav) and skip when a model
server on 8080/8081/8090 is down.

## Modules
| File | Does |
|---|---|
| `papierkram/api.py` | Routes: `/health /ingest /items/{id}[/file,/thumb,/digest,/reingest] /search /browse /deadlines /recent /stats /events` (SSE) |
| `papierkram/ingest.py` | Upload (sync, <1 s: save, fast text, instant vectors, provisional FTS) and `process()` (background: vision OCR, speech-to-text, 20 verticals, file to `brain/<category>/<YYYY-MM>/<date>_<slug>.<ext>`, digest, INDEX.md row, re-embed) |
| `papierkram/extract.py` | Verticals: two JSON-schema calls (card, details) on one cached prompt prefix, then `normalize()` |
| `papierkram/media.py` | pdftotext/pdftoppm, Pillow, ffmpeg, Moonshine (via `stt_runner.py` in the model venv, for line timestamps) |
| `papierkram/embed.py` | EmbeddingGemma 2 client: text with `title: … | text:` / `task: search result | query:` prefixes, image and audio via `/embeddings` multimodal |
| `papierkram/search.py` | Query parsing, DE↔EN synonyms, BM25 (field weights) + dense (text, chunk, image, audio) + RRF, single/many/none, `why` + `hit` |
| `papierkram/store.py` | SQLite (FTS5, facets, deadlines, chunks, vectors) + in-memory numpy matrices per modality |

## Embeddings: 768-d float32
All 768 dimensions, float32, cosine by one numpy matmul per modality. At hackathon scale (a few thousand vectors)
that is ~3 KB per vector, ~15 MB for 5,000, and a sub-millisecond search; truncating to 256-d (MRL) or float16 would save
memory we do not need and cost recall. Switch only if the brain grows past ~100k vectors.

## Search tuning (measured on the demo brain)
EmbeddingGemma scores unrelated German/English documents at cosine 0.45–0.62, so dense results need floors:
text 0.62, chunk 0.67, image 0.66, audio 0.70, and within 0.08 of the best of that modality. RRF k=60, weights
bm25 1.0, text 1.0, chunk 0.7, image 0.5, audio 0.5, category 0.4; an exact reference id adds +1.0.
`single` = one document carries the exact id, or one result, or rank 1 in BM25 and dense with a clear lead, or a fused
score 1.6× the second. Plural or pure-filter queries ("my menus") always give `many`.
