# Try Papierkram v1 (for teammates)

The bird and the dashboard run on your laptop. The brain and the models run on Saif's laptop, behind
`https://heyitsaif.ngrok.io`. It holds **demo files only**: never drop real personal documents on the bird.

Needs: Node 20 or newer, git. Mac (macOS 15) gets everything; Windows gets everything except typing into other apps.

## Start (3 steps)

```bash
git switch frontend && git pull
cd papierkram-overlay
npm run try
```

The first run installs the web app and downloads Electron (a few minutes). Then the bird appears in the corner of your
screen and the dashboard runs at http://127.0.0.1:3000/dashboard. Ctrl+C in the terminal quits both.

If it says the brain doesn't answer: Saif's laptop is asleep or the tunnel is closed, ask him. Without the brain you can
still try the bird on made-up data: `npm run mock`.

**Mac, for "Fill" (optional):** System Settings → Privacy & Security → turn on **Accessibility** and **Screen Recording**
for your terminal app (Terminal or iTerm) and for **Electron**, then restart `npm run try`.

## What to try

| Do this | You should see |
|---|---|
| Hover the bird | A glass pill: Ask, Fill, What's due, Dashboard |
| Drag the bird to a screen edge | It snaps flush and turns into a black tab. Drag it off to make it glass again |
| Click the bird (or ⌥Space, Ctrl+Shift+Space on Windows), ask "What does the Finanzamt want from me?" | Answer in ~10 s, with the letter it used |
| "Bring me my food menus" | Three menus with thumbnails; click one to open it |
| What's due (calendar icon) | Deadlines from the letters, red when close |
| Drop a file from `demo-data/` on the bird | "Filing it for you", then the EINGEGANGEN stamp |
| Drop `papierkram-overlay/fixtures/2026-12-11_antrag_fristverlaengerung_formular.pdf` on the bird | The form fills itself from the letters, a source under every value, gaps in red. "Save filled PDF" writes `…_filled.pdf` next to it |
| Mac: open any web form, click into a field, then the bird's Fill icon → "my tax number" → "Put it in Safari" | The value is typed into the field |
| Mac: "Fill the whole form" | A plan of every field with its source; nothing is typed until you click |
| Eye icon in the ask box, then "what is this?" | Files that match what's on your screen |
| Dashboard icon | Chat on the left; files, what needs review and this week's deadlines on the right |

**Privacy while testing:** "Fill the whole form" and the eye icon send a screenshot of your screen to Saif's laptop
(the bird says so). Use them only on demo pages. In the product everything stays on one machine.

## Something broke?

Tell Matteo what you did, what you expected and what you saw. A screenshot of the bird helps.
