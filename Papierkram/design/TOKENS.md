# Papierkram design tokens

Own look, v1, 11 Dec 2026. The canvas board **7 · Design system** shows every value below:
https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-System

**Paper, ink and one red stamp.** There are four rules for choosing a face and a colour:

| What the text or mark is | Use |
|---|---|
| The paper: document titles, page titles, big numbers | **Serif** (IBM Plex Serif 600) |
| The app: chat, buttons, body text | **Sans** (IBM Plex Sans 400–600) |
| The record: dates, paths, ids, tool calls, source chips | **Mono** (IBM Plex Mono) |
| Something that needs you: deadlines, now-playing, the local seal, the received stamp | **Red** (nothing else is red) |

Avoid gradient washes, emoji, glassmorphism and left-border accent cards. The primary button is ink, not red.

## Fonts (Google Fonts)

```html
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Serif:wght@500;600&display=swap" rel="stylesheet">
```

The three families are "IBM Plex Sans", "IBM Plex Serif" and "IBM Plex Mono". Load the `latin-ext` subset, which Google serves by default, so Turkish menu text (İ, ı, Ç) and the German umlauts (Ä Ö Ü ß) stay in the same face.

## CSS custom properties

```css
:root {
  /* colour: paper */
  --pk-desk:        #EFEAE0; /* canvas ground (with the Karo grid) */
  --pk-paper:       #F7F4EE; /* chat column, headers, toolbars */
  --pk-sheet:       #FFFDF8; /* cards, documents, inputs */
  --pk-sunken:      #E9E2D5; /* chips, toggle track, file-kind boxes */
  --pk-kraft:       #D8CCB6; /* photo ground, binder spines */
  --pk-kraft-2:     #C9BBA2; /* darker kraft: photo backdrops, binder edge */
  --pk-karo:        #E4DCCD; /* the 24px squared-paper lines */
  /* colour: lines */
  --pk-rule:        #DDD5C7; /* hairlines, card borders */
  --pk-rule-strong: #BDB3A2; /* inputs, buttons, source chips, unplayed waveform */
  --pk-hole:        #A59A87; /* binder ring hole */
  /* colour: ink */
  --pk-ink:         #1A1714; /* text, primary button, top bar, user bubble */
  --pk-ink-2:       #4A433C; /* secondary text */
  --pk-ink-3:       #6B6258; /* meta and labels; the lightest text colour allowed */
  --pk-mute:        #9C9282; /* disabled icons only, never text */
  --pk-on-ink-2:    #B8AE9F; /* secondary text on the ink top bar */
  /* colour: the stamp */
  --pk-stamp:       #ED1C24; /* marks only: local dot, playhead, red sticker, logo seal. Never text. */
  --pk-stamp-ink:   #C4161C; /* red text; red fill under white text */
  --pk-wash:        #FBE4E1; /* "needs you" ground: deadline sentence, now-playing line */

  /* type */
  --pk-font-serif: 'IBM Plex Serif', Georgia, 'Times New Roman', serif;
  --pk-font-sans:  'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
  --pk-font-mono:  'IBM Plex Mono', ui-monospace, Menlo, Consolas, monospace;

  --pk-type-display:     600 40px/48px var(--pk-font-serif); /* letter-spacing -0.015em */
  --pk-type-title-l:     600 28px/36px var(--pk-font-serif); /* letter-spacing -0.01em; canvas h1, stat value */
  --pk-type-title-m:     600 20px/28px var(--pk-font-serif); /* viewer title, drawer title */
  --pk-type-title-s:     600 17px/24px var(--pk-font-serif); /* file card title (15/20 in rows) */
  --pk-type-body:        400 15px/24px var(--pk-font-sans);  /* chat answers, paragraphs */
  --pk-type-body-strong: 500 15px/22px var(--pk-font-sans);  /* row titles, deadlines */
  --pk-type-panel:       600 15px/20px var(--pk-font-sans);  /* panel and column heads */
  --pk-type-ui:          500 14px/20px var(--pk-font-sans);  /* buttons (toggles 13/20) */
  --pk-type-small:       400 13px/20px var(--pk-font-sans);  /* secondary lines, chips */
  --pk-type-meta:        400 12px/16px var(--pk-font-mono);  /* dates, paths, ids, tool calls */
  --pk-type-label:       600 11px/16px var(--pk-font-mono);  /* + letter-spacing .08em, uppercase */
  --pk-type-stamp:       600 13px/18px var(--pk-font-mono);  /* + letter-spacing .14em, uppercase, stamp-ink */

  /* spacing: a 4/8 scale */
  --pk-space-1: 4px;
  --pk-space-2: 8px;
  --pk-space-3: 12px;
  --pk-space-4: 16px;
  --pk-space-5: 24px;
  --pk-space-6: 32px;
  --pk-space-7: 48px;
  --pk-space-8: 64px;

  /* radii */
  --pk-radius-xs: 2px;  /* bars inside thumbnails, letter highlight */
  --pk-radius-s:  4px;  /* chips, tool chips, calendar leaf, stamps */
  --pk-radius-m:  8px;  /* cards, buttons, inputs, panels */
  --pk-radius-l:  12px; /* composer, viewer, facts drawer, ingest card */

  /* shadows (ink-tinted, never grey) */
  --pk-shadow-1: 0 1px 0 rgba(26,23,20,.04), 0 1px 3px rgba(26,23,20,.08);           /* resting cards */
  --pk-shadow-2: 0 1px 2px rgba(26,23,20,.06), 0 10px 28px -14px rgba(26,23,20,.30); /* viewer, drawer */
  --pk-shadow-3: 0 2px 4px rgba(26,23,20,.08), 0 18px 40px -18px rgba(26,23,20,.38); /* the document sheet */

  /* layout */
  --pk-topbar-h: 48px;
  --pk-header-h: 64px;  /* chat head and canvas head */
  --pk-target:   44px;  /* minimum touch target */
  --pk-motion:   150ms ease-out;
}

/* the canvas desk */
.pk-karo {
  background-color: var(--pk-desk);
  background-image: linear-gradient(var(--pk-karo) 1px, transparent 1px),
                    linear-gradient(90deg, var(--pk-karo) 1px, transparent 1px);
  background-size: 24px 24px;
}
:focus-visible { outline: 2px solid var(--pk-ink); outline-offset: 2px; }
input::placeholder { color: var(--pk-ink-3); opacity: 1; }
```

