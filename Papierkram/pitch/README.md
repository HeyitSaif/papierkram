# Papierkram pitch package (LOCAL HACK, 11 Dec 2026)

| What | File |
|---|---|
| Final pitch video, 1:40, problem → product → how it works → technologies (ElevenLabs voice) | `pitch-video/papierkram_pitch.mp4` (not in git; in the submission zip as `videos/papierkram_pitch_100s.mp4`) |
| 40-second product demo, QuickBilling style (ElevenLabs voice) | `demo/papierkram_demo.mp4` |
| 2-minute story video (slides + app clips, macOS voice) | `video/papierkram_2min.mp4` |
| Pitch deck, 10 slides | `deck/Papierkram_pitch.pdf` (source `deck/index.html`, previews `deck/slide-*.png`) |
| Final script: run order, opener, close, slide lines, judge answers | `FINAL_SCRIPT.md` |
| Lines to say over the 40 s demo | `demo/EXPLAIN_SCRIPT.md` |
| Submission document | `SUBMISSION.md`, `SUBMISSION.pdf` |
| Screenshots of the real app | `shots/` |
| Technical documentation | [`../../docs/TECHNICAL.md`](../../docs/TECHNICAL.md) |

Rebuild: deck `node deck/export.mjs`; demo `node demo/render.mjs` (narration `python3 demo/tts.py` with `ELEVENLABS_API_KEY` in the environment); 2-minute video `python3 video/stitch.py`.
