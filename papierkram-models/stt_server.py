"""Papierkram speech-to-text server: loads the models ONCE and keeps them in memory (127.0.0.1:8091).

Run with the model folder's Python (it has moonshine-voice and parakeet-mlx):
    ~/Models/hackathon/.venv/bin/python -I papierkram-models/stt_server.py

Engines (env STT_ENGINE):
    moonshine (default): Moonshine small-streaming-de + medium-streaming-en, both loaded at start.
    parakeet: Parakeet TDT 0.6B v3 on MLX, one model for German + English with punctuation (~2.4 GB).
Routes:
    GET  /health      -> {"ok": true, "engine": ..., "loaded": [...], "load_s": ...}
    POST /transcribe  {"path": "/abs/file16k.wav", "lang": "de"|"en"|"auto"} -> {"lang": ..., "segments": [{start_s, end_s, text}]}
  Live (moonshine only; the API's WebSocket /voice/live is the client):
    POST /stream/start      {"lang": "de"|"en"} -> {"sid": ..., "lang": ..., "sample_rate": 16000}
    POST /stream/<sid>/audio  raw 16 kHz mono PCM, Int16 little-endian -> {"events": [{type: partial|final, line, text, ...}]}
    POST /stream/<sid>/end  -> {"events": [...], "lines": [{line, text, start_s, end_s}], "text": ..., "audio_s": ...}
Standard library HTTP only: no new dependencies. One request at a time per model (a lock), which is what the
ingest workers need; a live stream shares that lock, so an upload and a live chat never run the model at once.
"""
from __future__ import annotations

import array
import json
import secrets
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

# Language of a clip (auto): the German model hears the first PROBE_S seconds, then this decides. On English speech the
# German model writes English (English stopword share 0.20-0.60 on the six demo clips); on German speech that share
# stays at 0.00-0.02, even on a telegraphic doctor's dictation with almost no German stopwords ("Diktat Praxis Dr. Krüger,
# 10. Dezember, Patient Max Mustermann"). So: English only when the text clearly reads English, German otherwise.
# The old rule ("German if >= 8 % German stopwords") sent that dictation to the English model: "the best food trucks".
_DE_STOP = {"und", "der", "die", "das", "ich", "nicht", "ist", "ein", "eine", "mit", "sie", "zu", "den", "von",
            "für", "auf", "es", "wir", "habe", "bitte", "nach", "bei", "wird", "im", "am", "vom", "zum", "zur", "dem",
            "des", "heute", "noch", "auch", "sind", "wurde", "wie", "aber", "oder", "dass", "schon", "bis", "kein",
            "keine", "mir", "mich", "uns", "hat", "haben", "bin", "war", "sehr"}
_EN_STOP = {"the", "and", "to", "i", "is", "you", "it", "of", "a", "that", "in", "for", "on", "with", "this", "we",
            "my", "have", "be", "was", "are", "not", "they", "so", "but", "at", "just", "need", "will", "what",
            "there", "me", "your", "can", "do"}
PROBE_S = float(os.environ.get("STT_PROBE_S", "5"))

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


def _load(path: str):
    from moonshine_voice.utils import load_wav_file
    return load_wav_file(path)  # (list of float samples, sample rate)


def _moonshine(key: str, path: str) -> list[dict]:
    return _run(key, *_load(path))


def _run(key: str, audio, sr: int) -> list[dict]:
    with LOCKS[key]:
        tr = MODELS[key].transcribe_without_streaming(audio, sr)
    out = []
    for line in tr.lines:
        text = (line.text or "").strip()
        if text:
            out.append({"start_s": round(float(line.start_time), 2),
                        "end_s": round(float(line.start_time + line.duration), 2), "text": text})
    return out


def _lang_of(text: str) -> str:
    words = re.findall(r"\w+", text.lower())
    n = max(len(words), 1)
    en, de = sum(w in _EN_STOP for w in words) / n, sum(w in _DE_STOP for w in words) / n
    return "en" if en >= 0.15 and en > de else "de"


def _is_german(segs: list[dict]) -> bool:
    return _lang_of(" ".join(s["text"] for s in segs)) == "de"


def transcribe(path: str, lang: str) -> tuple[str, list[dict]]:
    if ENGINE == "parakeet":
        with LOCKS["parakeet"]:
            r = MODELS["parakeet"].transcribe(path)
        segs = [{"start_s": round(float(s.start), 2), "end_s": round(float(s.end), 2), "text": s.text.strip()}
                for s in r.sentences if s.text.strip()]
        return ("de" if _is_german(segs) else "en") if lang == "auto" else lang, segs
    if lang in ("de", "en"):
        return lang, _moonshine(lang, path)
    # auto: the German model is the judge (the English model turns German audio into fluent English), on the first
    # PROBE_S seconds only (agy, 11 Dec: English clips 26-29 % faster, same transcript; the probe costs ~0.17 s).
    audio, sr = _load(path)
    probe = audio[: int(sr * PROBE_S)]
    head = _run("de", probe, sr)
    if len(re.findall(r"\w+", " ".join(s["text"] for s in head))) < 4 and len(audio) > len(probe):
        head = _run("de", audio, sr)  # silence or a single word at the start: judge on the whole clip
        probe = audio
    if not _is_german(head):
        return "en", _run("en", audio, sr)
    return "de", head if len(probe) >= len(audio) else _run("de", audio, sr)


