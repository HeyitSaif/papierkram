# Papierkram brand

Visual sheet: open [index.html](index.html) in a browser. Values match [../TOKENS.md](../TOKENS.md), which stays the source for UI tokens.

## The idea

Paperwork, folded into something that flies away on its own. A **folded-paper bird** carries a **red seal**: the
stamp that says *received, handled, kept here*. Paper, ink and one red mark. Nothing else is red.

## Logo

| File | Use |
|---|---|
| `logo/bird.svg` | The mark. Default everywhere: paper fills, ink lines, red seal |
| `logo/bird-ink.svg` | One colour (print, fax, stamps, embossing). The seal turns ink |
| `logo/bird-white.svg` | On ink or photos. White lines, red seal stays |
| `logo/lockup.svg` | Bird + "Papierkram" wordmark, for headers, slides, the README |
| `logo/lockup-white.svg` | The same on dark grounds |
| `logo/png/` | 512 px renders of all of the above |

- **Wordmark:** "Papierkram" in IBM Plex Serif 600 (New York or Georgia as fallback), tracking −0.4, always one word,
  capital P. The lockup SVGs use live text: export to outlines before sending them to print.
- **Clear space:** the height of the bird's wing tip to beak on every side (about half the bird's height).
- **Minimum size:** mark 16 px (use `icon/favicon.svg`, which has thicker lines), lockup 120 px wide.
- **Don't:** recolour the lines, move or drop the seal (except in one-colour use), add gradients or glow to the mark,
  put it in a circle, rotate it, or set the wordmark in another face.

## App icon

| File | Use |
|---|---|
| `icon/app-icon.svg` | Master, 1024 × 1024 on the macOS grid (824 px squircle, 100 px margin): paper sheet with the squared Karo grid, bird in the middle |
| `icon/Papierkram.icns` | macOS app icon, 16–1024 px |
| `icon/Papierkram.ico` | Windows, 16–256 px |
| `icon/png/icon-{16…1024}.png` | All sizes as PNG |
| `icon/png/apple-touch-icon-180.png` | iOS home screen, web app |
| `icon/favicon.svg`, `icon/png/favicon-{16,32}.png` | Browser tab: bird only, thicker lines, bigger seal |

Already wired in: the web app uses `papierkram-web/app/icon.svg` and `apple-icon.png`; the bird app uses
`papierkram-overlay/assets/icon.{png,icns,ico}` for its windows and the Dock.

## Colour

| Name | Hex | Role |
|---|---|---|
| Ink | `#1A1714` | Lines, text, primary buttons |
| Ink 2 | `#4A433C` | Secondary text |
| Ink 3 | `#6B6258` | Labels, meta; the lightest text allowed |
| Sheet | `#FFFDF8` | Cards, the bird's body |
| Paper | `#F7F4EE` | Panels, the bird's wing |
| Dock paper | `#FBF9F4` | The docked bird tab and its panels |
| Desk | `#F3EFE6` | Dashboard ground (cream) |
| Sunken | `#E9E2D5` | Chips, the bird's back wing |
| Karo | `#E4DCCD` | The squared-paper grid lines |
| Stamp | `#ED1C24` | The seal, local dot, playhead. Marks only, never text |
| Stamp ink | `#C4161C` | Red text: EINGEGANGEN stamp, "needs you" |
| Wash | `#FBE4E1` | Ground behind a deadline or a gap |
| Action blue | `#0071E3` | Dashboard links, chips and section heads (chosen 11 Dec) |

Glass: the floating bird and the dashboard window use light, see-through paper (white at 84 % with a blur) so the
desktop shows through a little. Text always stays on a near-opaque ground.

## Type

| Role | Face |
|---|---|
| Paper: titles, the wordmark, big numbers | IBM Plex Serif 600 (macOS: New York) |
| App: chat, buttons, body | IBM Plex Sans (the bird and dashboard use the system font: SF Pro on Mac) |
| Record: dates, paths, file ids, source chips, the stamp | IBM Plex Mono / SF Mono |

## The stamp

`EINGEGANGEN` in mono 600, uppercase, tracking .14em, stamp-ink, 1.5 px stamp-ink border, 4 px radius, rotated −8°, multiply blend at 92 %. It lands with a quick spring from 1.6× scale.
It appears once per filed document. It is the brand's only moment of noise.

## Voice

- Say where things happen: **"on this Mac"**, "in your Papierkram folder". Never "the cloud", never "AI magic".
- Say what is missing, plainly: "not in your files · needs you", "type this one yourself".
- Name the source: every value and every answer points at the letter it came from.
- Short, calm, a little dry. German nouns stay German (Finanzamt, Nebenkosten, Fristverlängerung).
- No emoji. No exclamation marks.

## Mascot

The bird is also the app: it lives on the screen edge, flaps while it reads, hops when something is filed and blinks
now and then. Motion is small and quick (150–300 ms); it never bounces for attention.
