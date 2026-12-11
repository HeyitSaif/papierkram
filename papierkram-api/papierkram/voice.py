"""Voice routes (plan/VOICE.md): live transcript over a WebSocket, and saving a conversation as a note.

WS   /voice/live?lang=de|en
     client -> server: binary frames of 16 kHz mono PCM, Int16 little-endian (~100-250 ms each);
                       text {"type": "end"} when the user stops talking.
     server -> client: {"type": "ready", "lang", "sample_rate": 16000, "format": "pcm_s16le"}
                       {"type": "partial", "line": 0, "text": "..."}          the line is still changing
                       {"type": "final", "line": 0, "text": "...", "start_s", "end_s"}
                       {"type": "done", "text": "...", "lines": [...], "audio_s", "lang"}   after "end"
                       {"type": "error", "message": "..."}
     After "done" the server sends "ready" again: one socket serves a whole voice-only conversation.
POST /voice/save   {"lines": [{"text", "start_s"?, "end_s"?, "speaker"?}], "title"?, "lang"?}
     -> the ingest card of a new markdown note (filed and searchable like an upload)
GET  /voice/health -> whether the speech server can stream

The speech models stay in the speech server (:8091, loaded once); this module only relays to it.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging

import httpx
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from . import config, ingest

router = APIRouter(tags=["voice"])
log = logging.getLogger("papierkram.voice")


async def _start(c: httpx.AsyncClient, lang: str) -> dict:
    r = await c.post("/stream/start", json={"lang": lang})
    if r.status_code != 200:
        raise RuntimeError(r.json().get("error", f"speech server answered {r.status_code}"))
    return r.json()


def _ready(st: dict) -> dict:
    return {"type": "ready", "lang": st["lang"], "sample_rate": 16000, "format": "pcm_s16le"}


@router.websocket("/voice/live")
async def live(ws: WebSocket, lang: str = "de") -> None:
    await ws.accept()
    sid: str | None = None
    async with httpx.AsyncClient(base_url=config.STT_URL, timeout=30) as c:
        try:
            st = await _start(c, lang)
            sid = st["sid"]
            await ws.send_json(_ready(st))
            while True:
                msg = await ws.receive()
                if msg["type"] == "websocket.disconnect":
                    break
                if msg.get("bytes") is not None:
                    if sid is None:
                        st = await _start(c, lang)
                        sid = st["sid"]
                    r = await c.post(f"/stream/{sid}/audio", content=msg["bytes"],
                                     headers={"content-type": "application/octet-stream"})
                    if r.status_code != 200:
                        sid = None
                        await ws.send_json({"type": "error", "message": r.json().get("error", "speech server error")})
                        continue
                    for e in r.json()["events"]:
                        await ws.send_json(e)
                elif msg.get("text"):
                    try:
                        data = json.loads(msg["text"])
                    except ValueError:
                        data = {}
                    if data.get("type") == "end" and sid:
                        r = await c.post(f"/stream/{sid}/end")
                        sid = None
                        d = r.json()
                        for e in d.get("events", []):
                            await ws.send_json(e)
                        await ws.send_json({"type": "done", "text": d.get("text", ""), "lines": d.get("lines", []),
                                            "audio_s": d.get("audio_s", 0), "lang": d.get("lang", lang)})
                        st = await _start(c, lang)  # ready for the next turn on the same socket
                        sid = st["sid"]
                        await ws.send_json(_ready(st))
        except WebSocketDisconnect:
            pass
        except Exception as e:  # noqa: BLE001  speech server down, bad frame ...: tell the client, then close
            log.warning("voice/live: %s", e)
            try:
                await ws.send_json({"type": "error", "message": f"{type(e).__name__}: {e}"})
                await ws.close(code=1011)
            except Exception:  # noqa: BLE001
                pass
        finally:
            if sid:
                try:
                    await c.post(f"/stream/{sid}/end")
                except Exception:  # noqa: BLE001
                    pass


class Line(BaseModel):
    text: str
    start_s: float | None = None
    end_s: float | None = None
    speaker: str | None = None


class SaveRequest(BaseModel):
    lines: list[Line]
    title: str | None = None
    lang: str | None = None


@router.post("/voice/save")
async def save(req: SaveRequest) -> dict:
    lines = [ln for ln in req.lines if ln.text.strip()]
    if not lines:
        raise HTTPException(400, "no text to save")
    now = dt.datetime.now()
    title = (req.title or f"Voice chat {now:%d.%m.%Y %H:%M}").strip()
    md = [f"# {title}", "", f"Live transcript, {now:%d.%m.%Y %H:%M}" + (f", language: {req.lang}" if req.lang else ""), ""]
    for ln in lines:
        stamp = f"[{int(ln.start_s // 60):02d}:{int(ln.start_s % 60):02d}] " if ln.start_s is not None else ""
        who = f"**{ln.speaker}:** " if ln.speaker else ""
        md.append(f"{stamp}{who}{ln.text.strip()}")
    name = f"{now:%Y-%m-%d_%H%M%S}_voice_chat.md"
    res, bg = await asyncio.to_thread(ingest.ingest_bytes, name, ("\n".join(md) + "\n").encode(), "text/markdown")
    if bg:
        ingest.enqueue(res["id"])
    return res


@router.get("/voice/health")
async def health() -> dict:
    try:
        async with httpx.AsyncClient(base_url=config.STT_URL, timeout=3) as c:
            h = (await c.get("/health")).json()
        return {"ok": bool(h.get("ok")), "live": bool(h.get("live")), "engine": h.get("engine"),
                "streams": h.get("streams", 0)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "live": False, "error": f"{type(e).__name__}: {e}"}
