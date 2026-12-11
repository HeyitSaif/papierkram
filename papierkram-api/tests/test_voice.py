"""Voice routes (plan/VOICE.md). The live test streams the invented demo voice memo through WS /voice/live to the
speech server on :8091 (skipped when it is not running); the save test needs no model. Both use the throw-away
brain from conftest."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

DEMO = Path(__file__).resolve().parents[2] / "demo-data" / "2026-12-08_sprachnotiz_finanzamt.m4a"


def _live() -> bool:
    try:
        return httpx.get("http://127.0.0.1:8091/health", timeout=2).json().get("live") is True
    except Exception:  # noqa: BLE001
        return False


needs_live = pytest.mark.skipif(not (_live() and shutil.which("ffmpeg") and DEMO.exists()),
                                reason="needs the live speech server on :8091, ffmpeg and demo-data/")


def pcm16k(path: Path) -> bytes:
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                          capture_output=True, check=True).stdout


@needs_live
def test_live_transcript_streams_partials_and_finals():
    from papierkram.api import app
    audio = pcm16k(DEMO)
    msgs: list[dict] = []
    with TestClient(app) as client, client.websocket_connect("/voice/live?lang=de") as ws:
        assert ws.receive_json()["type"] == "ready"
        for i in range(0, len(audio), 8000):  # 250 ms frames, as the browser sends them
            ws.send_bytes(audio[i:i + 8000])
        ws.send_json({"type": "end"})
        while not msgs or msgs[-1]["type"] != "done":
            msgs.append(ws.receive_json())
        assert ws.receive_json()["type"] == "ready"  # the same socket takes the next turn
    kinds = [m["type"] for m in msgs]
    assert "partial" in kinds and kinds.count("final") >= 3
    done = msgs[-1]
    assert "Finanzamt" in done["text"] and "Fristverlängerung" in done["text"]
    assert [ln["line"] for ln in done["lines"]] == list(range(len(done["lines"])))  # small ids, safe in JavaScript
    assert done["audio_s"] > 30


def test_save_transcript_becomes_a_note():
    from papierkram import store
    from papierkram.api import app
    with TestClient(app) as client:
        r = client.post("/voice/save", json={"title": "Voice chat about the Finanzamt", "lang": "de", "lines": [
            {"speaker": "Du", "text": "Wann muss ich die Steuererklärung abgeben?", "start_s": 0.0},
            {"speaker": "Papierkram", "text": "Bis zum 15. Januar 2027.", "start_s": 3.2}]})
        assert r.status_code == 200, r.text
        row = store.get_file(r.json()["id"])
        assert "15. Januar 2027" in row["full_text"] and "**Du:**" in row["full_text"]
        assert client.post("/voice/save", json={"lines": [{"text": "  "}]}).status_code == 400