### Contrast (WCAG 2)

- **Body text:** ink on any paper ≥ 13:1. ink-2 ≥ 6.1:1 on every ground.
- **ink-3:** 5.9 on sheet, 5.5 on paper, 5.0 on desk, 4.6 on sunken, 4.9 on wash.
- **stamp-ink:** 5.9 on sheet, 5.0 on wash. White on stamp-ink is 6.0.
- **Top bar:** on-ink-2 on ink is 8.2; paper on ink is 16.3.
- **stamp #ED1C24:** only 4.3 on sheet and 4.1 on ink, so it is used for marks (≥ 3:1), never for text.
- **Borders only, never text:** rule-strong (2.0 on sheet) and mute.

## Components

**App shell (every screen, same markup)**
- Top bar 48px.
- Below it, a `flex-wrap` row:
  - Chat `<section aria-label="Chat">`: `flex: 2 1 380px`, paper, 1px rule on the right.
  - Canvas `<section aria-label="Canvas">`: `flex: 3 1 560px`, Karo desk.
  - At 1440 this gives chat 580 and canvas 860. On a narrow screen they stack.
- Canvas body: padding 24, gap 24.

**TopBar** (`TopBar.dc.html`, imported by every screen)
- Ink, min-height 48, padding 0 20, wraps.
- Left: logo (sheet with a folded corner, a red seal dot) plus "Papierkram" in serif 600 19px.
- Right: `<ul aria-label="Running on this laptop">` in meta mono, on-ink-2, with values in paper:
  - optional `reading 1 file` with a spinner;
  - seal badge (1px ink-2 border, red 8px dot, `LOCAL ONLY · WI-FI OFF` in label style);
  - model · tok/s, embedder, speech model, RAM, `0 B sent`, file count.
