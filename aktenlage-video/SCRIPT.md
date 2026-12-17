# Aktenlage pitch video: script

Length 141 s. Slides, then a real recording of the app (65 s, from 45 s), then two MongoDB slides and the close. Times come from `timing.js`.


## Slides: the need, why, delivery

- **s0** · 0.5 s · Aktenlage. Know what the files say. An AI clerk for law firms and medical practices that never leaves the building.
- **s1** · 8.0 s · Dr. Johanna Hartmann runs a law firm in Berlin. Hundreds of letters, scans and emails arrive every week, and any one of them can hide a deadline, a contradiction, or a conflict of interest.
- **s2** · 20.3 s · Cloud AI is off the table. Under section two-oh-three of the German criminal code, client secrets must not reach a third party.
- **s3** · 28.1 s · Dr. Anna Krüger's practice in Hamburg faces the same wall: health data, article nine of the GDPR.
- **s4** · 35.4 s · So Aktenlage is delivered the way they need it: MongoDB, the models and the clerk, on the firm's own server, or on MongoDB Atlas in Frankfurt.

## Recorded walk-through of the working app (on MongoDB Atlas)

- **d1** · 45.6 s · This is the working product, running on MongoDB Atlas. Today shows what needs Dr. Hartmann. The agent has already read the files and found two contradictions.
- **d2** · 55.8 s · A court order arrives as a phone photo. She drops it on the clerk.
- **d3** · 59.9 s · It reads the stamp, files the order into the right matter, and counts the deadline: the twenty-third of December.
- **d4** · 66.7 s · Next, an email from a possible new client, Jens Kramer.
- **d5** · 70.6 s · Conflict flagged. The graph shows he is the managing director of Baufix, the company the firm is suing.
- **d6** · 77.2 s · Search in plain German. Which witness saw the water damage? Words and meaning in one query, even inside a scanned report.
- **d7** · 84.8 s · Or just ask. The local model answers, and cites every page it used.
- **d8** · 90.9 s · The same clerk runs the practice. Every patient has a profile: lab values, letters, and MRI reports.
- **d9** · 98.9 s · Every file is encrypted with its own key, and every read is logged.
- **d10** · 103.5 s · And one click moves the same app from Atlas to the firm's own server. Same code, same indexes.

## Slides: under the hood, MongoDB

- **t1** · 110.9 s · Under the hood, it is one MongoDB. GridFS keeps the originals. Atlas Vector Search and Atlas Search are fused with rank fusion. The graph is walked with graph lookup.
- **t2** · 121.6 s · Change streams wake the agent for every new file. A time series collection keeps the audit. Field level encryption gives every matter its own key. It runs on Atlas, or in one Docker compose file with Atlas Local.

## Close

- **end** · 135.6 s · Aktenlage. Your files stay yours.

## Build

```bash
python3 tts.py        # voice: ElevenLabs if ELEVENLABS_API_KEY is set, else a macOS draft voice
node walk.mjs         # record the app: needs the API on 127.0.0.1:8787, a fresh database, the chat model on 8181
python3 timing.py     # place slides and voice around the recording
node render.mjs       # -> aktenlage_pitch.mp4
```

Before each recording run `uv run python -m aktenlage.reset_live --target atlas` in aktenlage-api so the two live files can be dropped in again.

All people, firms, patients and files are invented test data.