# ---------------------------------------------------------------- live streams (Moonshine streaming API)
STREAMS: dict[str, dict] = {}
STREAMS_LOCK = threading.Lock()
STREAM_IDLE_S = 120  # a stream nobody fed for 2 minutes is closed


def _line(line, ids: dict) -> dict:
    # Moonshine line ids are 64-bit; JavaScript numbers are not. Number the lines 0, 1, 2 ... per stream.
    return {"line": ids.setdefault(int(line.line_id), len(ids)), "text": (line.text or "").strip(),
            "start_s": round(float(line.start_time), 2), "end_s": round(float(line.start_time + line.duration), 2)}


def _close(s: dict) -> None:
    try:
        with LOCKS[s["lang"]]:
            s["stream"].close()
    except Exception:  # noqa: BLE001
        pass


def _expire() -> None:
    now = time.time()
    with STREAMS_LOCK:
        old = [sid for sid, s in STREAMS.items() if now - s["t"] > STREAM_IDLE_S]
        gone = [STREAMS.pop(sid) for sid in old]
    for s in gone:
        _close(s)


def stream_start(lang: str) -> dict:
    if ENGINE != "moonshine":
        raise ValueError("live transcription needs STT_ENGINE=moonshine")
    from moonshine_voice.transcriber import LineCompleted, LineTextChanged
    lang = lang if lang in ("de", "en") else "de"
    _expire()
    events: list[dict] = []
    ids: dict[int, int] = {}
    finals: set[int] = set()  # lines already sent as final: the end of the stream sends only the rest

    def on_event(ev) -> None:
        d = _line(ev.line, ids)
        if not d["text"]:
            return
        if isinstance(ev, LineCompleted):
            finals.add(d["line"])
            events.append({"type": "final", **d})
        elif isinstance(ev, LineTextChanged):
            events.append({"type": "partial", "line": d["line"], "text": d["text"]})

    with LOCKS[lang]:
        st = MODELS[lang].create_stream(update_interval=0.5)
        st.add_listener(on_event)
        st.start()
    sid = secrets.token_hex(8)
    with STREAMS_LOCK:
        STREAMS[sid] = {"stream": st, "lang": lang, "events": events, "lock": threading.Lock(), "t": time.time(),
                        "samples": 0, "ids": ids, "finals": finals}
    return {"sid": sid, "lang": lang, "sample_rate": 16000}


def _get(sid: str) -> dict:
    with STREAMS_LOCK:
        s = STREAMS.get(sid)
    if not s:
        raise KeyError(f"no live stream {sid} (ended or idle for {STREAM_IDLE_S}s)")
    return s


def _take(s: dict) -> list[dict]:
    out = list(s["events"])
    del s["events"][:]  # the listener closes over this list: empty it in place
    return out


def stream_audio(sid: str, pcm: bytes) -> list[dict]:
    s = _get(sid)
    a = array.array("h")
    a.frombytes(pcm[: len(pcm) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    samples = [x / 32768.0 for x in a]
    with s["lock"]:
        if samples:
            with LOCKS[s["lang"]]:
                s["stream"].add_audio(samples, 16000)
            s["samples"] += len(samples)
        s["t"] = time.time()
        return _take(s)


def stream_end(sid: str) -> dict:
    s = _get(sid)
    with STREAMS_LOCK:
        STREAMS.pop(sid, None)
    with s["lock"]:
        with LOCKS[s["lang"]]:
            tr = s["stream"].update_transcription()  # one last pass over everything heard
            s["stream"].stop()
        events = _take(s)
    _close(s)
    lines = [_line(ln, s["ids"]) for ln in tr.lines if (ln.text or "").strip()]
    events += [{"type": "final", **ln} for ln in lines if ln["line"] not in s["finals"]]  # at the end every line is final
    return {"events": events, "lines": lines, "text": " ".join(ln["text"] for ln in lines),
            "audio_s": round(s["samples"] / 16000, 2), "lang": s["lang"]}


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
            self._send(200, {"ok": True, "engine": ENGINE, "loaded": sorted(MODELS), "load_s": LOAD_S,
                             "live": ENGINE == "moonshine", "streams": len(STREAMS)})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path.startswith("/stream/"):
            return self._stream()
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

    def _stream(self) -> None:
        body = self.rfile.read(int(self.headers.get("content-length", "0")))
        parts = self.path.strip("/").split("/")  # stream/start | stream/<sid>/audio | stream/<sid>/end
        try:
            if parts == ["stream", "start"]:
                return self._send(200, stream_start(str((json.loads(body or b"{}")).get("lang", "de"))))
            if len(parts) == 3 and parts[2] == "audio":
                return self._send(200, {"events": stream_audio(parts[1], body)})
            if len(parts) == 3 and parts[2] == "end":
                return self._send(200, stream_end(parts[1]))
            return self._send(404, {"error": "not found"})
        except KeyError as e:
            self._send(404, {"error": str(e).strip("'\"")})
        except ValueError as e:
            self._send(501, {"error": str(e)})
        except Exception as e:  # report, keep serving
            self._send(500, {"error": f"{type(e).__name__}: {e}"})

    def log_message(self, fmt: str, *args) -> None:
        if "/audio" not in self.path:  # live audio posts several times a second: keep the log readable
            sys.stderr.write("stt: " + fmt % args + "\n")


if __name__ == "__main__":
    load()
    print(f"stt: engine={ENGINE} loaded={sorted(MODELS)} in {LOAD_S}s on 127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
