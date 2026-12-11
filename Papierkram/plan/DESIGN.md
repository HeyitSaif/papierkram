# Design

**Update when:** the look, the layout, a screen, a viewer, a canvas block or a canvas rule changes.
**Last verified:** 2026-12-11 11:45, against the design board and the running app.

**Sources of truth, in this order:**
1. [`../design/TOKENS.md`](../design/TOKENS.md): colours, type, spacing, radii, shadows, component specs. The CSS is already in `papierkram-web/styles/tokens.css`.
2. The design board (Claude Design, 8 screens): https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL. Source copies: [`../design/canvas-source/`](../design/canvas-source/).
3. This page: how the screens behave and what is built versus still to build.

## 1. The idea in one line

**A desk of paper, with one red stamp.** Warm paper and ink, squared "Karo" paper behind the canvas, IBM Plex Serif for titles, Sans for text and Mono for numbers and ids. Red (`#ED1C24`) appears only where something needs you: a deadline, the playhead, the "local" seal, the EINGEGANGEN stamp. Primary buttons are ink, never red.

| Token | Value | Use |
|---|---|---|
| `--pk-desk` / `--pk-paper` / `--pk-sheet` | #EFEAE0 / #F7F4EE / #FFFDF8 | page, panels, cards |
| `--pk-ink` / `--pk-ink-2` / `--pk-ink-3` | #1A1714 / #4A433C / #6B6258 | text, secondary, muted |
| `--pk-rule` | #DDD5C7 | borders |
| `--pk-stamp` / `--pk-stamp-ink` / `--pk-wash` | #ED1C24 / #C4161C / #FBE4E1 | urgent, red text on paper, red background |
| Fonts | IBM Plex Serif / Sans / Mono | built in with `next/font` (works with the Wi-Fi off) |
| Spacing | 4 / 8 steps | — |
| Radii | 2 / 4 / 8 / 12 | chips / inputs / cards / panels |

## 2. Layout (every screen)

```
┌─ ink top bar: Papierkram · ● local · 11 files · models up ─────────────────────────────────────────────┐
│ CHAT  40 % (min 380 px)                  ║ CANVAS  60 %   (Karo paper)                                  │
│  assistant-ui thread                     ║  ◀ ▶  brain › food › 2026-12                  [ Grid | List ] │
│  · user bubbles; assistant: chips,       ║                                                              │
│    short answer, source chips            ║   home | results grid/list | viewer | folder | timeline |    │
│  · tool chips: "searched 'menus' · 3"    ║   generated view                                             │
│  · composer: text, attach (📎), send     ║                                              facts drawer ▸ │
│  · drop a file anywhere on the chat      ║                                                              │
└──────────────────────────────────────────╨──────────────────────────────────────────────────────────────┘
```

- Resizable split (`react-resizable-panels`); the handle darkens on hover.
- **The canvas follows tool results, never the model's words.** The chat answer stays short ("Found 3 menus, shown on the right.").
- Clicking a card opens it locally without asking the model.
- Back/forward walks the canvas history.

## 3. The eight screens on the board, and their state in the app

| # | Screen (board link) | What it shows | In the app now | Still to build (owner D unless noted) |
|---|---|---|---|---|
| 1 | [Home](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Main) | Folders as **binder spines** with counts, due-soon deadlines, recently filed, empty chat with suggestions, "runs on this laptop" | Recent files grid + suggestions | Binder spines, due-soon strip, status card |
| 2 | [Ingest](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Ingest) | Dropped letter gets an **EINGEGANGEN stamp**, card fills in live ("12 of 20 facts"), filed to `brain/tax/2026-12` | Toast "reading…" → done; card appears | Stamp, live facts counter, "filed to" line; fix the stuck "uploading" text |
| 3 | [Many hits](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Hits) | Grid of menus, why-badge on each card, Grid/List toggle | Works (grid, list, why-badges) | Badge wording ("word: Speisekarte", "meaning: menu") |
| 4 | [Letter](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Letter) | Letter viewer with the **deadline sentence highlighted**, facts drawer 20/20 | Image viewer + facts drawer | Highlight, paper-sheet frame, facts drawer restyle (QA: hard to read) |
| 5 | [Audio](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Audio) | Waveform, red playhead at the hit, transcript line highlighted | Player starts at the hit second, transcript list | Waveform styling and red playhead |
| 6 | [Generated](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Generated) | Stats, compare table (vegan under 12 €), deadline timeline, **source chip on every value** | Compare and timeline render (tested 11 Dec) | Source chips everywhere, stat cards |
| 7 | [System](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-System) | Tokens, controls, chips, shell parts, all 9 blocks small | Tokens in `tokens.css` | — (reference sheet) |
| 8 | [TopBar](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-TopBar) | Ink bar, serif name, mono meta, red "local" dot; props `files`, `busy` | Built (`top-bar.tsx`) | RAM and tok/s from `/stats` |