- Props: `files` (text), `busy` (boolean).

**Chat head**
- 64px high, padding 0 12 0 24, rule below.
- "Chat" in the panel style, the date in meta, and a ghost "New chat" button.

**Thread**
- padding 24, gap 20.
- **User bubble:**
  - ink fill, paper text, sans 15/22, padding 10 14;
  - radius 12 12 4 12;
  - right-aligned, max 80% wide.
- **Assistant turn:** no bubble. Order: tool-call chips, then a short answer in body, then a row of source chips. Every number in an answer has a source chip.

**Composer**
- Sits in a strip with a rule on top, padding 12 24 16.
- Box: sheet, 1px rule-strong, radius 12, shadow-1, min-height 56, padding 5.
- Contents:
  - attach icon button;
  - visually hidden `<label for="ask">`;
  - `<input>` 15/24;
  - mic icon button;
  - Send (44×44, ink fill, radius 8).
- Hint underneath, in meta ink-3 with a shield icon: "Drop files anywhere on this side. Read and filed on this laptop."

**Tool-call chip**
- min-height 28, padding 5 10, sheet, 1px rule, radius 4, meta mono ink-2, wraps.
- Icon, then the tool name in 600 ink, then the arguments, then "→ result", then the time.
- Ends in a check (done) or a spinner (running).
- The expanded ingest card adds an ordered step list: check / spinner / ring, with the time right-aligned.

**Source chip**
- A 44px-tall `<a>` (the touch target) around a 28px visual chip.
- Chip: sheet, 1px rule-strong, radius 4, padding 0 10 0 8.
- Contents: kind icon 14 in ink-3, then a label (sans 500 13, or mono 500 12 for file names and paths), then a location in mono ink-3 (`p. 1`, `0:42`, `+2`).
- Clicking it opens the file at that page or second.

**Buttons**
- All: min-height 44, padding 0 14, radius 8, sans 500 14, icon 18, gap 8.
- **Primary:** ink fill, paper text.
- **Secondary:** sheet fill, 1px rule-strong border, ink text.
- **Ghost:** transparent, ink-2 text.
- **Icon button:** 44×44, transparent, ink-2, icon 20, `aria-label` always; disabled uses mute and the `disabled` attribute.
- **Suggestion:** full-width secondary button with an ink-3 icon, text left-aligned.

**Canvas header**
- 64px high, paper, rule below, wraps.
- Contents in order:
  - Back and Forward icon buttons (history of canvas states);
  - breadcrumb `<nav>` (folder icon, then mono 13 ink-2 links separated by `/`, then the current item in sans 600 14 with `aria-current="page"`);
  - meta (e.g. `5 files · 38 ms`);
  - Grid/List toggle.
- **Grid/List toggle:** sunken track, radius 8, padding 2. Two 44px buttons with `aria-pressed`; the pressed one is sheet with a 1px shadow. Neither is pressed while one file or a generated view is open.

**Chips**
- **Category:** 24 high, sunken, mono 500 12, ink-2, folder icon.
- **Why-badge** (why it matched: `image match`, `word: Speisekarte`, `meaning: menu`): 24 high, 1px rule-strong outline, sans 12.
- **Urgency:** 24 high, mono 600 12, three levels:
  - low: sunken / ink-2;
  - high: wash / stamp-ink;
  - overdue: stamp-ink / white.

**File card**
- A whole-card `<a>`: sheet, 1px rule, radius 8, shadow-1.
- 4:3 thumbnail on kraft: a tilted typographic sheet, plus a mono kind badge (JPG, PDF, PNG).
- Body: padding 12 14 14, gap 6, holding:
  - title (title-s, one line, ellipsis);
  - meta (mono);
  - chips (category + why-badge).
