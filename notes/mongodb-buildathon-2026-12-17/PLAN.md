# Buildathon plan: Papierkram becomes a firm knowledge hub on MongoDB

Event: Buildathon Berlin by MongoDB & HYPE, Thu 17 Dec 2026, 10:00 to 15:00 CET. Written 07:20 to 07:40. Nothing in the code was changed to write this plan.

Sections 1 to 6 are the six parts of the brief. Sections 7 to 9 are the owner's three additions (test data, Docker Compose bundle, Atlas Free cluster for development). Section 10 is marketing and the video. Appendix A lists the sources checked today. Appendix B is a mongosh smoke script for the first minutes after Docker is up.

Labels used below: **[verified]** = read in MongoDB's own docs or measured on this Mac today; **[main session]** = reported by the main session's test at about 07:05; **[untested]** = written from the documented syntax, not run, because Docker was off while this plan was written.

---

## 0. Read this first

### State of the Mac, checked 06:56 to 07:31

| Item | Finding | What to do |
|---|---|---|
| Docker Desktop | **Not running** since about 07:04 (socket missing), still off at 07:15 and 07:31. At 07:02 the container `kanzlei-mongo` (`mongodb/mongodb-atlas-local:latest`, MongoDB 9.0.9, `127.0.0.1:27018`) was healthy. The session notes say Docker was also off at 06:55, before the main session started it. | Find out whether it was quit on purpose or crashed, then start it before the build. Check `docker inspect kanzlei-mongo` for `DO_NOT_TRACK=1` and named volumes; if either is missing, replace it with the compose service in section 8. |
| Host MongoDB on 27017 | Community 8.0.1, **standalone**, x86_64 under Rosetta, FCV 7.0, runs as root, holds other projects' databases (`resumeapp*`, `cv_builder`, `arcnet2`, ...). | Never use, reconfigure or restart it. It cannot run Search anyway: `mongot` does not support Server 8.0 [verified]. |
| Ports | 3000 (another project's Next server) and 8765 (a `python -m http.server`) are taken. 8080, 8081, 8090, 8091, 3100, 8787 are free. | Web on **3100**, API on **8787**, MongoDB on **27018**, models on 8080/8081/8090 as before. |
| Models | `~/Models/hackathon` **does not exist**; no model server runs; Moonshine (speech) is gone. On disk: Qwen4-35B-A3B Ora with vision projector (`~/Models/qwen4-35b-a3b-ora/`, 22 GB, has `start.sh`), `Qwen3.5-2B-Q8_0.gguf` (Parrot's folder), EmbeddingGemma 2 Q8_0 plus projector (DigUp's folder: text, image, audio), EmbeddingGemma 2 UD-Q4_K_XL text only (`~/Documents/solutionPlus/.index/models/`). `/Volumes/Intenso` is mounted but not readable by the agent. | Decision D3 below. |
| Memory | 48 GB RAM, 50 % free at 07:09, swap 9.6 of 10.2 GB used. | With the owner's go-ahead, stop the other project's Next server and close unused apps and sessions before starting models. |
| Tools | `uv`, `node 22`, `llama-server`, `tesseract`, `pdftotext`, `ffmpeg`, `mongosh 2.14`, MongoDB Compass are installed. Atlas CLI login has expired. | `atlas deployments list` calls cloud.mongodb.com; I ran it once, the request carried only the CLI's stored project id and the expired login was refused. Use `docker` or `atlas local list` only. |
| Atlas Free cluster | Not checked by me. The session notes say the main session created the project "Buildathon Berlin 2026" with a free cluster "buildathon" (Frankfurt) in the browser at about 07:05 and left the database user to the owner. | Section 9. It changes nothing in the code: one `MONGODB_URI`. |

### Decisions the owner must give before the build (5 minutes)

| # | Decision | Default if no answer |
|---|---|---|
| D1 | Product name (section 1.2) | **Aktenlage** |
| D2 | Development database: local container or the Atlas Free cluster (section 9). The brief's rule was "nothing goes to MongoDB Atlas cloud"; the session notes say the owner has since asked for the cluster himself. The main session should go by the owner's own words, keep to test data, and leave the database user, password and IP entry to him. | Local container for build and demo; Free cluster as standby |
| D3 | Models: (a) owner looks on `/Volumes/Intenso` for `Models/hackathon`; (b) download Qwen3.5-4B Q4_K_M plus projector (about 3.5 GB, Hugging Face `unsloth/Qwen3.5-4B-MTP-GGUF` and the projector named in `papierkram-models/scripts/get_akte.sh`) on home Wi-Fi; (c) run with what is on disk: 2B for extraction, EmbeddingGemma for vectors, Qwen4-35B for chat and vision | (c), and (b) in the background if the owner says yes |
| D4 | Public sample X-ray/MRI images (section 7.4): real, anonymised people from open datasets, or only a synthetic phantom drawn by script | Phantom only until the owner says yes to the downloads |
| D5 | Parallel lanes: the standing rule is no subagents. Two extra lanes (frontend, corpus generator) would save about 90 minutes (section 5.3). | Sequential |
| D6 | Ask the organisers at 10:00: judging criteria, when and how to apply for a demo slot, whether a project started before today is allowed, whether Atlas use is expected | Say openly in the pitch what was built today |

---

### Owner rules added 07:45 (binding)
- Every invented person, firm, patient and street is German or otherwise European. No Indian, Asian or migrant-background examples anywhere: corpus, screens, script, video. The old `demo-data-expat/` set and the "T. Yilmaz" line in `demo-data-plus` are not carried over.
- Privacy and security are the moat and lead the pitch: data never leaves the firm's server, EU and GDPR, Berufsgeheimnis (§ 203 StGB), per-matter keys, audit of every read.
- The video follows the old one's style but covers more use cases (law firm and practice), recorded from the real screens.

## 1. Positioning

### 1.1 One-line pitch

**Aktenlage is the AI clerk for law firms and medical practices: it reads every document that comes in, files it to the right matter or patient, links it to everything related, and tells you what is due, all on the firm's own server with one MongoDB and local models.**

Version for MongoDB judges (say this one): "One self-hosted MongoDB holds the files, the text, the vectors, the knowledge graph, the agent's work queue and the audit trail. Local models do the reading. Nothing leaves the building."

Tagline: **Know what the files say.** (German: "Was die Akten sagen.")

### 1.2 Name: three options

| Name | Why | Against |
|---|---|---|
| **Aktenlage** (recommended) | German legal and medical idiom: a decision "nach Aktenlage" is one based on what the files say. Fits both customers (Handakte, Patientenakte). States the benefit: you always know the state of the file. Works as a wordmark in IBM Plex Serif next to the bird, and the EINGEGANGEN stamp belongs to it. | Not self-explanatory in English; needs the six-word gloss "German for what the files say". |
| **Handakte** | The lawyer's own word for the case file (§50 BRAO). Strongest for the first customer. | Excludes clinics; sounds like a file format, not a product. |
| **Papierkram Kanzlei / Papierkram Praxis** | No rebrand work today; lockup and bird stay as they are. | "Papierkram" means tedious paperwork, wrong tone for a firm's system of record; and to my knowledge papierkram.de is an established German accounting product for freelancers, which is too close for a B2B offer. Check before deciding. |

Why Aktenlage: it is the only one that names the outcome rather than the paper, covers both verticals, and avoids the clash. Trademark and domain were **not** checked; today it is a working title.

Brand stays: bird (`Papierkram/design/brand/logo/bird.svg`), "a desk of paper with one red stamp", tokens in `papierkram-web/styles/tokens.css`, IBM Plex Serif/Sans/Mono, red only for "needs you". Render the wordmark as live text beside `bird.svg`; no new SVG lockup is needed today.

Today, rename only what a judge sees (UI copy, page title, README, compose project). Keep the Python package name `papierkram` and the `PAPIERKRAM_*` environment variables; renaming them costs time and adds risk.

### 1.3 Who it is for

- **First customer:** German law firms with 1 to 50 lawyers. Many case files, every one a project of its own; deadlines that cost money when missed; professional secrecy (§203 StGB, §43a and §43e BRAO) that keeps client files out of cloud AI.
- **Second customer:** medical practices and small clinics. Patient files made of letters, lab results, referrals and images; GDPR Art. 9, §203 StGB.
- **Buyer:** the partner or practice owner. **User:** lawyer, paralegal (ReFa), doctor, practice staff.
- **Why now:** MongoDB Search and Vector Search became generally available for self-managed Community Edition on 30 June 2026 [verified]; small local models now read German letters and scans well enough (measured in `docs/TECHNICAL.md`).

Positioning statement: for small law firms and practices bound by professional secrecy, who drown in incoming documents and may not use cloud AI, Aktenlage is a self-hosted AI clerk that files, links and searches every document and flags what is due, with the source line as proof. Unlike cloud legal AI or do-it-yourself RAG kits, it runs entirely on the firm's server and acts on new mail without being asked.

Four messages, in this order: (1) stays in the building; (2) knows the whole file: hybrid search plus a graph across matters; (3) acts before you ask, and shows its proof; (4) one database instead of five systems.

What we do not claim: no legal advice and no diagnosis (the practice version organises and retrieves; MDR Rule 11 and the EU AI Act are the reason), no certification, and user accounts and permissions are demo-level today. Figures quoted from `Papierkram/plan/POSITIONING.md` (166,504 lawyers, 88 % of firms with 1 to 10 staff, the roughly €70,000 missed-deadline case OLG 3 U 25/24) need a source re-check before the public video.

For MongoDB judges, do not pitch against Atlas. Pitch "MongoDB wherever the customer is allowed to be": self-hosted for firms that must, Atlas for everyone who may, same code, one connection string.

### 1.4 The 2-minute demo story

Wi-Fi is switched off and visible. English UI, German documents. Law firm first; the practice is one sentence at the end and a second screen for questions.

| Time | On screen | Say | MongoDB feature in view |
|---|---|---|---|
| 0:00 | Hub of "Kanzlei Hartmann": two matters loaded, Wi-Fi off | "A missed court deadline cost one German firm about seventy thousand euros. Lawyers and doctors are not allowed to send these files to a cloud AI. So we brought the AI and the database to the files." | System badge: `127.0.0.1:27018 · MongoDB 9.0 · self-hosted` |
| 0:15 | Click "Read archive": six more matters, 300 files. Counters race, the throughput line climbs, matters appear in the hub | "The firm's archive arrives: three hundred files. Each original goes into GridFS; text and vectors go into one collection. The screen is not polling: it listens to a change stream." | GridFS, change streams, time series chart |
| 0:35 | Drop the photographed court order into the firm inbox. Stamp EINGEGANGEN, then it files itself under 12 O 345/26, then a red card: "Reply due 23 Dec" with the quoted line | "Nobody asked for that. The agent is a change-stream consumer. It matched the case number, filed the order and computed the deadline in code, with the sentence it relied on." | Change stream with resume token, schema-validated `tasks` |
| 1:00 | Search "Welche Zeugin hat den Wasserschaden gesehen?" The hit is one page of a scanned, image-only expert report. Open "Under the hood" | "One aggregation: `$rankFusion` over MongoDB Search with the German analyzer, Vector Search on embeddings made on this laptop, and an exact case-number match, filtered to the matters this user may see." | `$rankFusion`, `$search`, `$vectorSearch`, filter as ethical wall, `scoreDetails` as the why-chips |
| 1:25 | Conflict check: type "Jens Kramer" | "A new client calls. One `$graphLookup` across every matter: Kramer is managing director of Baufix, our opponent in 12 O 345/26. Found without opening a file." | `$graphLookup` on `edges` |
| 1:45 | Document facts panel: IBAN shown, raw document shows `Binary(6)`; audit tab | "Identifiers are encrypted in the client with one key per matter; the server rejects plaintext. Every access lands in a time series collection." | Client-side field level encryption, `$jsonSchema`, time series |
| 1:53 | System screen | "MongoDB Community 9 with Search and Vector Search, self-hostable since June. One docker compose on the firm's own server. Same code on Atlas for everyone who may use the cloud. Aktenlage: know what the files say." | Deployment |

Prepared answers:
- *Is Atlas Local production?* No, MongoDB calls it a development image. Production is Community Server 9.0 plus the Community Search container; the compose file has both (section 8).
- *Why not Postgres with pgvector, or Elastic?* One engine holds documents, vectors, text index, graph traversal, change events and the files, so one backup and one access model.
- *Embeddings offline?* EmbeddingGemma 2, 768 dimensions, on the laptop. Voyage automated embedding is a switch for customers who may use it; not used today.
- *What was built today?* The whole data layer on MongoDB, the agent on change streams, the graph, the firm UI. The reading pipeline comes from our Papierkram project of 11 December. The git tag `papierkram-base` marks the line.

---

## 2. MongoDB architecture

### 2.1 Which MongoDB

| Option | Facts | Verdict |
|---|---|---|
| Host Community 8.0.1 on 27017 | Standalone, so no change streams or transactions. `mongot` pairs with Server 9.0, or 8.3 from `mongot` 1.80; 8.0 is not supported and 8.2 is end of life [verified]. Native `mongot` for macOS does not exist [verified]. Other projects' data lives there. | Do not use. |
| **Atlas Local container** (`mongodb/mongodb-atlas-local`) | `latest` is MongoDB 9.0.x Community plus MongoDB Search Community (`mongot` 1.78), one single-node replica set [verified]; 9.0.9 runs here [main session]. `$vectorSearch`, `$search`, `$rankFusion` work here [main session]. `$rankFusion` needs 8.0+, `$scoreFusion` needs 8.3+ [verified], so by version both are available; `$scoreFusion` has not been run here. Needs 2 GB free RAM and 2 cores [verified]. Sends anonymous telemetry unless `DO_NOT_TRACK=1` [verified]. Automated embedding only with a `VOYAGE_API_KEY` [verified]; we set none. MongoDB documents it as a development image, not a production target [verified]. | **Use for build and demo.** |
| Community Server 9.0 + Community Search containers | The pairing MongoDB documents for self-hosting: `mongodb/mongodb-community-server` and `mongodb/mongodb-community-search`, replica set, a `searchCoordinator` user, Linux x86_64 or aarch64 [verified]. | What the customer runs. In the compose file as profile `prod`; described in the demo, not started. |
| Atlas Free cluster | MongoDB 8.0, 0.5 GB, 100 operations per second, at most 3 search or vector indexes in total [verified]. No `$scoreFusion`. | Standby only; section 9. |

The pitch line "Search and Vector Search on your own server" rests on the GA of 30 June 2026 [verified]. Say "MongoDB Search" and "MongoDB Vector Search"; MongoDB dropped "Atlas" from both names.

### 2.2 Topology

```
browser (127.0.0.1:3100)
   |  same-origin proxy /api/brain/*           papierkram-web (Next.js)   BRAIN_URL=http://127.0.0.1:8787
   v
API (FastAPI, 127.0.0.1:8787) ----------------------------+
   |  the only database client                             |  SSE /events is fed by a change stream
   v                                                       |
MongoDB 9.0 replica set (container, 127.0.0.1:27018) <-----+---- agent (change-stream consumer; thread today, own process later)
   mongod: documents, chunks, entities, edges, tasks, batches, audit (time series), GridFS, key vault
   mongot: search index "text" and vector index "vec" on chunks, search index "names" on entities
local models on the host: chat+vision :8080, extraction :8081, embeddings :8090 (768-d)
```

The web app never talks to MongoDB. One variable, `MONGODB_URI`, decides where the data lives.

### 2.3 Collections

Database `aktenlage`. Field names stay **snake_case as in today's SQLite columns** (`doc_date`, `full_text`, `item_id`, `draft_id`), so `search.card()`, `proactive`, `drafts` and the web types keep working. `_id` is today's string id (`f_xxxxx`, `draft_id`). Date strings stay ISO strings; pipelines use `$toDate` where they need date arithmetic.

| Collection | Replaces | One document is |
|---|---|---|
| `workspaces` | new | one matter or one patient |
| `documents` | `files`, `facets`, `deadlines` | one file with its extracted facts |
| `chunks` | `files_fts`, `chunks`, `vectors`, numpy matrix | one searchable unit with text and vector |
| `entities` | new | one graph node: person, organisation, court, reference |
| `edges` | `links` | one graph edge with its proof line |
| `tasks` | `drafts` | one agent card |
| `batches` | new | one batch ingest with live counters |
| `audit` (time series) | new | one event: access, search, ingest stage, agent action |
| `agent_state` | `meta` | resume tokens, embedding model and dimension, watched folders |
| `synonyms` | `SYN` list in `search.py` | one synonym group |
| GridFS `originals.*`, `derived.*` | folders under `data/brain` | original files; thumbnails and page images |
| `encryption.__keyVault` | new | one data key per workspace |

Shapes (shortened):

```js
// workspaces
{ _id: "m_2026-0417", org: "kanzlei-hartmann", type: "matter",            // or "patient"
  title: "Schneider ./. Baufix GmbH", ref: "12 O 345/26", status: "open",
  parties: [ { role: "client", name: "Anna Schneider", entity: "e_person_anna-schneider" },
             { role: "opponent", name: "Baufix GmbH", entity: "e_org_baufix-gmbh" },
             { role: "court", name: "Landgericht Berlin", entity: "e_org_landgericht-berlin" } ],
  team: ["ra.hartmann", "refa.lang"],                                     // who may see it
  stats: { docs: 44, pages: 131, open_deadlines: 2, next_due: "2026-12-23", at: ISODate() } }   // written by $merge

// documents
{ _id: "f_ab12cd", org: "kanzlei-hartmann", workspace_id: "m_2026-0417", batch_id: null,
  name: "2026-12-09_landgericht_verfuegung.png", ext: ".png", mime: "image/png", kind: "image",
  size: 412233, sha256: "…", file_id: ObjectId(), thumb_id: ObjectId(),
  status: "ready",                                // today's values: processing | reading | ready | needs_review | fenced; new: trashed
  indexed_at: "…",                                // set when the chunks are embedded: searchable before understood
  category: "letters", doc_type: "court_order", doc_date: "2026-12-09", year_month: "2026-12",
  title: "…", summary: "…", purpose: "…", full_text: "…", pages: 1, digest_md: "…",
  sender: "Landgericht Berlin", people: [...], orgs: [...], places: [...],
  refs: ["12 O 345/26"], refs_norm: ["12o34526"],      // norm_id() as today: lower case, letters and digits only
  money: [{ amount: 8400, currency: "EUR" }],
  deadlines: [ { due: "2026-12-23", what: "Stellungnahme", who: "Beklagte", done: false, basis: "Zustellung 09.12. + 2 Wochen" } ],
  sensitive: { iban: Binary(6), insurance_no: Binary(6), dob: Binary(6) },   // encrypted in the client
  masked: { iban: "DE** … 4321" },
  verticals: {...}, timings: {...}, error: null, created_at: "…", updated_at: "…", agent_seen_at: null }

// chunks: _id "<doc_id>:<modality initial>:<n>"
{ _id: "f_ab12cd:p:3", doc_id: "f_ab12cd", workspace_id: "m_2026-0417", org: "kanzlei-hartmann",
  modality: "passage",                            // digest | passage | image | audio
  n: 3, page: 3, start_s: null, end_s: null,
  title: "…", text: "… Zeugin Petra Albers …",
  summary: "…", keywords: [...], questions: [...], entities: [...], refs: [...], refs_norm: [...],   // on the digest chunk
  doc_type: "expert_report", sender: "…", doc_date: "2026-12-04",
  embedding: [ /* 768 floats, L2-normalised */ ], embed_model: "embeddinggemma-2@768" }

// entities
{ _id: "e_org_baufix-gmbh", org: "kanzlei-hartmann", type: "org", name: "Baufix GmbH", norm: "baufix gmbh",
  aliases: ["Baufix"], doc_count: 9, hub: false }

// edges: one document per edge; `nodes` makes the traversal undirected. _id "<a>|<b>|<kind>" keeps upserts idempotent
{ _id: "e_org_baufix-gmbh|f_ab12cd|mentions", org: "kanzlei-hartmann", workspace_id: "m_2026-0417",
  nodes: ["f_ab12cd", "e_org_baufix-gmbh"], doc: "f_ab12cd", entity: "e_org_baufix-gmbh",
  kind: "mentions",      // mentions | sender | ref | fact | party | officer_of | represents | reply_to | same_iban
  role: null,            // on party edges: client | opponent | counsel | court
  weight: 1.5, hub: false, label: "Baufix GmbH", why: "Named as defendant", passage: "… gegen die Baufix GmbH …" }

// tasks: today's DraftCard as a real document
{ _id: "d_…", draft_id: "d_…", item_id: "f_ab12cd", workspace_id: "m_2026-0417", case_id: "…", skill: "court-deadline",
  status: "ready", title: "Reply due 23.12.2026", due: "2026-12-23", urgency: "high",
  checks: [ { name: "served_date_found", ok: true, note: "09.12.2026" }, … ],
  sources: [ { item_id: "f_ab12cd", title: "…", quote: "… binnen zwei Wochen …" } ],
  inputs_hash: "…", user_edited: false, updated_at: "…" }

// batches
{ _id: "b_20261217_1", org: "…", label: "Posteingang 17.12.", total: 300,
  counts: { received: 300, indexed: 212, ready: 37, review: 1 }, bytes: 61234567, started_at: ISODate(), finished_at: null }

// audit (time series): timeField ts, metaField meta
{ ts: ISODate(), meta: { org: "…", workspace_id: "m_2026-0417", actor: "ra.hartmann", kind: "search" },
  action: "search", q_sha256: "…", n: 6, ms: 41, doc_id: null, batch_id: null, stage: null, ok: true }   // no query text, no names
```

### 2.4 Indexes

Ordinary indexes (`store.ensure_schema()` creates them; all idempotent):

```js
db.documents.createIndex({ org: 1, sha256: 1 }, { unique: true })                   // dedupe, as today
db.documents.createIndex({ workspace_id: 1, doc_date: -1 })
db.documents.createIndex({ status: 1, updated_at: 1 })
db.documents.createIndex({ refs_norm: 1 })
db.documents.createIndex({ "deadlines.due": 1 })
db.documents.createIndex({ workspace_id: 1, title: 1 }, { collation: { locale: "de", strength: 1 } })   // German A to Z
db.chunks.createIndex({ doc_id: 1, modality: 1, n: 1 })
db.chunks.createIndex({ refs_norm: 1 })
db.edges.createIndex({ nodes: 1, weight: -1 })                                      // multikey; drives $graphLookup
db.edges.createIndex({ entity: 1, doc: 1 })
db.entities.createIndex({ org: 1, type: 1, norm: 1 }, { unique: true })
db.tasks.createIndex({ item_id: 1, skill: 1, inputs_hash: 1 }, { unique: true })     // a stale card and its successor coexist
db.tasks.createIndex({ workspace_id: 1, status: 1, due: 1 })
db.workspaces.createIndex({ org: 1, ref: 1 })
db.batches.createIndex({ finished_at: 1 }, { expireAfterSeconds: 604800 })          // TTL: finished batches go after 7 days
db.createCollection("audit", { timeseries: { timeField: "ts", metaField: "meta", granularity: "seconds" },
                               expireAfterSeconds: 189216000 })      // before the first write to audit; 6 years, a setting
db.audit.createIndex({ "meta.workspace_id": 1, ts: -1 })
db.getSiblingDB("encryption").__keyVault.createIndex({ keyAltNames: 1 },
  { unique: true, partialFilterExpression: { keyAltNames: { $exists: true } } })
```

Three search-type indexes. Three is also the limit of an Atlas Free cluster [verified], so the same definitions fit both targets.

```js
// 1. vector index on chunks [form verified in docs; filter types string/date/number/bool/objectId/UUID verified]
db.chunks.createSearchIndex("vec", "vectorSearch", { fields: [
  { type: "vector", path: "embedding", numDimensions: 768, similarity: "cosine" },
  { type: "filter", path: "workspace_id" },
  { type: "filter", path: "modality" },
  { type: "filter", path: "doc_id" },
  { type: "filter", path: "doc_type" }
] })

// 2. text index on chunks [untested as a whole]
db.chunks.createSearchIndex("text", { mappings: { dynamic: false, fields: {
  title:     [ { type: "string", analyzer: "lucene.german" },
               { type: "autocomplete", tokenization: "edgeGram", minGrams: 2, maxGrams: 15, foldDiacritics: true } ],
  text:      { type: "string", analyzer: "lucene.german",
               multi: { en: { type: "string", analyzer: "lucene.english" } } },
  summary:   { type: "string", analyzer: "lucene.german" },
  keywords:  { type: "string", analyzer: "lucene.german" },
  questions: { type: "string", analyzer: "lucene.german" },
  entities:  { type: "string", analyzer: "lucene.standard" },
  refs:      { type: "string", analyzer: "lucene.whitespace" },
  workspace_id: { type: "token" }, modality: { type: "token" },
  doc_type:  { type: "token" }, sender: { type: "token" }
} } })

// 3. names index on entities: quick find and conflict check
db.entities.createSearchIndex("names", { mappings: { dynamic: false, fields: {
  name:    [ { type: "string", analyzer: "lucene.standard" },
             { type: "autocomplete", tokenization: "edgeGram", minGrams: 2, maxGrams: 15, foldDiacritics: true } ],
  aliases: { type: "string", analyzer: "lucene.standard" },
  org: { type: "token" }, type: { type: "token" }
} } })
```

From Python: `coll.create_search_index(SearchIndexModel(name=…, type="vectorSearch", definition=…))`, then poll `coll.list_search_indexes(name)` until `queryable` is true or `status` is `READY`. On the 9.0 image `$listSearchIndexes` omits the top-level `type` and adds `statusDetail`, `latestDefinitionVersion` and `numDocs`, unlike the 8.3 image [verified]; a Free cluster may differ again. So accept either field and, as a last check, run a real query. Search indexes follow writes with a lag of about a second: tests and the demo must wait for that, not assume read-your-writes.

Later, not today: synonym mapping from the `synonyms` collection (analyzer rules unverified; keep the Python-side expansion in `search.expand()` until tested), `$searchMeta` facets, scalar quantisation, binary vectors (`Binary.from_vector`).

### 2.5 Pipelines

**(a) Hybrid search**, on `chunks`. Both text and vectors live in this one collection because `$rankFusion` works on a single collection and its input pipelines may only select, sort and limit [verified]. Lookups and grouping come after the fusion stage [verified].

```js
db.chunks.aggregate([
  { $rankFusion: {
      input: { pipelines: {
        lexical: [
          { $search: { index: "text", compound: {
              filter: [ { in: { path: "workspace_id", value: ALLOWED } } ],          // ethical wall, inside the engine
              should: [
                { text: { query: Q, path: "refs",     score: { boost: { value: 10 } } } },
                { text: { query: Q, path: "title",    score: { boost: { value: 8 } } } },
                { text: { query: Q, path: "entities", score: { boost: { value: 5 } } } },
                { text: { query: Q, path: "keywords", score: { boost: { value: 4 } } } },
                { text: { query: Q, path: ["questions", "summary"], score: { boost: { value: 3 } } } },
                { text: { query: Q_EXPANDED, path: ["text", { value: "text", multi: "en" }],
                          fuzzy: { maxEdits: 1, prefixLength: 3 } } },
                { phrase: { query: Q, path: "text", slop: 2, score: { boost: { value: 2 } } } }
              ],
              minimumShouldMatch: 1 } } },
          { $limit: 40 }
        ],
        semantic: [
          { $vectorSearch: { index: "vec", path: "embedding", queryVector: QV, numCandidates: 800, limit: 40,
              filter: { workspace_id: { $in: ALLOWED }, modality: { $in: ["digest", "passage"] } } } }
        ],
        media: [
          { $vectorSearch: { index: "vec", path: "embedding", queryVector: QV, numCandidates: 400, limit: 20,
              filter: { workspace_id: { $in: ALLOWED }, modality: { $in: ["image", "audio"] } } } }
        ],
        exact: [                                                                      // only when the query holds a reference
          { $match: { refs_norm: { $in: REF_CANDIDATES }, modality: "digest", workspace_id: { $in: ALLOWED } } },
          { $sort: { doc_date: -1 } },
          { $limit: 10 }
        ]
      } },
      combination: { weights: { lexical: 1.0, semantic: 1.0, media: 0.5, exact: 3.0 } },
      scoreDetails: true
  } },
  { $addFields: { why: { $meta: "scoreDetails" } } },
  { $addFields: { score: "$why.value" } },
  { $limit: 60 },
  { $project: { embedding: 0 } }
])
```

Python then does what it does today: apply the floors, pick the mode (single, many, none) and build the cards. The floors move to the vector pipelines' own scores inside `why.details`: MongoDB's cosine score is (1 + cosine) / 2, so 0.62 becomes 0.81, 0.67 becomes 0.835, 0.66 becomes 0.83 and 0.70 becomes 0.85. A chunk stays if it has a lexical or exact rank, or its vector score clears the floor. Then group by `doc_id` in Python (best chunk is the hit: page, second, snippet), fetch the documents with one `find({_id: {$in: ids}})`, and turn each `why.details` entry into a chip: "keyword #2", "meaning #1", "case number". MongoDB does not guarantee the output format of `scoreDetails` [verified], which is why this logic stays in Python and not in the pipeline.

- `Q_EXPANDED` is today's `search.expand()` output (DE/EN synonyms). `REF_CANDIDATES` is today's `exact_ids()` folding (O/0, l/i/1). Omit `exact` and `media` when they have nothing to do.
- `QV` is `embed.query(q)`, unchanged.
- Under about 10,000 chunks, `exact: true` in `$vectorSearch` (and no `numCandidates`) gives exact nearest neighbours, the same recall as today's numpy product. Test it; keep the approximate form as the default.
- `ALLOWED` is the list of workspaces the acting user is on (`workspaces.team`). In the demo the user is switched with a header `X-Acting-As`; that is a demo switch, not authentication, and the UI must say so.
- Optional on 9.0 only: a "Score fusion" toggle that swaps the stage for `$scoreFusion` with `normalization: "sigmoid"` [syntax verified, needs 8.3+]. Not on the critical path.

**(b) Passages for chat context** (`understand.context`): `$vectorSearch` on `vec` with `filter: { doc_id: { $in: ids }, modality: "passage" }`, `limit: 3`.

**(c) Related documents** (replaces the pairwise `links` table and its full rebuild after every file):

```js
db.edges.aggregate([
  { $match: { doc: DOC_ID, entity: { $type: "string" }, hub: { $ne: true } } },       // document-entity edges only
  { $lookup: { from: "edges", localField: "entity", foreignField: "entity", as: "peer",
               pipeline: [ { $match: { doc: { $ne: DOC_ID }, workspace_id: { $in: ALLOWED } } } ] } },
  { $unwind: "$peer" },
  { $group: { _id: "$peer.doc", score: { $sum: "$weight" }, why: { $addToSet: "$label" }, passage: { $first: "$peer.passage" } } },
  { $match: { score: { $gte: 1.5 } } }, { $sort: { score: -1 } }, { $limit: 8 }
])
```

Weights as in `memory.py` today (reference 3.0, fact 3.0, organisation 1.5, person 1.5, term 1.0; mentions count half; an entity in more than max(5, 25 %) of documents is a hub and is skipped).

**(d) Graph around a matter** (the graph screen):

```js
db.workspaces.aggregate([
  { $match: { _id: WS } },
  { $graphLookup: { from: "edges", startWith: "$_id", connectFromField: "nodes", connectToField: "nodes",
                    maxDepth: 1, depthField: "hop", as: "edges",
                    restrictSearchWithMatch: { workspace_id: { $in: ALLOWED }, hub: { $ne: true }, weight: { $gte: 1.5 } } } },
  { $project: { title: 1, ref: 1, "edges._id": 1, "edges.nodes": 1, "edges.kind": 1, "edges.role": 1,
                "edges.label": 1, "edges.why": 1, "edges.weight": 1, "edges.hop": 1 } }
])
```

`nodes` is an array, so one edge document is followed in both directions. `contains` edges link workspace and document; `party` edges link workspace and entity; both carry weight 3 so the weight filter keeps them. The API turns the edge list into `{ nodes, links }` and, to keep the picture readable, shows an entity only when at least two documents share it or it is a party.

**(e) Conflict check** (Kollisionsprüfung), firm-wide on purpose; it returns matter, role and path, never document content:

```js
db.entities.aggregate([
  { $search: { index: "names", compound: {
      filter: [ { equals: { path: "org", value: ORG } } ],
      should: [ { autocomplete: { query: NAME, path: "name", fuzzy: { maxEdits: 1 } } },
                { text: { query: NAME, path: ["name", "aliases"], fuzzy: { maxEdits: 1 } } } ],
      minimumShouldMatch: 1 } } },
  { $limit: 5 },
  { $graphLookup: { from: "edges", startWith: "$_id", connectFromField: "nodes", connectToField: "nodes",
                    maxDepth: 2, depthField: "hop", as: "trail",
                    restrictSearchWithMatch: { org: ORG, kind: { $in: ["party", "officer_of", "represents", "same_iban"] } } } },
  { $set: { parties: { $filter: { input: "$trail", cond: { $eq: ["$$this.kind", "party"] } } } } },
  { $match: { "parties.0": { $exists: true } } },
  { $lookup: { from: "workspaces", localField: "parties.workspace_id", foreignField: "_id", as: "matters",
               pipeline: [ { $project: { title: 1, ref: 1, type: 1 } } ] } },
  { $project: { name: 1, type: 1, matters: 1,
                "parties.workspace_id": 1, "parties.role": 1, "parties.hop": 1, "parties.nodes": 1,
                "trail.nodes": 1, "trail.kind": 1, "trail.hop": 1, "trail.why": 1, "trail.passage": 1 } }
])
```

Python walks `trail` from the name to each party edge and prints the chain (Jens Kramer, managing director of, Baufix GmbH, opponent in, 12 O 345/26) with the proof line of every step. The result is a hit to check, not a verdict: the screen says "Treffer, bitte prüfen".

**(f) The agent: a change-stream consumer**

```python
PIPE = [{"$match": {"$or": [
    {"operationType": {"$in": ["insert", "replace"]}, "fullDocument.status": "ready"},
    {"operationType": "update", "updateDescription.updatedFields.status": "ready"}]}}]

def run_agent():
    state = db.agent_state.find_one({"_id": "agent:documents"}) or {}
    kw = {"resume_after": state["token"]} if state.get("token") else {}
    with db.documents.watch(PIPE, full_document="updateLookup", **kw) as stream:
        for change in stream:
            doc = change["fullDocument"]
            file_into_workspace(doc)        # case number -> workspaces.ref, else party names, else stays in the inbox
            memory.index_document(doc)      # upsert entities and edges
            proactive.after_ingest(doc["_id"])   # cards -> tasks (upsert on item_id + skill + inputs_hash)
            refresh_stats(doc["workspace_id"])   # pipeline (i) below
            store.log("agent", "handled", doc_id=doc["_id"], workspace_id=doc["workspace_id"])
            db.documents.update_one({"_id": doc["_id"]}, {"$set": {"agent_seen_at": store.now_iso()}})
            db.agent_state.update_one({"_id": "agent:documents"},
                                      {"$set": {"token": change["_id"], "at": store.now_iso()}}, upsert=True)
```

On start, before watching, it also handles `documents.find({status: "ready", agent_seen_at: None})`, which covers a lost resume token. Every step is an upsert, so replaying an event is harmless. The `agent_seen_at` write changes no `status`, so it does not trigger the stream again. If the saved token is refused because the history has rolled over, open the stream without it; the catch-up query has covered the gap.

**(g) Live UI: one database-level change stream feeds SSE** (replaces the in-process fan-out of `events.py`):

```python
WATCH = [{"$match": {"ns.coll": {"$in": ["documents", "tasks", "batches"]},
                     "operationType": {"$in": ["insert", "update", "replace"]}}}]
with db.watch(WATCH, full_document="updateLookup") as stream:
    for ch in stream:
        coll, doc = ch["ns"]["coll"], ch.get("fullDocument") or {}
        if coll == "documents":
            events.publish({"id": doc["_id"], "status": doc.get("status"), "title": doc.get("title"),
                            "category": doc.get("category"), "kind": doc.get("kind"), "workspace_id": doc.get("workspace_id")})
        elif coll == "tasks":
            events.publish(card_view(doc), name="draft")
        else:
            events.publish({"id": doc["_id"], "total": doc.get("total"), "counts": doc.get("counts")}, name="batch")
        events.publish({"coll": coll, "op": ch["operationType"], "id": str(ch["documentKey"]["_id"]),
                        "fields": list((ch.get("updateDescription") or {}).get("updatedFields", {}))[:6]}, name="change")
```

The event shapes are today's, so `ingest-adapter.ts` and `use-brain.ts` keep working; `batch` and `change` are new. Send a document event to the UI only when `updatedFields` touches `status`, `title`, `category` or `workspace_id`; otherwise bookkeeping writes such as `agent_seen_at` arrive as duplicate rows. The `change` ticker line goes out for every event. Any browser on the firm's network gets the same events, which is what makes this a shared hub. Time series collections cannot be watched [verified]: the audit list and the throughput chart are fetched by request, triggered by `batch` events.

**(h) Batch throughput from the time series**

```js
db.audit.aggregate([
  { $match: { "meta.kind": "ingest", action: "indexed", batch_id: BATCH, ts: { $gte: T0 } } },
  { $group: { _id: { $dateTrunc: { date: "$ts", unit: "second", binSize: 5 } }, files: { $sum: 1 }, ms: { $avg: "$ms" } } },
  { $project: { _id: 0, t: "$_id", files: 1, ms: 1 } },
  { $densify: { field: "t", range: { step: 5, unit: "second", bounds: "full" } } },
  { $set: { files: { $ifNull: ["$files", 0] } } },
  { $setWindowFields: { sortBy: { t: 1 }, output: {
      total:   { $sum: "$files", window: { documents: ["unbounded", "current"] } },
      per_min: { $sum: "$files", window: { range: [-55, 0], unit: "second" } } } } }
])
```

**(i) Matter figures as a materialised view**

```js
db.documents.aggregate([
  { $match: { workspace_id: WS, status: { $ne: "trashed" } } },
  { $group: { _id: "$workspace_id", docs: { $sum: 1 }, pages: { $sum: { $ifNull: ["$pages", 0] } },
              open: { $push: { $filter: { input: { $ifNull: ["$deadlines", []] }, cond: { $ne: ["$$this.done", true] } } } } } },
  { $set: { open: { $reduce: { input: "$open", initialValue: [], in: { $concatArrays: ["$$value", "$$this"] } } } } },
  { $project: { stats: { docs: "$docs", pages: "$pages", open_deadlines: { $size: "$open" },
                         next_due: { $min: "$open.due" }, at: "$$NOW" } } },
  { $merge: { into: "workspaces", on: "_id", whenMatched: "merge", whenNotMatched: "discard" } }
])
```

**(j) What is due, across matters**

```js
db.documents.aggregate([
  { $match: { workspace_id: { $in: ALLOWED }, "deadlines.done": false } },
  { $unwind: "$deadlines" }, { $match: { "deadlines.done": false } },
  { $set: { days_left: { $dateDiff: { startDate: "$$NOW", endDate: { $toDate: "$deadlines.due" }, unit: "day" } } } },
  { $sort: { "deadlines.due": 1 } },
  { $lookup: { from: "workspaces", localField: "workspace_id", foreignField: "_id", as: "ws" } },
  { $project: { title: 1, workspace_id: 1, due: "$deadlines.due", what: "$deadlines.what", days_left: 1,
                matter: { $first: "$ws.title" }, ref: { $first: "$ws.ref" } } }
])
```

**(k) Register facets**: a plain `$facet` on `documents` (`$sortByCount` on `doc_type`, `sender`, `workspace_id`, and the year from `doc_date`). Always works; `$searchMeta` can replace it later.

**(l) One commit per understood file**: when `ingest.process` finishes, the document update, the replacement of its chunks and the `contains` edge go in one multi-document transaction (`session.with_transaction`), so the search index never sees half a file. Audit events are written after the commit, because time series collections do not accept writes inside transactions [verified].

### 2.6 Schema validation and encryption

```js
db.runCommand({ collMod: "documents", validationLevel: "strict", validationAction: "error", validator: { $jsonSchema: {
  bsonType: "object",
  required: ["_id", "org", "name", "kind", "sha256", "status", "created_at"],
  properties: {
    status: { enum: ["processing", "reading", "ready", "needs_review", "fenced", "trashed"] },   // compare with the code first
    kind:   { enum: ["image", "pdf", "audio", "video", "text", "email", "other"] },
    sha256: { bsonType: "string", pattern: "^[a-f0-9]{64}$" },
    deadlines: { bsonType: "array", items: { bsonType: "object", required: ["due", "what"],
                 properties: { due: { bsonType: "string", pattern: "^\\d{4}-\\d{2}-\\d{2}" }, done: { bsonType: "bool" } } } },
    sensitive: { bsonType: "object", additionalProperties: { bsonType: "binData" } }     // plaintext is refused by the server
  } } } })
```

A wrong enum blocks ingest: start with the required keys, the `sha256` pattern and the `sensitive` rule, and add the enums last, after comparing them with the values the code writes. Same idea on `tasks` (status enum, `checks[].name` and `ok` required) and `edges` (`nodes` is an array of exactly two strings, `kind` enum, `weight` a number of at least 0). If time allows, try the documented `encrypt` keyword for the known sensitive fields; `bsonType: "binData"` is the form that certainly works.

Encryption, honest version:
- **Client-side field level encryption with explicit calls** works on Community; automatic encryption needs Enterprise or Atlas. That is MongoDB's long-documented split, stated here from knowledge: the page read today was the Queryable Encryption one, which shows the same split. `uv add "pymongo[encryption]"`; `ClientEncryption(kms_providers={"local": {"key": <96 bytes>}}, key_vault_namespace="encryption.__keyVault", …)`; the client is opened with `AutoEncryptionOpts(…, bypass_auto_encryption=True)` so reads decrypt by themselves.
- **One data key per workspace** (`keyAltNames: ["ws:<workspace_id>"]`). Random algorithm for date of birth and insurance number; deterministic for IBAN, so "same IBAN" still matches inside a matter.
- **Destroying the key** (`delete_key`) makes that matter's sensitive fields unreadable everywhere, backups included. The driver caches keys for about a minute; open a fresh client in the demo. It covers the encrypted fields only, not the full text or the originals; say that.
- The master key is a file outside the repo and outside the database volume (`~/.aktenlage/master.key`, mode 600, test key for test data). Never print it.
- Not available on Community: automatic encryption and native encryption at rest. Disk encryption covers the rest. Queryable Encryption does not work together with MongoDB Search [verified], so we do not use it.
- Time series collections support neither encryption nor validation [verified]: audit events carry ids, never names or contents.

### 2.7 What a judge sees

Mechanism: every API answer built from an aggregation carries `_trace` (collection, the pipeline with vectors shortened to `"[768 floats]"`, milliseconds, result count). An **Under the hood** drawer shows the trace of the current view, a live ticker of change events, and the raw document. One helper does it: `store.agg(collection, pipeline, label)`.

| Feature | Where | What is visible |
|---|---|---|
| Vector Search | Search, drawer | the `$vectorSearch` stage with its filter; chip "meaning #1" |
| Search | Search, quick find | `$search` with `lucene.german`; a typo still finds; autocomplete on names |
| `$rankFusion` | Search, drawer | one pipeline, the weights, per-hit ranks from `scoreDetails` |
| `$graphLookup` | Graph, conflict check | the path person, company, matter and the stage that found it |
| Change streams | Inbox, batch, agent | ticker lines such as `update documents f_ab12cd status`; "resumed from token saved 12:41:07" |
| GridFS | Viewer, System | the file streams from `originals.files`; count and size on the System screen |
| Time series | Batch chart, audit tab | throughput per 5 seconds, access list per matter |
| Aggregation | Hub, matter, register | `$merge` figures, `$dateDiff` days left, `$facet` counts, German collation sort |
| Schema validation | Facts panel, drawer | the server's refusal of a plaintext IBAN (error 121) |
| Field level encryption | Facts panel | `Binary(6)` in the raw document, readable value in the UI, key per matter |
| Transactions | Drawer | "1 document, 9 chunks, 1 edge in one transaction" |
| Self-hosted | System, top bar | host, version, replica set, index states, Wi-Fi off |

If a screen is cut, its collections still exist from the first hour: show them in MongoDB Compass (installed).

### 2.8 Exit test for the foundation

`scripts/smoke_mongo.py --uri …` in a throwaway database `aktenlage_smoke`, dropped at the end. It must pass before any module is ported, on the local container and on the Free cluster if it is used. Appendix B has a mongosh version of checks 3 to 8, 11 and 12 to paste as soon as Docker is up.

1. `hello` shows a replica set; version at least 8.0.
2. `ensure_schema()` twice without error; `audit` is a time series collection.
3. Indexes `vec`, `text`, `names` become queryable within 60 seconds.
4. 30 synthetic chunks with random unit vectors: pipeline (a) returns hits that carry `scoreDetails`.
5. `$vectorSearch` with `filter: { workspace_id: { $in: [...] } }` returns only those workspaces.
6. `$scoreFusion` runs when the version is at least 8.3; otherwise skipped with a note.
7. A change stream on `documents` delivers a status update within 2 seconds and resumes from a saved token; a database-level stream (`db.watch`) opens and delivers although the database holds a time series collection.
8. Inserting a document with a plaintext `sensitive.iban` fails; with an encrypted value it succeeds.
9. Encryption round trip; after `delete_key`, a fresh client cannot decrypt.
10. GridFS: upload 1 MB, read bytes 100 to 199 by seek, compare.
11. Pipeline (e) over three edges returns the two-hop trail.
12. Pipeline (h) returns rows; updating a measurement field in `audit` is refused.

---

## 3. Migration

### 3.1 Repository

The product lives in its own repository. Fastest clean way: keep working in `/Users/mac/Documents/Work/personal/papierkram-mongodb`, which is already a fresh clone.

1. `git tag papierkram-base e8e30f9`: the line between old and new work.
2. Rename the remote so nothing can reach the old repo by accident: `git remote rename origin papierkram-upstream` and `git remote set-url --push papierkram-upstream no_push`.
3. `git switch -c buildathon-2026-12-17`. Commit locally at each checkpoint.
4. A new GitHub repository and the first push happen when the owner says so.
5. No GitHub Actions. Keep the repo's existing hooks and the security self-check under `security/` as they are.

### 3.2 Module by module (`papierkram-api/papierkram/`)

| File | Change | Slice |
|---|---|---|
| `pyproject.toml` | add `pymongo[encryption]` (current 4.x); numpy stays for `embed.py` | S0 |
| `config.py` | add `MONGODB_URI` (default `mongodb://127.0.0.1:27018/?directConnection=true`), `MONGODB_DB` (`aktenlage`), `ORG`, `KMS_KEY_PATH`; drop `DB_PATH`; `WORK` stays as temp space | S0 |
| `store.py` | **rewrite.** Client, collection handles, two GridFS buckets, `ensure_schema()` (section 2.4 and 2.6), `agg()` with trace, `get_file(id)` returning the same keys as today plus `id`, `put_chunks()`, `commit_ready()` (transaction), `delete_item()`, `log()`, `enc()`, `shred()`, `now_iso()`. `q`, `q1`, `x`, `tx`, `VECS` disappear. | S0 |
| `events.py` | keep `subscribe()` and `publish()`; add `start_bridge(loop)`: a daemon thread running loop (g). Then delete the direct `events.publish` calls that mirror a database write, or every event arrives twice: `ingest.py` lines 100, 190, 220 and 362, `drafts.py` 77, 160, 195 and 206, `proactive.py` 357. Keep `ingest.py` line 271 (the early `card` event from the extraction callback): no database write stands behind it. | S1 |
| `ingest.py` | `ingest_bytes`: dedupe with `documents.find_one({org, sha256})`; bytes into GridFS `originals`; a temp copy in `WORK` for pdftotext, Tesseract and ffmpeg, deleted afterwards. **Fast lane:** for files whose text is cheap (text, e-mail, PDF with a text layer) chunk and embed at once, so passages are searchable in under a second; the model's reading follows. `process`: no more moving files between folders and no `INDEX.md`; the digest becomes `documents.digest_md`; facets and deadlines become fields; `_write_fts` becomes the digest chunk; finish with `store.commit_ready()`. Remove the direct calls to `memory.rebuild_quietly()` and `proactive.after_ingest_quietly()`: the agent does both. Count into `batches` with `$inc`; write one audit event per stage. Two queues: a single upload is taken before batch items, so a dropped file is read within seconds while a batch runs. Keep `mask()`, `norm_id`, `slugify`, `new_id`, `render_digest`, `vec_dim_ok`. | S1 |
| `api.py` | lifespan: `ensure_schema()`, `events.start_bridge()`, agent thread. `/items/{id}/file`: stream from GridFS with HTTP Range (`grid_out.seek`), needed for audio seeking and PDF paging. `/thumb` from `derived`. `/digest` from the field. `/browse`, `/recent`, `/stats`, `/deadlines` as finds and pipeline (j). New routes in 3.4. | S1, S2 |
| `search.py` | keep `parse`, `expand`, `exact_ids`, `card`; replace the numpy and FTS5 body of `search()` with pipeline (a) and the Python floors. `fts_query`, `_df`, `_chunk_cos` go. | S2 |
| `understand.py` | `context()`: facts from `documents`, passages by pipeline (b), related by (c), open cards from `tasks`. | S2 |
| `memory.py` | keep the regexes (`LABEL`, `AZ`, `IBAN`, `FACTS`, `TERMS`) and `_fold`, `_norm`. `rebuild()` becomes `index_document(doc)`: upsert entities and document-entity edges, set `hub`. `linked()` is pipeline (c). `superseded()` is a query on documents sharing a `ref` entity with a later `doc_date`. New: `officer_of` (regex on "Geschäftsführer: …") and `party` edges. | S3 |
| `proactive.py` | SQL becomes finds on `documents.deadlines`, `tasks`, `edges`. New builder `_deadline_card` for skill `court-deadline`: served date plus period, end of period moved off weekends and public holidays (§222 ZPO), a one-week advance reminder, checks and source quote, `.ics` through the existing route. Code computes; the card says "Vorschlag, bitte prüfen". | S3 |
| `agent.py` | **new.** Loop (f), `file_into_workspace()`, `refresh_stats()` (pipeline i). Runs as a thread in the API today; `python -m papierkram.agent` later, which also allows the kill-and-resume demo. | S3 |
| `drafts.py` | `save()` becomes an upsert into `tasks`; `card_json` becomes real fields; routes unchanged; `/tasks` as an alias of `/drafts`. | S3 |
| `local.py` | `/ingest/path` creates a `batches` document, returns `{batch_id, total}` at once and ingests in a thread; optional `workspace` in the body, else the folder's `workspace.json` decides. Allowed roots get the corpus folder through `PAPIERKRAM_ALLOWED_ROOTS`. `MAX_FILES` is 500 per call. Watches move to `agent_state`. | S4 |
| `manage.py` | port what the UI uses: `/items` (find with German collation, sort, paging), `/facets` (pipeline k), `/categories`, `/due-soon`, `/ask`, trash as `status: "trashed"`. Disable `/export` and `/describe` today. | S2 to S4 |
| `screen.py` | disable the router today (overlay bird context). | cut |
| **Unchanged** | `rules.py`, `extract.py`, `media.py`, `embed.py`, `skills.py`, `gateway.py`, `voice.py`, `stt_runner.py`, `papierkram-api/skills/*` (one new folder `court-deadline/SKILL.md`). | |
| Tests | `test_rules.py`, `test_unit.py` stay. `conftest.py` points at a throwaway database. The others get ported after the event; today the gate is `scripts/smoke_mongo.py` plus the QA walk. | |

Rule while porting: a router that is not ported yet is not included in `api.py`. Nothing half-works.

### 3.3 Web (`papierkram-web/`)

Reused as they are: the chat thread, the canvas and its block catalogue, all viewers, the drop zone, `lib/brain.ts` proxy, `styles/tokens.css`.

| File | Change |
|---|---|
| `.env.local` | `BRAIN_URL=http://127.0.0.1:8787`; start with `next dev -p 3100 -H 127.0.0.1` |
| `app/api/brain/[...path]/route.ts` | the proxy forwards only listed request headers: add `x-acting-as` |
| `components/top-bar.tsx`, `app/layout.tsx` | bird plus wordmark as text; firm name; acting-as chip; "Local · self-hosted" badge; Under-the-hood toggle |
| `components/app-shell.tsx` | left rail: Hub, Matters (or Patients), Register, Search, Graph, Agent, System |
| `components/dashboard/*` | becomes the Hub: cards across matters, matter list with next due date from `stats` |
| new `components/workspace/*` | matter header (binder spine, reference, parties) and tabs |
| new `components/mongo/under-the-hood.tsx`, `lib/trace-store.ts` | drawer: pipeline, ticker, raw document |
| new `components/ingest/batch-progress.tsx` | counters, throughput line, ledger rows |
| new `components/graph/*` | SVG graph with a fixed radial layout (no new library) and the conflict-check panel |
| new `components/register/*` | dense table with facet rail |
| `app/api/chat/route.ts` | system prompt for a firm assistant ("organise and retrieve; no legal advice, no diagnosis"); tools take `workspace_id`; new tools `related_graph` and `conflict_check`; tool results carry `_trace` to the drawer |
| `lib/ingest-store.ts`, `components/chat/ingest-adapter.ts` | handle the `batch` and `change` events |

Load the `unslop-anything` skill before the first screen and run it as the last pass (standing rule). Browser checks follow the standing rule: Haiku subagents with `ego-browser` on `127.0.0.1:3100`, report folder `notes/mongodb-buildathon-2026-12-17/qa/`.

### 3.4 API contract (the seam between backend and frontend)

```
GET  /workspaces                      -> [{id, type, title, ref, parties, stats}]
GET  /workspaces/{id}                 -> header, facets, latest documents, open tasks          (+ _trace)
GET  /search?q=&workspace=            -> today's shape + hits[].why[]                          (+ _trace)
GET  /items?workspace=&doc_type=&sender=&year=&q=&sort=&page=   -> rows + facets              (+ _trace)
GET  /graph?node=&depth=              -> {nodes: [{id, type, label}], links: [{a, b, kind, why, weight}]}   (+ _trace)
POST /conflict-check {name}           -> {matches: [{entity, path, matter: {id, title, ref}, role, hops}]}  (+ _trace)
POST /ingest/path {paths, workspace?, label?}   -> {batch_id, total}
GET  /batches/{id}                    -> counters + throughput series                           (+ _trace)
GET  /audit?workspace=&limit=         -> events                                                 (+ _trace)
GET  /system                          -> {mongo: {host, version, replica_set, self_hosted}, indexes, counts, gridfs, models}
GET  /events                          -> today's events + "draft" + "batch" + "change"
header X-Acting-As: <user>            -> demo-only user switch for the ethical wall
```

Everything that exists today (`/items/{id}`, `/file`, `/thumb`, `/digest`, `/browse`, `/recent`, `/context`, `/deadlines`, `/stats`, `/drafts*`, `/ask`, `/ingest`) keeps its shape.

---

## 4. Screens for the Claude Design canvas

A new canvas, made as a new design artifact (read the artifact guide for designs first); the old board (`https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL`, sources in `Papierkram/design/canvas-source/`) stays untouched and is the visual reference. Artboards 1440 by 900. Tokens from `Papierkram/design/TOKENS.md`, nothing new: desk `#EFEAE0`, paper `#F7F4EE`, sheet `#FFFDF8`, ink `#1A1714`, rule `#DDD5C7`, stamp red `#ED1C24` only where something needs the user, kraft `#D8CCB6`, IBM Plex, squared paper behind canvases, binder spines, the EINGEGANGEN stamp. No cards inside cards, no gradients, no emoji, a different layout per screen. Use the real demo content below so the design doubles as the spec.

Design content: firm "Kanzlei Hartmann", user "RA Hartmann". Matters (all invented): 12 O 345/26 Schneider ./. Baufix GmbH (water damage, LG Berlin, reply due 23.12., hearing 03.02.2027); 4 Ca 1182/26 Brandt ./. Nordlicht Logistik GmbH (dismissal); 67 C 211/26 Hoffmann ./. Nordwohn Immobilien GmbH (rent reduction); 23 O 98/26 Lindqvist ./. Autohaus Westend GmbH (defective car); 9 O 412/25 Kita Sonnenhof e.V. ./. Planbau Nord GmbH (building defects); 61 VI 733/26 estate Weber; plus two advisory matters. Practice: "Praxis Dr. Krüger", patient Max Mustermann and eleven more.

In build order:

| # | Screen | Purpose | Key elements | MongoDB feature shown |
|---|---|---|---|---|
| 1 | **Frame** (top bar, left rail) | the firm-level shell every screen sits in | bird and wordmark; firm name; switch Kanzlei / Praxis; quick-find field; acting-as chip; badge "Local · self-hosted · 127.0.0.1:27018"; Under-the-hood toggle; rail: Hub, Matters, Register, Search, Graph, Agent, System | self-hosted status; autocomplete (`$search`) |
| 2 | **Search** with the drawer open | deep search across what the user may see | query field with matter filter chips; hits as passages (page or second, highlighted words) with why-chips; right: the drawer with the pipeline folded per stage, timing, result count | `$rankFusion`, `$search`, `$vectorSearch`, filter as ethical wall, `scoreDetails` |
| 3 | **Under the hood** drawer (component, three states) | makes the database visible on every screen | state Pipeline (mono, on sheet, like a typed file note); state Live (change-event ticker); state Document (raw document, `Binary(6)` for encrypted fields) | every feature; change streams |
| 4 | **Agent** (Vorgänge) with the deadline card open | what the agent found without being asked | queue grouped by due date; one red item; card detail: title "Reply due 23.12.2026", checks with ticks, quoted source line with a link to the page, actions Approve, Calendar file, Draft extension request; footer "watching documents · resume token saved 12:41:07" | change stream consumer with resume token; validated `tasks` |
| 5 | **Batch** (Posteingang, Stapel) | large volumes arriving, live | header "300 files · 61 MB"; three counters Received, Searchable, Understood; one throughput line (files per minute); ledger rows flipping status, each stamped; note "originals in GridFS" | GridFS, change streams, time series with `$setWindowFields` |
| 6 | **Graph** with conflict check | how things connect across matters | left: field "Check a name" with result chain Jens Kramer, managing director of, Baufix GmbH, opponent in, 12 O 345/26, and a stamp "Treffer, bitte prüfen"; right: node-link view around the matter (documents, people, organisations, court) on squared paper; edge detail shows the proof line | `$graphLookup` |
| 7 | **Hub** (Heute) | the firm at a glance | one row of plain figures (files, open deadlines, due this week); list of what needs the user, across matters; matter list as binder spines with next due date; recent arrivals | `$merge` materialised figures, `$dateDiff`, change streams |
| 8 | **Matter** (Akte) | one case file as a workspace | spine header with reference, parties, court; tabs Overview, Documents, Timeline, Graph, Chat, Audit; overview: key facts, next deadlines, parties, latest documents | aggregation (`$facet`, timeline by `$unionWith`), time series (audit tab) |
| 9 | **Register** (index) | browse everything fast | dense table (date, title, type, sender, matter), keyboard-first; facet rail with counts; sort A to Z | `$facet` counts, German collation, `$search` filter |
| 10 | **Document** with facts | one document and what was read from it | adapt the old Letter board; facts panel with a "Sensitive" group (lock icon, masked value, reveal on click); strip "3 accesses this week" | field level encryption, schema validation, time series |
| 11 | **Patient** (Patientenakte) | the practice version of screen 8 | header with encrypted identifiers; timeline of letters, lab results, referrals, images; lab values as a small table from the lab's own numbers; image tile labelled "Public sample image, not a patient of this practice"; cards "Referral valid until 02.01.2027", "Insurer asks for documents by 22.12." | same engine; per-patient key |
| 12 | **System** | where it runs | adapt the old System board; services (mongod, mongot, chat, extraction, embeddings, API, web) with state; data location; index states; GridFS size; "outbound connections: none"; the one compose command | deployment, `$listSearchIndexes` |
| 13 | **Chat** over all files | ask the whole firm or one matter | keep the old Main board; scope chip (firm or matter); answers cite passages; each tool call can open the drawer | all of the above through tools |

Design the first six before the build starts; 7 to 9 if the hour allows; 10 to 13 are copy changes on existing boards.

---

## 5. Schedule and cut line

Times assume the plan is read at about 07:40 and the owner leaves at 09:10. Fixed points: 10:00 doors, 13:30 feature freeze, demos from about 14:15. Ask at 10:00 when demo applications close.

### 5.1 Sequential schedule (the default)

| Time | Block | Done when |
|---|---|---|
| 07:40 to 07:55 | **Preflight.** Decisions D1 to D5. Start Docker; replace the container by the compose service (`DO_NOT_TRACK=1`, named volumes). Start embeddings (:8090) and extraction (:8081) from the files on disk; start the chat model. Tag, remote, branch. | `docker ps` healthy; `curl 127.0.0.1:8090/health` ok; branch exists |
| 07:55 to 08:45 | **Design** in Claude Design: screens 1 to 6. | owner has seen and accepted the six boards |
| 08:45 to 09:10 | **S0 Foundation**: `config.py`, new `store.py`, `ensure_schema()`, `scripts/smoke_mongo.py`. Before leaving home: anything that needs Wi-Fi (model download, images, `uv add`, `npm install`). | smoke test items 1 to 5 green; commit |
| 09:10 to 09:55 | Travel, registration. Laptop closed. | |
| 10:00 to 10:55 | **S1 Ingest slice** (the agent builds while the owner is at networking and MongoDB's show and tell): GridFS, `documents`, `chunks`, fast lane, change-stream bridge to SSE, file serving with Range. Ingest `demo-data-plus/`. | drop a file in the old UI: it appears live and opens from GridFS; commit |
| 10:55 to 11:45 | **S2 Search slice**: pipeline (a), `understand.py`, `/items` and facets; rename and frame (screen 1); search screen with drawer (2, 3); matter filter. | **Checkpoint 1:** the witness question returns the scanned page; the drawer shows the pipeline; chat answers with a citation |
| 11:45 to 12:30 | **S3 Agent slice**: `agent.py`, auto-filing by case number, `memory.index_document`, `court-deadline` card, ticker in the drawer, agent screen (4). | dropping the court order produces the red card without any click. **Cut line reached.** |
| 12:30 to 13:05 | **S4 Volume slice**: corpus generator (section 7), batch endpoint, batch screen (5). Start the pre-ingest in the background. | 300 files run through with live counters |
| 13:05 to 13:30 | **S5 Graph slice**: `/graph`, `/conflict-check`, screen 6. | "Jens Kramer" returns the chain |
| 13:30 | **Feature freeze.** | |
| 13:30 to 13:50 | QA walk (Haiku plus ego-browser on `127.0.0.1:3100`) over the six demo beats; fix blockers only; unslop pass; `scripts/demo_reset.sh` works. | all six beats pass twice |
| 13:50 to 14:10 | Rehearse twice with Wi-Fi off; record the second run as backup video. Apply for a demo slot as early as the organisers allow. | recording saved |
| 14:10 to 15:00 | Demo. Reset state before going up. | |

S6 (encryption panel, validator refusal, audit tab, patient screen, hub polish) happens only if a checkpoint is reached early. Its collections exist from S0, so it can be shown in Compass either way.

### 5.2 Cut line: the minimum demo

Must exist by **12:30**. If it does not, stop adding and stabilise.

1. Files, text and vectors in MongoDB (GridFS, `documents`, `chunks`); the corpus is at least the 31 files of `demo-data-plus/`.
2. `$rankFusion` search with the pipeline visible, even as a plain preformatted block.
3. A file arriving live through the change stream, and the deadline card written by the change-stream consumer.
4. The renamed shell with a matter list and a matter filter.

Told, not shown, if cut: batch chart, graph screen, encryption, audit tab, practice screen. The floor below that: today's Papierkram UI on the new store, with Compass beside it showing collections and indexes, and pipelines (a) and (e) run from a prepared mongosh playground file.

### 5.3 With parallel lanes (only if the owner says so; the standing rule is no subagents)

- **Lane A, main session:** S0, S1, S2 backend, S3, S5 backend.
- **Lane B, frontend, from 10:00:** screens 1 to 6 against JSON fixtures that follow section 3.4, in its own worktree.
- **Lane C, corpus, from 07:55 or 10:00:** the generator of section 7 and nothing else; touches only `scripts/` and `corpus/`.

Merge all lanes into the feature branch by 12:45, then remove the worktrees (standing hygiene rule). This moves the cut line to about 11:45 and makes S6 realistic.

---

## 6. Risks and fallbacks

| Risk | Sign | Fallback |
|---|---|---|
| **Atlas Local container fails or Docker dies** (off at 06:55, started 06:57, off again from 07:04) | `docker ps` errors; container unhealthy | 1. Restart Docker, `docker compose --profile dev up -d`; data sits in named volumes. 2. Pin another tag pulled on home Wi-Fi (`:9.0`, or `:8.3` with the older search process; `$rankFusion` works from 8.0). 3. Switch `MONGODB_URI` to the Free cluster standby, if the owner created one, and say so in the demo. 4. Last resort: a second, user-owned `mongod --replSet` from the Homebrew binary on another port gives change streams, graph, GridFS, time series and validation but no Search, so search would need the old numpy path; do not build this unless 1 to 3 have all failed by 11:00. |
| **Memory**: Docker VM plus a 22 GB chat model plus browsers | swap grows, models slow down | Use Qwen3.5-4B, not Qwen4-35B, if D3 allows. Close the other Next server and unused apps. If the owner agrees, cap Docker at 4 CPUs and 6 GB. Run the whole demo configuration together by 11:45, not at 13:30. |
| **Models missing** (`~/Models/hackathon`) | no server on 8080/8081/8090 | D3. Minimum that works: embeddings (DigUp's EmbeddingGemma Q8_0 with projector), extraction (Parrot's Qwen3.5-2B Q8_0, without the draft-MTP flags), chat and vision (Qwen4-35B `start.sh`). Read the other apps' files in place; do not move them. |
| **No speech model** | audio files stay unread | Leave audio out of today's corpus and demo; say "voice memos work, not shown today". |
| **Embedding dimension or model mix** | index build error, or poor matches | One model file for the whole corpus. At start compare `len(embed.query("x"))` with the index definition and refuse to run on a mismatch (`vec_dim_ok` exists). Store `embed_model` on every chunk. |
| **Ingest speed for a large batch**: reading with the model takes about 4.2 s per file, vision about 3.6 s per scan (`docs/TECHNICAL.md`), so 500 files need 20 to 25 minutes | "Understood" counter crawls | Two lanes: the fast lane makes text files searchable at once (estimate: 0.1 to 0.2 s each, so 300 files in about a minute; measure it at 12:45); the model follows behind. Ingest two matters and the practice before the demo; in the live batch the model keeps reading behind the demo and a dropped file goes first. |
| **Related-links rebuild** runs over all files after every file today | ingest gets slower with every file | Replaced by per-document entity edges and pipeline (c); no full rebuild. |
| **Search index lag** (about a second) | a just-dropped file is not found yet | Poll in tests; in the demo the agent card comes before the search. |
| **Untested syntax** in section 2 (text index definition, `in` on token fields, `scoreDetails` layout, `exact: true`) | index or query error | The smoke test finds it in S0. Simplest working forms: `mappings: { dynamic: true }` for the text index; filter by `$match` after the fusion if the `in` clause fails. |
| **Encryption library on this Mac** | `pymongocrypt` import error | Cut the encryption panel; keep the validator; show the idea on the System screen as "next". |
| **Venue Wi-Fi** | pulls and installs hang | Everything that downloads happens before 09:10. `pull_policy: never` in compose. Phone hotspot. The demo runs with Wi-Fi off anyway. |
| **Time** | Checkpoint 1 later than 12:00 | Go straight to the cut line of 5.2; drop S4 and S5; show those collections in Compass. |
| **Hackathon rules unknown** (pre-existing project, Atlas expected, demo application) | | Ask at 10:00 (D6). State what was built today; the tag proves it. If Atlas is expected, the standby cluster and the "same code" line answer it. |
| **Test-data rule** | | Only `demo-data*`, the ZUGFeRD samples already in the repo, and the generated corpus. The owner's own files never enter; `PAPIERKRAM_ALLOWED_ROOTS` lists only those folders. |
| **Medical-device wording** | the model describes an X-ray | For image files in a patient workspace skip the vision caption; title from the file name and the linked report. Copy says "organise and retrieve". No sentence about findings anywhere. |
| **Names that exist** | "Baufix" is also a real DIY brand, to my knowledge; "Papierkram" an accounting product | Before the public video, rename the opponent in the generator to a clearly invented name and regenerate. For today's room it is low risk. |
| **Claims a MongoDB judge will test** | "Atlas Local in production", "encrypted at rest" | Use the wording of 1.4 and 2.6: development image today, Community Server plus Community Search for customers; field level encryption plus disk encryption. |
| **Demo cannot be repeated** | second rehearsal shows duplicates | `scripts/demo_reset.sh` removes the live batch and the dropped file (documents, chunks, edges, tasks, GridFS) by `batch_id`; `scripts/demo_check.sh` checks services, index states and counts. |
| **Fonts or assets need the network** | blank fonts with Wi-Fi off | Rehearse with Wi-Fi off at 13:50, not on stage. |

---

## 7. Test data: a large invented corpus

Everything is invented. Every text carries the footer already used in the repo ("Demo – fiktiv. Alle Namen, Firmen und Aktenzeichen sind erfunden."), images carry it rendered, e-mails use `.example` addresses and a header `X-Demo: fiktiv`.

### 7.1 Size and layout

About **560 files** (roughly 100 to 200 MB), kept out of git; the generator and its seed are committed.

```
corpus/
  kanzlei-hartmann/                      org.json
    2026-0417_schneider-baufix/          workspace.json + files   (hero matter; takes the legal files from demo-data-plus)
    2026-0421_brandt-nordlicht/          dismissal protection, labour court
    2026-0388_hoffmann-nordwohn/         rent reduction
    2026-0402_lindqvist-autohaus/        defective car
    2025-0351_kita-sonnenhof-planbau/    building defects
    2026-0440_nachlass-weber/            certificate of inheritance
    2026-0399_software-nord-vertrag/     contract advice, German and English
    2026-0356_nowak-unfall/              traffic accident, insurer letters
    _posteingang/                        12 unfiled arrivals that go into the live batch; the agent files them by case number
    _live/                               dropped by hand in the demo: the court order photo, the Kramer enquiry
  praxis-dr-krueger/                     org.json
    P-1001_mustermann-max/               hero patient (health files from demo-data-plus)
    P-1002 … P-1012/                     eleven more patients
    _posteingang/                        about 8 arrivals
  LICENSES/                              ZUGFeRD licence (already in the repo), IMAGES.md
  MANIFEST.csv                           path, sha256, kind, workspace, doc_type, generator, seed, licence
  QA.json                                20 questions with the file that answers each
```

| Per matter (48 files, 8 matters) | Count | Made with |
|---|---|---|
| E-mails in threads (`.eml`, with reply headers) | 16 | Python `email` module |
| Letters, PDF with text layer | 6 | `pdf()` |
| Court papers: 2 with text layer, 2 image-only scans | 4 | `pdf()`, `scanned_pdf()` |
| Contracts and annexes, 5 to 12 pages | 3 | `pdf()` |
| Invoices (two matters also get the ZUGFeRD samples) | 4 | `pdf()` |
| File notes and phone notes (`.md`, `.txt`) | 8 | plain text |
| Photographed and faxed pages (`.jpg`, `.png`) | 4 | `page_image()`, `photo()`, `fax()` |
| Cost or damage tables (`.csv`) | 2 | `csv` module |
| Engagement letter, power of attorney | 1 | `pdf()` |

| Per patient (about 13 files, 12 patients) | Count |
|---|---|
| Referrals (image or PDF) | 2 |
| Lab results: 2 PDF, 1 CSV with values and the lab's reference ranges | 3 |
| Discharge and specialist letters, one in fax look | 2 |
| Medication plan | 1 |
| Insurer letters | 2 |
| Consent form scan, appointment note | 2 |
| Imaging report (4 patients also get an image file) | 1 |

Audio is left out today (no speech model), except the two existing recordings if speech returns.

### 7.2 Generator

`scripts/make_firm_corpus.py --seed 20261217 --out corpus [--llm http://127.0.0.1:8081]`, new, with `scripts/corpus_scenarios.py` (eight matter stories and twelve patient stories as data: parties, a dated chain of events, amounts, deadlines).

- **Code decides the facts, the model only writes prose**, the same rule as the product. Every date, amount, name and reference comes from the scenario; templates with several phrasings per block give variety.
- **Reuse** `scripts/make_demo_plus.py` by import: `pdf()`, `scanned_pdf()`, `page_image()`, `photo()`, `fax()`, `T()`, `FOOT`, and `voice()` if speech returns. They write to a module-level `OUT`; set it per workspace folder before each call.
- **Optional model pass** (`--llm`): Qwen3.5-2B writes the body of e-mails and file notes from a list of facts. Code checks that every fact appears word for word and falls back to the template when one is missing. About 150 texts at 2 to 3 seconds each. The corpus is complete without this pass, so missing models cannot block it.
- **Runs in seconds** without the model pass; fully reproducible from the seed.
- **Small to write:** the document templates are shared. One matter is a dictionary of about 25 lines (parties, court, reference, dated events, amounts), one patient about 15. `--matters` and `--per-matter` scale the corpus if the measured ingest speed allows more.
- **Planted on purpose:** the witness named on one page of an image-only scan (exists); a deadline document in the inbox (exists) and a three-week one in the dismissal matter; "Geschäftsführer: Jens Kramer" on a Baufix letterhead and Kramer's own enquiry in `_live/` (conflict check); Baufix GmbH again as a subcontractor in the Kita Sonnenhof matter, so the check finds it in two matters once the archive is in; one IBAN that appears in two matters; OCR noise and typos (fuzzy search); German and English mixed; one deliberately contradictory amount in two documents.
- `QA.json` becomes the search regression set, like `notes/search-bench-2026-12-11`.

### 7.3 How the demo shows volume

1. **Before the demo:** ingest two matters (the hero matter and one more) and the whole practice, about 260 files, with the full pipeline, in the background from about 12:35 (10 to 15 minutes). The hub shows real counts.
2. **Live:** "Read archive" sends the other six matters and the firm inbox, 300 files, through `POST /ingest/path` (its limit is 500 per call). The batch screen shows Received, Searchable and Understood, the throughput line from the time series, and the ledger; the six matters appear in the hub as the agent files them. Searchable should finish in about a minute; Understood keeps climbing behind the rest of the demo, and each new card shows up in the ticker.
3. **The dropped court order** jumps the queue, so the agent's card appears within seconds even while the batch runs.
4. `scripts/demo_reset.sh` puts everything back for the next run.

### 7.4 Images in the patient files

A public X-ray or MRI is a picture of a real, anonymised person. That is compatible with "no personal files of the owner" but not with a strict reading of "everything invented", so the owner decides (D4). Each download needs his yes, with file name, source and size stated.

| Option | Source and licence | Size | Note |
|---|---|---|---|
| **Synthetic phantom** (default) | drawn by script: the Shepp-Logan head phantom (ten ellipses) with blur and noise | none | no download, no real person, always available; labelled "Synthetic phantom" |
| Chest X-rays, 2 files | NIH ChestX-ray14, released by the NIH Clinical Center; "There are no restrictions on the use of the NIH chest x-ray images" [search-result extract of Google's dataset page, page not opened]; to my knowledge NIH asks for a credit and the citation of Wang et al., CVPR 2017 | about 0.5 MB per image (estimate) | distributed as large archives and through a public cloud bucket; whether single files can be fetched was not checked |
| Brain MRI slices, 2 files | OpenNeuro, datasets under CC0 [search result, page not opened] | 5 to 10 MB per volume (estimate) | needs a NIfTI-to-PNG step (one more Python package); skip today unless there is slack |

Rules for any real image: a caption band burned into the picture ("Public sample image · dataset · licence · not a patient of this practice · Demo"), `source: {dataset, licence, url}` on the document, an entry in `corpus/LICENSES/IMAGES.md`, the linked radiology report is invented and marked so, and the model never describes the image.

---

## 8. Deployment: one Docker Compose bundle

The pitch: the firm runs one command on its own server and the data never leaves. The compose file goes into the repo today as `compose.yaml` with `deploy/mongod.conf` and `deploy/mongot.yml`. **[untested: write it, run `docker compose config`, start only the `dev` profile today.]**

```yaml
name: aktenlage

x-llama: &llama
  image: ghcr.io/ggml-org/llama.cpp:server        # GPU builds: server-vulkan (AMD), server-cuda (NVIDIA)
  profiles: [models]
  volumes: ["./models:/models:ro"]
  networks: [inside]
  restart: unless-stopped

services:
  mongodb:                                         # dev and demo: mongod + mongot in one container. Not for production.
    profiles: [dev]
    image: mongodb/mongodb-atlas-local:latest      # 9.0.x, already on this Mac; pin by digest after the event
    pull_policy: never
    hostname: mongodb
    environment:
      DO_NOT_TRACK: "1"                            # no telemetry leaves the machine
    ports: ["127.0.0.1:27018:27017"]
    volumes: ["db:/data/db", "configdb:/data/configdb", "mongot:/data/mongot"]

  mongod:                                          # production: the pairing MongoDB documents for self-hosting
    profiles: [prod]
    image: mongodb/mongodb-community-server:latest # must be 9.0, or 8.3 with mongot 1.80 or later
    command: ["--config", "/etc/mongod.conf", "--replSetMember=mongod:27017"]   # start line as in MongoDB's Docker instructions
    volumes: ["./deploy/mongod.conf:/etc/mongod.conf:ro", "db:/data/db"]
    networks: [inside]
    restart: unless-stopped
  mongot:
    profiles: [prod]
    image: mongodb/mongodb-community-search:latest
    volumes: ["./deploy/mongot.yml:/mongot-community/config.default.yml:ro", "mongot:/data/mongot", "mongot-secrets:/secrets:ro"]
    networks: [inside]
    depends_on: [mongod]
    restart: unless-stopped

  llm-chat:
    <<: *llama
    command: ["-m", "/models/chat.gguf", "--mmproj", "/models/chat-mmproj.gguf", "--jinja", "-ngl", "99", "--host", "0.0.0.0", "--port", "8080"]
  llm-extract:
    <<: *llama
    command: ["-m", "/models/extract.gguf", "--jinja", "-ngl", "99", "--host", "0.0.0.0", "--port", "8081"]
  embed:
    <<: *llama
    command: ["-m", "/models/embed.gguf", "--mmproj", "/models/embed-mmproj.gguf", "--embeddings", "--pooling", "mean", "--host", "0.0.0.0", "--port", "8090"]

  api:
    profiles: [app]
    build: ./papierkram-api                        # python 3.12, uv, poppler-utils, tesseract-ocr-deu, ffmpeg
    environment:
      MONGODB_URI: ${MONGODB_URI:-mongodb://mongod:27017/?replicaSet=rs0}        # the one switch: container, server or Atlas
      PAPIERKRAM_CHAT_URL: http://llm-chat:8080
      PAPIERKRAM_EXTRACT_URL: http://llm-extract:8081
      PAPIERKRAM_EMBED_URL: http://embed:8090
    volumes: ["keys:/keys:ro"]
    networks: [inside]
    restart: unless-stopped
  agent:
    profiles: [app]
    build: ./papierkram-api
    command: ["python", "-m", "papierkram.agent"]
    environment: { MONGODB_URI: "${MONGODB_URI:-mongodb://mongod:27017/?replicaSet=rs0}" }
    networks: [inside]
    restart: unless-stopped
  web:
    profiles: [app]
    build: ./papierkram-web                        # Next.js standalone build
    environment: { BRAIN_URL: "http://api:8787" }
    ports: ["3100:3100"]                           # the only port the office network sees
    networks: [inside, lan]
    restart: unless-stopped

networks:
  inside: { internal: true }                       # no route to the internet: database, models, API and agent cannot call out
  lan: {}
volumes: { db: {}, configdb: {}, mongot: {}, mongot-secrets: {}, keys: {} }
```

`deploy/mongod.conf` and `deploy/mongot.yml` follow MongoDB's Docker instructions [verified]: `replication.replSetName: rs0`; `setParameter` with `mongotHost`, `searchIndexManagementHostAndPort`, `useGrpcForSearch: true`; a user with the `searchCoordinator` role whose password file is mounted into `mongot`. MongoDB's sample is explicitly insecure; a real installation adds access control, a keyfile and TLS.

On the customer's server: `docker compose --profile prod --profile models --profile app up -d`, after a one-time model download with checksums, which is the only step that needs the internet and happens before any file is loaded.

| Part | In today's demo | Why |
|---|---|---|
| MongoDB with Search and Vector Search in a container | **runs** (`--profile dev`) | this is the real thing on screen |
| `internal: true` network, `DO_NOT_TRACK`, loopback binding | **shown** in the file and on the System screen | a setting a judge can read, not a promise |
| API, agent, web in containers | run natively; containers only if built and tested by 13:00 | image builds cost time and memory today |
| Models in containers | **described** | Docker on macOS has no GPU access; on the customer's Linux server with an AMD or NVIDIA card the same file runs them; on this MacBook they run natively with Metal |
| Community Server plus Community Search (`prod`) | **described**; file validated with `docker compose config` | needs user and keyfile bootstrap; not worth the risk today |

Licence note, not legal advice: MongoDB Community and `mongot` are under the SSPL. A firm running them for itself is the normal case. Ask the MongoDB for Startups people today how they see a vendor shipping a compose file that pulls MongoDB's images.

---

## 9. Development database: Atlas Free cluster or the local container

### 9.1 What the Free cluster (formerly M0) can do

| Question | Answer |
|---|---|
| Version | MongoDB 8.0, fixed [verified] |
| Vector Search and Search | Yes, at most **3 indexes in total**, search and vector together [verified]. Section 2.4 uses exactly three. |
| `$rankFusion` | Documented for deployments on 8.0 or later [verified]. Expected to work; confirm with the smoke test. |
| `$scoreFusion` | **No**, needs 8.3 or later [verified]. The local 9.0.9 has it. |
| Change streams | Yes. Filters on database names accept only strings and regular expressions; filters on collection names, which is what we use, are unaffected [verified]. |
| Storage | 0.5 GB for documents plus ordinary indexes [verified]. 560 files with originals in GridFS and 768-d vectors stored as arrays land around 200 to 300 MB (estimate), so it fits with little room. |
| Throughput | 100 operations per second, then throttled [verified]: the 300-file batch would take minutes instead of seconds. |
| Other limits | 500 connections; pipelines up to 50 stages; no disk use in aggregations; 10 GB in and out per 7 days [verified] |
| GridFS, time series, validation, explicit encryption, `$graphLookup`, transactions | Expected to work as on any replica set; not checked today. |

### 9.2 Recommendation

**Build and demo on the local container. Keep the Free cluster, which per the session notes already exists, as a standby.**

- The demo must run on the self-hosted container with Wi-Fi off. Building on it means the demo setup is tested all day; building on Atlas means a cut-over at the worst moment.
- Two targets differ: 8.0 against 9.0.9, Atlas's search service against Search Community (index listings already differ between the 8.3 and 9.0 images [verified]), no `$scoreFusion`, throttling. Every difference is a possible surprise at 13:00.
- A cut-over costs 10 to 30 minutes: re-ingest (20 minutes or more with the model), or `mongodump` and `mongorestore` of about 250 MB plus rebuilding the search indexes and moving the key vault.
- The saving is small: the container needs about 2 to 3 GB (measure with `docker stats`), against 8 GB or more for models. Closing the other Next server and using the 4B chat model frees more.
- Building on Atlas makes the build depend on venue Wi-Fi.
- It still needs a database user, a password and an IP entry, which the owner sets himself, and it departs from the brief's original rule (D2).

What a standby cluster is good for: a second database if Docker fails on stage; proof for MongoDB judges that the same code runs on Atlas; an answer if the organisers expect Atlas.

If the owner prefers to run the demo itself on Atlas: the same code does it, but Wi-Fi has to stay on and "nothing leaves the building" is then told, not shown. For this pitch the container is the stronger demo.

### 9.3 If the owner still wants to build on the Free cluster

1. The cluster exists per the session notes ("buildathon", Frankfurt). The owner creates a user with `readWrite` on `aktenlage` only and an IP entry for his current address, not 0.0.0.0/0; the venue network needs its own entry. He pastes the connection string into `papierkram-api/.env.local`; check first that the file is git-ignored. The agent never types or prints it.
2. Test data only: the generated corpus and the repo's demo folders. Keep public images out or label them.
3. Code stays identical: one `MONGODB_URI`; `ensure_schema()` creates everything on either target; `$scoreFusion` is used only when the server version is at least 8.3; no feature depends on the target.
4. Run `scripts/smoke_mongo.py` against both targets after S0.
5. **Switch to the container by 12:45 at the latest**, by re-ingesting the corpus locally in the background from about 12:15 (simpler and safer than a dump and restore).
6. The System screen and the top bar show the target in words: "Atlas (dev)" or "Self-hosted · 127.0.0.1:27018". Nobody can demo on the wrong one, and with Wi-Fi off only the container answers.

How the demo shows self-hosting in either case: Wi-Fi off; the System screen with host, version and index states; `docker ps` in a terminal if asked; and the line "same code, one connection string, Atlas for everyone who may".

---

## 10. Marketing and the new demo video

After the event, except the recording at 13:50.

- **Positioning document:** a new `POSITIONING.md` from section 1 (statement, four messages, what we do not claim, the competitor frame from the old document), with the old household positioning kept as history.
- **README top:** the one-line pitch, a screenshot of the search screen with the drawer open, the compose command, "test data only".
- **Landing copy:** headline "Know what the files say." Sub-line: "The AI clerk for case files and patient records. Runs on your own server." Three proof lines: stays in the building; finds the page, not the file; flags the deadline with its source.
- **Pitch slides, five:** problem with the €70,000 case; product in one screen; architecture as one MongoDB box with six features; the customer and why now (GA of self-hosted Search, 30 June 2026); what is built and what is next (user accounts and permissions, connectors to beA, DATEV, RA-MICRO and practice systems, packaging for AMD servers, certification).
- **Video, about 75 seconds,** from the rehearsal recording with captions: hook 10 s, batch 12 s, agent and deadline card 15 s, search with the pipeline 15 s, conflict check 12 s, encryption and audit 6 s, close 5 s. The repo has `scripts/record_demo`. Before publishing: rename any party that matches a real brand, re-check the quoted figures, keep "Demo – fiktiv" visible.

---

## Appendix A. Sources checked today

| Fact | Source |
|---|---|
| Event time, flow (talk, MongoDB show and tell, building block, top 6 demos), credits offered; no judging criteria published | luma.com/buildathonberlin |
| `$rankFusion`: 8.0 or later, single collection, selection-only input pipelines, RRF with constant 60, weights, `scoreDetails`, index creation calls | mongodb.com/docs/manual/reference/operator/aggregation/rankFusion |
| `$scoreFusion`: 8.3 or later, normalisation and combination options | mongodb.com/docs/manual/reference/operator/aggregation/scoreFusion |
| Atlas Local image: single-node replica set with `mongot`; tags `latest`/`9.0`/`8.3`/`8.0`/`7.0`; 9.0 uses MongoDB Search Community; telemetry and `DO_NOT_TRACK`; automated embedding needs `VOYAGE_API_KEY`; volumes; health check; 2 GB and 2 cores | hub.docker.com/r/mongodb/mongodb-atlas-local and mongodb.com/docs/atlas/cli/current/atlas-cli-deploy-docker |
| `mongot` only for Linux; pairs with Server 9.0, or 8.3 from 1.80; 8.0 unsupported; 8.2 end of life; `atlas-local` is not a production target; on macOS run both in containers | mongodb.com/docs/search/self-managed/current/deployment/compatibility-requirements |
| Production containers `mongodb-community-server` and `mongodb-community-search`, `mongod.conf` parameters, `searchCoordinator` user, replica set required | mongodb.com/docs/search/self-managed/current/installation/docker |
| Search and Vector Search for Community: public preview with 8.2, generally available 30 June 2026 | mongodb.com/products/updates/now-ga-mongodb-search-and-vector-search-for-community-edition (search-result extract) |
| Time series: no change streams, no field level encryption, no schema validation, no Search, no writes in transactions, limited updates | mongodb.com/docs/manual/core/timeseries/timeseries-limitations |
| Queryable Encryption: Community supports explicit only; needs a replica set; not compatible with MongoDB Search | mongodb.com/docs/manual/core/csfle/reference/compatibility (the page returned the Queryable Encryption table) |
| Vector index: filter field types, similarity functions, HNSW or flat, quantisation | mongodb.com/docs/atlas/atlas-vector-search/vector-search-type |
| Free cluster: MongoDB 8.0, 0.5 GB, 100 operations per second, 500 connections, 50 stages, change-stream filter note | mongodb.com/docs/atlas/reference/free-shared-limitations |
| Free cluster: 3 search or vector indexes in total, 10 on Flex | mongodb.com/docs/search/deployment/feature-compatibility (search-result extract) |
| OpenNeuro data under CC0; NIH chest X-ray images without use restrictions | search-result extracts only (OpenNeuro; Google Cloud Healthcare API page on the NIH Chest X-ray dataset); pages not opened |
| `$listSearchIndexes` output differs between the 8.3 and 9.0 images | hub.docker.com/r/mongodb/mongodb-atlas-local |

Not verified, stated from knowledge: the `numDimensions` ceiling for plain vector fields; `exact: true` on this `mongot` build; synonym-mapping analyzer rules; faceting on `token` fields; explicit field level encryption on Community (the page read showed the Queryable Encryption table); `$rankFusion` on the Free tier in practice; the exact NIH object names; that papierkram.de and "Baufix" are existing brands; the Atlas project and cluster named in the session notes; the fast-lane ingest speed (an estimate from the measured embedding times).

---

## Appendix B. mongosh smoke script [untested]

Written from the documented syntax; Docker was off, so it has not run. Save it outside the repo's source folders and run `mongosh "mongodb://127.0.0.1:27018/?directConnection=true" --file smoke.js`. It uses only the throwaway database `aktenlage_smoke` and drops it at the end. GridFS and encryption need the driver and are covered by `scripts/smoke_mongo.py`.

```js
const d = db.getSiblingDB("aktenlage_smoke"); d.dropDatabase();
print("server", db.version(), "replica set:", db.hello().setName);
const unit = () => { const v = Array.from({ length: 768 }, () => Math.random() - 0.5);
                     const n = Math.hypot(...v); return v.map(x => x / n); };

// time series first, then data
d.createCollection("audit", { timeseries: { timeField: "ts", metaField: "meta", granularity: "seconds" } });
const words = ["Wasserschaden", "Zeugin", "Frist", "Gutachten", "Mietminderung", "Kuendigung"];
d.chunks.insertMany(Array.from({ length: 30 }, (_, i) => ({
  _id: "f" + i + ":p:0", doc_id: "f" + i, workspace_id: i % 2 ? "m_a" : "m_b", modality: "passage",
  title: "Schreiben " + i, text: "Die " + words[i % 6] + " im Verfahren 12 O 345/26 betrifft die Baufix GmbH.",
  refs: ["12 O 345/26"], refs_norm: ["12o34526"], doc_date: "2026-12-0" + (i % 9 + 1), embedding: unit() })));

// checks 3 to 5: indexes, $rankFusion with scoreDetails, the wall
d.chunks.createSearchIndex("vec", "vectorSearch", { fields: [
  { type: "vector", path: "embedding", numDimensions: 768, similarity: "cosine" },
  { type: "filter", path: "workspace_id" }, { type: "filter", path: "modality" } ] });
d.chunks.createSearchIndex("text", { mappings: { dynamic: false, fields: {
  title: { type: "string", analyzer: "lucene.german" }, text: { type: "string", analyzer: "lucene.german" },
  refs: { type: "string", analyzer: "lucene.whitespace" }, workspace_id: { type: "token" } } } });
for (let i = 0; i < 60; i++) {
  const ix = d.chunks.aggregate([{ $listSearchIndexes: {} }]).toArray();
  if (ix.length === 2 && ix.every(x => x.queryable || x.status === "READY")) break;
  sleep(1000);
}
sleep(2000);
const ALLOWED = ["m_a"];
const hits = d.chunks.aggregate([
  { $rankFusion: { input: { pipelines: {
      lexical:  [ { $search: { index: "text", compound: {
                      filter: [ { in: { path: "workspace_id", value: ALLOWED } } ],
                      should: [ { text: { query: "Waserschaden Zeugin", path: ["title", "text"], fuzzy: { maxEdits: 1 } } } ],
                      minimumShouldMatch: 1 } } }, { $limit: 10 } ],
      semantic: [ { $vectorSearch: { index: "vec", path: "embedding", queryVector: unit(), numCandidates: 30, limit: 10,
                      filter: { workspace_id: { $in: ALLOWED }, modality: "passage" } } } ],
      exact:    [ { $match: { refs_norm: "12o34526", workspace_id: { $in: ALLOWED } } },
                  { $sort: { doc_date: -1 } }, { $limit: 5 } ] } },
    combination: { weights: { lexical: 1, semantic: 1, exact: 3 } }, scoreDetails: true } },
  { $addFields: { why: { $meta: "scoreDetails" } } }, { $limit: 5 }, { $project: { embedding: 0 } } ]).toArray();
print("rankFusion hits:", hits.length, "| wall holds:", hits.every(x => x.workspace_id === "m_a"));
printjson(hits[0] && hits[0].why);          // note the real layout of scoreDetails for search.py

// check 6: $scoreFusion (needs 8.3 or later)
try {
  print("scoreFusion hits:", d.chunks.aggregate([ { $scoreFusion: { input: { pipelines: {
      lexical:  [ { $search: { index: "text", text: { query: "Frist", path: "text" } } }, { $limit: 10 } ],
      semantic: [ { $vectorSearch: { index: "vec", path: "embedding", queryVector: unit(), numCandidates: 30, limit: 10 } } ] },
      normalization: "sigmoid" }, combination: { weights: { lexical: 1, semantic: 1 } } } }, { $limit: 3 } ]).toArray().length);
} catch (e) { print("scoreFusion not available:", e.codeName || e.message); }

// check 11: graph traversal over an array field
d.edges.insertMany([
  { _id: "1", nodes: ["e_kramer", "e_baufix"], kind: "officer_of" },
  { _id: "2", nodes: ["m_a", "e_baufix"], kind: "party", role: "opponent", workspace_id: "m_a" },
  { _id: "3", nodes: ["m_a", "f1"], kind: "contains", workspace_id: "m_a" } ]);
d.edges.createIndex({ nodes: 1 });
d.entities.insertOne({ _id: "e_kramer", name: "Jens Kramer" });
printjson(d.entities.aggregate([ { $match: { _id: "e_kramer" } },
  { $graphLookup: { from: "edges", startWith: "$_id", connectFromField: "nodes", connectToField: "nodes", maxDepth: 2,
                    depthField: "hop", as: "trail", restrictSearchWithMatch: { kind: { $in: ["party", "officer_of"] } } } },
  { $project: { "trail.kind": 1, "trail.hop": 1, "trail.nodes": 1 } } ]).toArray());   // expect officer_of at hop 0, party at hop 1

// check 8: the server refuses a plaintext sensitive field
d.createCollection("documents", { validator: { $jsonSchema: { bsonType: "object", required: ["org", "sha256", "status"],
  properties: { sensitive: { bsonType: "object", additionalProperties: { bsonType: "binData" } } } } } });
try { d.documents.insertOne({ org: "o", sha256: "x", status: "ready", sensitive: { iban: "DE00 0000 0000 0000 0000 00" } });
      print("FAIL: plaintext accepted"); }
catch (e) { print("validator refused plaintext, code", e.code); }                       // expect 121

// check 7: change streams, collection level and database level next to a time series collection
const cs = d.documents.watch([{ $match: { "updateDescription.updatedFields.status": "ready" } }], { fullDocument: "updateLookup" });
const dbcs = d.watch([{ $match: { "ns.coll": { $in: ["documents"] } } }]);
d.documents.insertOne({ _id: "f1", org: "o", sha256: "y", status: "processing" });
d.documents.updateOne({ _id: "f1" }, { $set: { status: "ready" } });
let ev = null; for (let i = 0; i < 30 && !ev; i++) { ev = cs.tryNext(); if (!ev) sleep(100); }
let ev2 = null; for (let i = 0; i < 30 && !ev2; i++) { ev2 = dbcs.tryNext(); if (!ev2) sleep(100); }
print("collection stream:", ev ? ev.fullDocument.status : "no event", "| database stream:", ev2 ? ev2.operationType : "no event");

// check 12: time series with window functions; measurements cannot be updated
d.audit.insertMany(Array.from({ length: 40 }, (_, i) => ({ ts: new Date(Date.now() - i * 1500),
  meta: { kind: "ingest" }, action: "indexed", ms: 100 + i })));
printjson(d.audit.aggregate([
  { $group: { _id: { $dateTrunc: { date: "$ts", unit: "second", binSize: 5 } }, files: { $sum: 1 } } },
  { $project: { _id: 0, t: "$_id", files: 1 } },
  { $densify: { field: "t", range: { step: 5, unit: "second", bounds: "full" } } },
  { $set: { files: { $ifNull: ["$files", 0] } } },
  { $setWindowFields: { sortBy: { t: 1 }, output: { total: { $sum: "$files", window: { documents: ["unbounded", "current"] } } } } },
  { $sort: { t: -1 } }, { $limit: 3 } ]).toArray());
try { d.audit.updateMany({ action: "indexed" }, { $set: { ms: 0 } }); print("FAIL: measurement update accepted"); }
catch (e) { print("time series refused the update:", e.codeName || e.message); }

d.dropDatabase();
```

What to write down from the output: the server version and replica-set name; how long the two indexes took; the real layout of `scoreDetails`; whether `in` on the token field and `exact`-style `$match` pipelines were accepted inside `$rankFusion`; whether `$scoreFusion` ran.
