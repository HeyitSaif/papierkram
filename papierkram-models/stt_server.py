"""Papierkram speech-to-text server: loads the models ONCE and keeps them in memory (127.0.0.1:8091).

Run with the model folder's Python (it has moonshine-voice and parakeet-mlx):
    ~/Models/hackathon/.venv/bin/python -I papierkram-models/stt_server.py

Engines (env STT_ENGINE):
    moonshine (default): Moonshine small-streaming-de + medium-streaming-en, both loaded at start.
    parakeet: Parakeet TDT 0.6B v3 on MLX, one model for German + English with punctuation (~2.4 GB).
Routes:
    GET  /health      -> {"ok": true, "engine": ..., "loaded": [...], "load_s": ...}
    POST /transcribe  {"path": "/abs/file16k.wav", "lang": "de"|"en"|"auto"} -> {"lang": ..., "segments": [{start_s, end_s, text}]}
Standard library HTTP only: no new dependencies. One request at a time per model (a lock), which is what the
ingest workers need.
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOME = Path(os.environ.get("PAPIERKRAM_MODELS_HOME", Path.home() / "Models" / "hackathon"))
ENGINE = os.environ.get("STT_ENGINE", "moonshine")
PORT = int(os.environ.get("STT_PORT", "8091"))
MOON = HOME / "moonshine" / "download.moonshine.ai" / "model"
PARAKEET = HOME / "akte-models" / "parakeet-v3"

_DE_STOP = {"und", "der", "die", "das", "ich", "nicht", "ist", "ein", "eine", "mit", "sie", "zu", "den", "von",
            "für", "auf", "es", "wir", "habe", "bitte"}

MODELS: dict[str, object] = {}
LOCKS: dict[str, threading.Lock] = {}
LOAD_S = 0.0


def _inner(name: str) -> str:
    dirs = sorted(p for p in (MOON / name).glob("*/") if p.is_dir())
    if not dirs:
        raise SystemExit(f"Moonshine model {name} not found under {MOON}")
    return str(dirs[0])


def load() -> None:
    global LOAD_S
    t = time.time()
    if ENGINE == "parakeet":
        from parakeet_mlx import from_pretrained
        MODELS["parakeet"] = from_pretrained(str(PARAKEET))
    else:
        from moonshine_voice.moonshine_api import ModelArch
        from moonshine_voice.transcriber import Transcriber
        MODELS["de"] = Transcriber(model_path=_inner("small-streaming-de"), model_arch=ModelArch(4))
        MODELS["en"] = Transcriber(model_path=_inner("medium-streaming-en"), model_arch=ModelArch(5))
    for k in MODELS:
        LOCKS[k] = threading.Lock()
    LOAD_S = round(time.time() - t, 2)


def _moonshine(key: str, path: str) -> list[dict]:
    from moonshine_voice.utils import load_wav_file
    audio, sr = load_wav_file(path)
    with LOCKS[key]:
        tr = MODELS[key].transcribe_without_streaming(audio, sr)
    out = []
    for line in tr.lines:
        text = (line.text or "").strip()
        if text:
            out.append({"start_s": round(float(line.start_time), 2),
                        "end_s": round(float(line.start_time + line.duration), 2), "text": text})
    return out


def _is_german(segs: list[dict]) -> bool:
    words = re.findall(r"\w+", " ".join(s["text"] for s in segs).lower())
    return sum(w in _DE_STOP for w in words) / max(len(words), 1) >= 0.08


def transcribe(path: str, lang: str) -> tuple[str, list[dict]]:
    if ENGINE == "parakeet":
        with LOCKS["parakeet"]:
            r = MODELS["parakeet"].transcribe(path)
        segs = [{"start_s": round(float(s.start), 2), "end_s": round(float(s.end), 2), "text": s.text.strip()}
                for s in r.sentences if s.text.strip()]
        return ("de" if _is_german(segs) else "en") if lang == "auto" else lang, segs
    if lang in ("de", "en"):
        return lang, _moonshine(lang, path)
    # auto: the German model is the judge (the English model turns German audio into fluent English).
    de = _moonshine("de", path)
    return ("de", de) if _is_german(de) else ("en", _moonshine("en", path))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send(200, {"ok": True, "engine": ENGINE, "loaded": sorted(MODELS), "load_s": LOAD_S})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/transcribe":
            return self._send(404, {"error": "not found"})
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("content-length", "0"))) or b"{}")
            path = str(req["path"])
            if not Path(path).is_file():
                return self._send(400, {"error": f"no file {path}"})
            t = time.time()
            lang, segs = transcribe(path, req.get("lang", "auto"))
            self._send(200, {"lang": lang, "segments": segs, "took_s": round(time.time() - t, 2)})
        except Exception as e:  # report, keep serving
            self._send(500, {"error": f"{type(e).__name__}: {e}"})

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("stt: " + fmt % args + "\n")


if __name__ == "__main__":
    load()
    print(f"stt: engine={ENGINE} loaded={sorted(MODELS)} in {LOAD_S}s on 127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
