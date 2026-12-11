# QA walk: Papierkram playground (2026-12-11)

Target: http://127.0.0.1:8765 (browser on 127.0.0.1 only). Demo data only. No passwords or e-mail addresses typed. Upload, microphone, transcribe and OCR file pickers were not used.

| step | PASS/FAIL | what you saw |
|---|---|---|
| 1. Open /playground, section 1 System | PASS | Chat :8080, extract :8081, embed :8090, stt :8091 each with a green dot. ocr, ffmpeg and pdftoppm listed with dots too. Screenshot 01-system.png. |
| 2. Section 2 search "Stromrechnung" | PASS | Result "Electricity Bill" (pdf, bills, 2026-12-01) with an image thumbnail and an "open file" link (/items/f_8ud5e/file). Screenshot 02-search-stromrechnung.png. |
| 3. Section 2 search "menus" | PASS | Food results: Trattoria Luna Menu, Pho Saigon Restaurant Menu, BAAN SIAM Thai Kitchen Menu, plus other hits (Weekend Ideas and Heating, Meeting with the House Management). Screenshot 03-search-menus.png. |
| 4. Section 3 Send (German streaming) | PASS | German answer started streaming in about 1 s ("Papierkram bezeichnet alle routinemäßigen, ..."). Screenshot 04-chat-stream.png. |
| 5. Section 8 "Next 30 days" | PASS | JSON with from 2026-12-11, to 2027-01-10 and an events array (for example "Heating technician appointment"). Screenshot 05-deadlines.png. |
| 6. Open /docs (OpenAPI) | PASS | Swagger UI page "Papierkram brain API". Paths listed: /system, /ocr, /transcribe, /embed, /v1/{path}. Screenshot 06-docs.png. |
| 7. Console errors on playground | PASS | Runtime, Log and Network capture was on during reload, search, chat and deadlines. No console errors or warnings, no uncaught exceptions, no failed requests and no HTTP status 400 or higher. |

## Console errors

none

Notes: the capture ran in one browser session that reloaded the playground and repeated the search, chat and deadlines actions. The browser's console-hiding setting was turned off for that session, as the ego-browser guide describes. The walk was run by a Haiku subagent driving ego-browser.
