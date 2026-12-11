"""Gateway: the whole stack on ONE port (8765), so one ngrok tunnel lets teammates build against Saif's laptop.

Everything below runs on Saif's Mac; teammates only need the public URL (scripts/share.sh prints it).
No auth on purpose (hackathon, demo data only). Guide for frontend agents: Papierkram/plan/API_GUIDE.md.

    GET  /system                      every model and helper: up or down, which model, the public URL
    *    /v1/...                      chat + vision model (Qwen3.5-4B, :8080), OpenAI-compatible, streaming
    *    /models/{chat|extract|embed|stt}/...   raw pass-through to one model server
    POST /ocr          (file)         Tesseract text of an image or PDF
    POST /transcribe   (file, lang)   speech-to-text of any audio file (Moonshine DE/EN, loaded once)
    POST /embed        {texts, as}    768-d EmbeddingGemma 2 vectors
    GET  /playground                  one test page: status, search, chat, upload, transcribe, mic
"""
from __future__ import annotations

import asyncio
import shutil
import time
import uuid
from pathlib import Path

import httpx
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from . import config, embed, media

router = APIRouter()

UPSTREAM = {
    "chat": config.CHAT_URL,
    "extract": config.EXTRACT_URL,
    "embed": config.EMBED_URL,
    "stt": config.STT_URL,
}
ROLES = {
    "chat": "chat, tools, vision (Qwen3.5-4B Q4_K_M + MTP)",
    "extract": "extraction, 20 fields per file (Qwen3.5-2B)",
    "embed": "embeddings: text, image, audio in one 768-d space (EmbeddingGemma 2)",
    "stt": "speech-to-text, German + English (Moonshine streaming, loaded once)",
}
PASS_REQ = ("content-type", "accept", "range")
DROP_RES = {"content-length", "transfer-encoding", "connection", "content-encoding", "keep-alive"}

_client = httpx.AsyncClient(timeout=httpx.Timeout(None, connect=5))


async def _proxy(request: Request, base: str, path: str) -> StreamingResponse:
    headers = {h: request.headers[h] for h in PASS_REQ if h in request.headers}
    req = _client.build_request(request.method, f"{base}/{path}", params=request.query_params,
                                headers=headers, content=await request.body())
    try:
        r = await _client.send(req, stream=True)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"model server {base} not reachable: {e.__class__.__name__}")
    out = {k: v for k, v in r.headers.items() if k.lower() not in DROP_RES}
    return StreamingResponse(r.aiter_raw(), status_code=r.status_code, headers=out, background=BackgroundTask(r.aclose))


@router.api_route("/v1/{path:path}", methods=["GET", "POST"], tags=["models"])
async def openai_compatible(path: str, request: Request):
    """OpenAI-compatible chat model: point any OpenAI SDK at <base>/v1 (model name: anything)."""
    return await _proxy(request, config.CHAT_URL, f"v1/{path}")


@router.api_route("/models/{name}/{path:path}", methods=["GET", "POST"], tags=["models"])
async def model_passthrough(name: str, path: str, request: Request):
    if name not in UPSTREAM:
        raise HTTPException(404, f"unknown model server {name}; one of {sorted(UPSTREAM)}")
    return await _proxy(request, UPSTREAM[name], path)


async def _health(name: str, base: str) -> dict:
    t = time.time()
    try:
        r = await _client.get(f"{base}/health", timeout=2)
        ok = r.status_code == 200
        body = r.json() if ok and r.headers.get("content-type", "").startswith("application/json") else {}
    except (httpx.HTTPError, ValueError):
        ok, body = False, {}
    port = int(base.rsplit(":", 1)[1]) if base.rsplit(":", 1)[-1].isdigit() else None
    return {"name": name, "role": ROLES[name], "port": port, "ok": ok, "ms": round((time.time() - t) * 1000),
            **({"loaded": body["loaded"]} if "loaded" in body else {})}


async def _public_url() -> str | None:
    try:
        r = await _client.get("http://127.0.0.1:4040/api/tunnels", timeout=1)
        for t in r.json().get("tunnels", []):
            if t.get("public_url", "").startswith("https"):
                return t["public_url"]
    except (httpx.HTTPError, ValueError):
        pass
    return None


