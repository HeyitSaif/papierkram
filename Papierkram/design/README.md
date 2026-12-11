# design/

Canvas (Claude Design): https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL

Every screen uses the same shell: the ink top bar, chat on the left (40 %) and the canvas on the right (60 %) on squared Karo paper. The canvas header holds the back/forward arrows, the breadcrumb and the Grid/List toggle. The tokens and component specs are in [TOKENS.md](TOKENS.md).

Screens:

1. [Home: the brain at a glance](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Main): folders as binder spines with counts, due-soon deadlines, recently filed files, an empty chat with suggestions, and the "runs on this laptop" status.
2. [Ingest: a letter is read, stamped and filed](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Ingest): the dropped Finanzamt photo gets an EINGEGANGEN stamp while the card fills in live (12 of 20 facts). It is filed to brain/tax/2026-12.
3. [Many hits: "bring me my food menus"](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Hits): a grid of 5 menus. Each card shows why it matched, and the Grid/List toggle is visible.
4. [One hit: the tax letter, deadline marked](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Letter): the letter viewer with the deadline sentence highlighted, and the facts drawer open (20 of 20).
5. [One hit: the voice memo plays from 0:42](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Audio): the player with its waveform and red playhead at 0:42, and the matching transcript line highlighted.
6. [Generated view: compare, deadlines, stats](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-Generated): built from the block catalogue. Stats, a compare table (vegan under 12 €) and a deadline timeline, with a source chip on every value.
7. [Design system: tokens and parts](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-System): colours with contrast, type, spacing, radii, shadows, controls, chips, the shell parts, file parts, and all 9 canvas blocks at small size.
8. [Component: TopBar](https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL#artboard-TopBar): the shared top bar that screens 1–7 import. Its props are `files` and `busy`.

The canvas source files are in `canvas-source/`. They are copies; the canvas is the record. All names, numbers and letters on the screens are invented example data.