Also missing everywhere: favicon (404). PDFs show Chrome's own toolbar: hide it with `#toolbar=0` or render page images.

## 4. Canvas modes (from the tool result, deterministic)

| Tool result | Canvas |
|---|---|
| `search_files` → `many` | Grid (images, menus) or List (letters, audio); toggle |
| `search_files` → `single`, or `open_file` | The file's viewer + facts drawer open |
| `search_files` → `none` | Empty state with 3 suggested searches |
| `browse_folder` | Folder view with breadcrumb |
| `get_deadlines` | Timeline |
| `render_canvas` | Generated view (§6) |
| `read_files` | 1 file → its viewer; several → those files; a compare table when the question says compare |
| On submit (before the model answers) | Speculative `/search` result, replaced when the tool result arrives (skipped for "explain / what does this mean / what's going on" questions) |
| While the model works | **Progress card** bottom-right of the canvas: "Working on it", live timer, the question, one row per step (Understanding → Searching your files for "…" → Found 1 clear match: title → Reading … → Writing the answer) with spinner/check; an ink bar slides along its bottom; fades 1.5 s after the end. Plus one working line under the chat messages. Code: `lib/activity-store.ts`, `components/progress.tsx`; tool chips report the steps |
| A file is open | **Ask this file** bar under the viewer header: Explain this file / What do I have to do? / Connect related files (sends the question to the chat) |

Code: `lib/canvas-store.ts` (views, history), `components/chat/tool-ui.tsx` (result → view), `components/canvas/views.tsx`.

## 5. Viewers (`components/canvas/viewers/`)

| Kind | Viewer | Must have |
|---|---|---|
| image | Zoom/pan, OCR text toggle | Blur when `sensitivity = sensitive`, click to reveal |
| pdf | `<iframe src="…/file#page=N">` | Jump to `hit.page`; hide Chrome toolbar |
| audio | `<audio>` + waveform (wavesurfer.js) + transcript | Start at `hit.start_s`, highlight that line, click a line to seek |
| text / md / email | Rendered markdown, query words highlighted | Sender and date header |
| other | Icon, size, path | — |

**Facts drawer** (all kinds, `facts-drawer.tsx`): the 20 verticals as a compact table. Deadlines and money first, ids in mono. "Questions this file answers" are chips that send the question to the chat.

## 6. Generative canvas (`render_canvas`)

The model never writes HTML. It sends JSON blocks from a fixed list, checked with zod (`lib/blocks.ts`) and drawn by `generated-view.tsx`. An invalid block is replaced by a dashed note: "Could not draw this part".

```ts
type Canvas = { title: string; layout?: "stack" | "two-col"; blocks: Block[] }   // max 8
type Block =
  | { type: "file_grid"; ids: string[]; columns?: 2 | 3 | 4 }
  | { type: "file_list"; ids: string[] }
  | { type: "viewer";    id: string; start_s?: number; page?: number }
  | { type: "timeline";  events: { date: string; label: string; id?: string; urgency?: "low" | "high" | "overdue" }[] }
  | { type: "table";     columns: string[]; rows: (string | number)[][]; source_ids?: string[] }
  | { type: "compare";   ids: string[]; fields: string[] }           // cells filled from stored verticals
  | { type: "facts";     id: string; keys?: string[] }
  | { type: "stat";      label: string; value: string; sub?: string; source_ids?: string[] }
  | { type: "markdown";  text: string }                               // ≤ 600 chars
```

Rules that keep a 4B model honest:
1. The model passes **ids only**; the canvas fetches titles, thumbs and values itself.
2. **Every id is checked** before drawing. Unknown ids are refused with "call search_files first" (fix from 11 Dec: the model had invented `f_abc123`).
3. After drawing, the model gets the **stored values** of the compared fields and must answer from them, naming the file.
4. 80 % of views come from `search_files` / `open_file` / `get_deadlines` with no `render_canvas` at all.

## 7. Rules for anyone touching the UI

- Use the tokens (`var(--pk-…)` or the Tailwind aliases in `tokens.css`); no new colours, no new fonts.
- Red only for urgent things. Never red for a primary action.
- Every number on screen has a source chip that opens its file.
- Motion: canvas swap 150 ms fade; nothing bounces.
- Touch targets 44 px; icon buttons have an `aria-label`.
- Check the Wi-Fi-off build: no runtime font or CDN links (`grep -r googleapis .next` must be empty).
- Change a screen on the board first if it is a new screen; small fixes go straight to code.