@router.get("/system", tags=["system"])
async def system() -> dict:
    """One call that tells a frontend (or its agent) what is up. Poll it every few seconds for a status dot."""
    models, public = await asyncio.gather(asyncio.gather(*(_health(n, b) for n, b in UPSTREAM.items())), _public_url())
    langs = media.ocr_langs()
    helpers = [
        {"name": "ocr", "role": "Tesseract OCR for photos and scans", "ok": bool(langs), "langs": langs},
        {"name": "ffmpeg", "role": "audio/video conversion", "ok": bool(shutil.which("ffmpeg"))},
        {"name": "pdftoppm", "role": "PDF pages to images", "ok": bool(shutil.which("pdftoppm"))},
    ]
    return {"ok": all(m["ok"] for m in models), "public_url": public, "auth": "none (demo data only)",
            "models": list(models), "helpers": helpers, "docs": "/docs", "playground": "/playground"}


def _save_upload(data: bytes, name: str) -> Path:
    config.WORK.mkdir(parents=True, exist_ok=True)
    p = config.WORK / f"gw_{uuid.uuid4().hex[:10]}{Path(name).suffix.lower()[:8]}"
    p.write_bytes(data)
    return p


@router.post("/ocr", tags=["tools"])
async def ocr(file: UploadFile = File(...)) -> dict:
    """Image or PDF -> text. PDFs also return their text layer (empty for pure scans)."""
    data = await file.read()
    name = file.filename or "upload"
    kind, _ = media.detect_kind(name, file.content_type)
    if kind == "pdf":
        p = _save_upload(data, name)
        try:
            layer, _ = await asyncio.to_thread(media.pdf_text, p)
            pages, info = await asyncio.to_thread(media.ocr_pdf, p)
        finally:
            p.unlink(missing_ok=True)
        return {"kind": "pdf", "text_layer": layer, "pages": pages, "text": "\n\n".join(pages), "info": info}
    if kind != "image":
        raise HTTPException(415, f"OCR takes images or PDFs, got {kind}")
    text, info = await asyncio.to_thread(media.ocr_image, data)
    return {"kind": "image", "text": text, "info": info}


@router.post("/transcribe", tags=["tools"])
async def transcribe(file: UploadFile = File(...), lang: str = Form("auto")) -> dict:
    """Any audio (m4a, mp3, wav, webm from MediaRecorder) -> segments with times. lang: auto | de | en."""
    if lang not in ("auto", "de", "en"):
        raise HTTPException(422, "lang must be auto, de or en")
    data = await file.read()
    src = _save_upload(data, file.filename or "audio.webm")
    key = uuid.uuid4().hex[:10]
    t = time.time()
    try:
        wav = await asyncio.to_thread(media.to_wav16k, src, f"gw_{key}")
        if lang == "auto":
            segs, lang = await asyncio.to_thread(media.transcribe_auto, wav, f"gw_{key}")
        else:
            segs = await asyncio.to_thread(media.transcribe, wav, "en_medium" if lang == "en" else "de")
        dur = await asyncio.to_thread(media.duration, wav)
    except RuntimeError as e:
        raise HTTPException(422, str(e)[:300])
    finally:
        src.unlink(missing_ok=True)
        (config.WORK / f"gw_{key}.16k.wav").unlink(missing_ok=True)
    return {"lang": lang, "text": " ".join(s["text"].strip() for s in segs).strip(), "segments": segs,
            "duration_s": round(dur, 2), "took_s": round(time.time() - t, 2)}


class EmbedIn(BaseModel):
    model_config = {"populate_by_name": True}
    texts: list[str]
    as_: str = Field("query", alias="as", description='"query" (what a user types) or "document" (what is stored)')


@router.post("/embed", tags=["tools"])
async def do_embed(body: EmbedIn) -> dict:
    if not body.texts or len(body.texts) > 256:
        raise HTTPException(422, "send 1 to 256 texts")
    items = [embed.query_text(t) if body.as_ == "query" else embed.doc_text("", t) for t in body.texts]
    vecs = await asyncio.to_thread(embed.texts, items)
    return {"dim": config.EMBED_DIM, "as": body.as_, "vectors": [[round(float(x), 6) for x in v] for v in vecs]}


@router.get("/playground", include_in_schema=False)
def playground():
    return FileResponse(Path(__file__).with_name("playground.html"), media_type="text/html")
