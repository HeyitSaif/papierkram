"""Speech-to-text with Parakeet TDT 0.6B v3 on MLX (25 European languages, auto language, punctuation).
Usage: .venv/bin/python -I stt_parakeet.py file.wav [more.wav ...]   (load once ~0.6 s, then ~120-180 ms per 3-10 s clip)
In an app: load from_pretrained(MODEL) once at start-up and call model.transcribe(path) per file.
"""
import sys
from parakeet_mlx import from_pretrained
MODEL = "/Users/mac/Models/hackathon/akte-models/parakeet-v3"
model = from_pretrained(MODEL)
for path in sys.argv[1:]:
    r = model.transcribe(path)
    print(f"{path}\t{r.text}")
    for s in r.sentences:
        print(f"  [{s.start:6.2f}-{s.end:6.2f}] {s.text}")