- Grid: `repeat(auto-fit, minmax(min(240px,100%),1fr))`, gap 16.

**File row (List view)**
- 56 high: kind box 32 (sunken, radius 4), then title (serif 600 15/20) over meta, then a chevron.

**Deadline row**
- Calendar leaf: 44 wide, 1px rule-strong, radius 4, an ink-2 band with the month in mono caps, the day in serif 18.
- Title (body-strong), then a source chip, then an urgency chip on the right.

**Binder spine** (a category folder on Home)
- 64×216 kraft, radius 6 6 0 0.
- Contents: a sheet label with the name in vertical serif 16, the count in mono 600 15, and a ring hole.
- A red 10px sticker means something inside is due soon.
- The binders stand on a 6px rule-strong shelf line.

**Fact ticks**
- 20 bars of 5×16, gap 3: ink when answered, rule-strong when pending.
- Shown with "12 / 20" while the 20 questions are being answered.

**Facts drawer**
- 340 wide, sheet, radius 12, shadow-2, full canvas height, scrolls inside.
- Head: title-m "Facts", a close button, and ticks with "20 of 20 answered".
- A wash "Needs you" callout comes first: deadlines and money, each with a source chip.
- Then an "All facts" `<table>` (label column 34%, rows ruled), then "Questions this file answers" as buttons.

**Letter viewer**
- Head: kind box, title-m, file name in mono.
- Toolbar in one bar: page prev/next, zoom −/+, a Text toggle (`aria-pressed`), Show in Finder.
- The page is a DIN-5008 sheet (sheet, shadow-3, aspect 1:1.414, `lang="de"`).
- The deadline sentence sits on wash with a `FRIST · DEADLINE` label in stamp-ink; the date is stamp-ink with a 2px underline.

**Audio viewer**
- 56px ink Pause button.
- 72px waveform: played bars ink, rest rule-strong. The matching segment sits on wash. The playhead is a 2px stamp line with a dot.
- Time in mono with the current time in stamp-ink.
- −10 s / +10 s / 1× buttons, and a wash badge `PLAYING FROM 0:42 · THE MATCHING SECOND`.
- Transcript: each line is a 44px `<button>` (time in mono ink-3, then text). The current line is wash, its time in stamp-ink 600, and the matched words get `<mark>` with a stamp-ink underline.

**Stamps** (only on the ingest moment and the offline seal)
- **Big stamp:** stamp-ink 3px border with an inner sheet gap and a 1px inner rule, radius 6, rotated −6 to −9°, `mix-blend-mode: multiply`. Three lines: `EINGEGANGEN` / date / `PAPIERKRAM`.
- **Small stamp:** 2px border, label style, −4°.

**Generated blocks** (`render_canvas` whitelist, one look each)
- **file_grid:** the card grid.
- **file_list:** file rows.
- **viewer:** letter or audio viewer.
- **timeline:** a horizontal axis on rule-strong.
  - Markers: red with a sheet ring when high, hollow ink-2 when low.
  - Labels: 44px chip-style `<a>`s, alternating above and below the axis.
  - "today" sits at the left.
- **table** and **compare:** a plain `<table>` with a paper header row in label style, 44px rows, numbers right-aligned in mono, and a source column of mono file-name chips. Wide tables sit in an `overflow-x: auto` box.
- **facts:** the facts table.
- **stat:** a card (small label, a title-l value, a sub line, a source chip).
- **markdown:** sans 13/20 with serif heads, plus a source chip row.
- **Invalid block:** a dashed rule-strong note: "Could not draw this part (unknown block “…”)".

**Motion**
- 150ms ease-out for hover, press, drawer and view changes.
- The spinner is the only loop.
- Honour `prefers-reduced-motion`.

**Accessibility**
- Real `<button>` / `<a>` / `<input>` + `<label>`.
- Icon buttons carry `aria-label`.
- Decorative SVG is `aria-hidden`.
- Every target is at least 44px.
- Focus: 2px ink outline, offset 2.
- Text never goes lighter than ink-3.
