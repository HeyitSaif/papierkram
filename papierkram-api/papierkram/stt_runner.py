"""Run by the Moonshine venv's python (NOT the API venv): prints one JSON line per transcript line.

Usage: <models>/.venv/bin/python -I stt_runner.py <model_dir> <model_arch> <wav16k>
The moonshine-voice CLI prints text only; the same library gives line start times, which we need for seek-to-hit.
"""
import json
import sys

from moonshine_voice.moonshine_api import ModelArch
from moonshine_voice.transcriber import Transcriber
from moonshine_voice.utils import load_wav_file

model, arch, wav = sys.argv[1], int(sys.argv[2]), sys.argv[3]
audio, sr = load_wav_file(wav)
t = Transcriber(model_path=model, model_arch=ModelArch(arch))
tr = t.transcribe_without_streaming(audio, sr)
for line in tr.lines:
    text = (line.text or "").strip()
    if text:
        print(json.dumps({"start_s": round(float(line.start_time), 2),
                          "end_s": round(float(line.start_time + line.duration), 2), "text": text}, ensure_ascii=False))
