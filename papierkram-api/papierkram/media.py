"""pdf / image / audio helpers: kind detection, pdftotext, pdftoppm, Tesseract OCR, ffmpeg, Moonshine, thumbnails."""
from __future__ import annotations

import functools
import io
import json
import mimetypes
import os
import re
import shutil
import subprocess
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from . import config

EXT_KIND = {
    **{e: "image" for e in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".bmp", ".tif", ".tiff")},
    ".pdf": "pdf",
    **{e: "audio" for e in (".wav", ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".aiff", ".caf")},
    **{e: "video" for e in (".mp4", ".mov", ".webm", ".mkv")},
    **{e: "text" for e in (".md", ".txt", ".markdown", ".csv", ".json", ".html", ".htm")},
    ".eml": "email",
}


def detect_kind(name: str, mime: str | None = None) -> tuple[str, str]:
    ext = Path(name).suffix.lower()
    guessed = mime if mime and mime != "application/octet-stream" else (mimetypes.guess_type(name)[0] or "")
    kind = EXT_KIND.get(ext)
    if not kind and guessed:
        major = guessed.split("/")[0]
        kind = {"image": "image", "audio": "audio", "video": "video", "text": "text"}.get(major)
        if guessed == "application/pdf":
            kind = "pdf"
    if ext == ".md":
        guessed = "text/markdown"
    return kind or "other", guessed or "application/octet-stream"


def run(cmd: list[str], timeout: float = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, timeout=timeout)


# ---------------------------------------------------------------- text
def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "ignore")


def pdf_text(path: Path) -> tuple[str, list[str]]:
    """Return (full text, per-page texts). Empty text means a scan."""
    p = run(["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"], timeout=60)
    txt = p.stdout.decode("utf-8", "ignore") if p.returncode == 0 else ""
    pages = txt.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return txt.replace("\f", "\n"), pages


def pdf_page_png(path: Path, page: int = 1, dpi: int = 110) -> bytes | None:
    out = config.WORK / f"page_{path.stem[:40]}_{page}"
    p = run(["pdftoppm", "-png", "-r", str(dpi), "-f", str(page), "-l", str(page), "-singlefile", str(path), str(out)])
    f = out.with_suffix(".png")
    if p.returncode != 0 or not f.exists():
        return None
    data = f.read_bytes()
    f.unlink(missing_ok=True)
    return data


# ---------------------------------------------------------------- images
def load_image(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def image_for_model(data: bytes, max_side: int = 1536) -> tuple[bytes, int, int]:
    """Resize to <= max_side on the long edge, JPEG q90 (vision + image embedding input)."""
    img = load_image(data)
    w, h = img.size
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return buf.getvalue(), w, h


def write_thumb(data: bytes, item_id: str, size: int = 400) -> Path:
    img = load_image(data)
    img.thumbnail((size, size * 2))
    out = config.THUMBS / f"{item_id}.jpg"
    img.save(out, "JPEG", quality=82)
    return out


# ---------------------------------------------------------------- audio
def to_wav16k(src: Path, item_id: str) -> Path:
    out = config.WORK / f"{item_id}.16k.wav"
    p = run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(out)], timeout=300)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {p.stderr.decode()[:300]}")
    return out


def wav_samples(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return a, sr


def wav_bytes(samples: np.ndarray, sr: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(samples.astype(np.int16).tobytes())
    return buf.getvalue()


def audio_windows(path: Path, win_s: float = 30.0, overlap_s: float = 5.0) -> list[tuple[float, float, bytes]]:
    """30 s windows with 5 s overlap, as WAV bytes, for native audio embeddings."""
    a, sr = wav_samples(path)
    dur = len(a) / sr
    out, start = [], 0.0
    while start < max(dur, 0.01):
        end = min(start + win_s, dur)
        seg = a[int(start * sr): int(end * sr)]
        if len(seg) > sr * 0.5:
            out.append((round(start, 2), round(end, 2), wav_bytes(seg, sr)))
        if end >= dur:
            break
        start += win_s - overlap_s
    return out


def duration(path: Path) -> float:
    a, sr = wav_samples(path)
    return round(len(a) / sr, 2)


def waveform_thumb(wav: Path, item_id: str) -> Path | None:
    out = config.THUMBS / f"{item_id}.png"
    p = run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-filter_complex",
             "showwavespic=s=400x120:colors=#6b7280", "-frames:v", "1", str(out)])
    return out if p.returncode == 0 and out.exists() else None


_MODELS = {"en": ("tiny-streaming-en", 2), "en_medium": ("medium-streaming-en", 5), "de": ("small-streaming-de", 4)}
_DE_STOP = {"und", "der", "die", "das", "ich", "nicht", "ist", "ein", "eine", "mit", "sie", "zu", "den", "von", "für", "auf", "es", "wir", "habe", "bitte"}
_EN_STOP = {"the", "and", "i", "to", "a", "of", "is", "you", "it", "that", "in", "we", "for", "on", "have", "with", "please"}


def _model_dir(key: str) -> Path | None:
    name, _ = _MODELS[key]
    dirs = sorted((config.MOONSHINE_MODELS / name).glob("*/"))
    return dirs[0] if dirs else None


def _stt_server(wav: Path, lang: str) -> tuple[list[dict], str] | None:
    """The speech server (papierkram-models/stt_server.py, :8091) keeps the models in memory.
    Returns None when it is not running, so the caller falls back to the one-shot runner."""
    import httpx
    try:
        r = httpx.post(f"{config.STT_URL}/transcribe", json={"path": str(Path(wav).resolve()), "lang": lang}, timeout=600)
    except httpx.HTTPError:
        return None
    if r.status_code != 200:
        raise RuntimeError(f"speech server: {r.text[-300:]}")
    d = r.json()
    return d["segments"], d["lang"]


def transcribe(wav: Path, lang: str) -> list[dict]:
    """Moonshine via the model venv. Returns [{start_s, end_s, text}]."""
    srv = _stt_server(wav, "en" if lang.startswith("en") else lang)
    if srv is not None:
        return srv[0]
    d = _model_dir(lang)
    if d is None or not config.MOONSHINE_PY.exists():
        raise RuntimeError("Moonshine not found (set PAPIERKRAM_MODELS_HOME)")
    runner = Path(__file__).with_name("stt_runner.py")
    p = run([str(config.MOONSHINE_PY), "-I", str(runner), str(d), str(_MODELS[lang][1]), str(wav)], timeout=600)
    if p.returncode != 0:
        raise RuntimeError(f"moonshine failed: {p.stderr.decode()[-300:]}")
    segs = []
    for line in p.stdout.decode("utf-8", "ignore").splitlines():
        line = line.strip()
        if line.startswith("{"):
            segs.append(json.loads(line))
    return segs


def _stop_ratio(text: str, stop: set[str]) -> float:
    words = re.findall(r"\w+", text.lower())
    return sum(w in stop for w in words) / max(len(words), 1)


def transcribe_auto(wav: Path, item_id: str) -> tuple[list[dict], str]:
    """German or English? Run the German model on the first 20 s: on German speech its output has many German
    stopwords (0.2 on the demo memo); on English speech it writes English (ratio 0.0). The English model is no
    judge: it turns German audio into fluent English nonsense with a high English stopword ratio."""
    srv = _stt_server(wav, "auto")  # loaded-once server does the language probe itself
    if srv is not None:
        return srv
    a, sr = wav_samples(wav)
    probe = wav
    if len(a) > sr * 22:
        probe = config.WORK / f"{item_id}.probe.wav"
        probe.write_bytes(wav_bytes(a[: sr * 20], sr))
    de = transcribe(probe, "de")
    is_de = _stop_ratio(" ".join(s["text"] for s in de), _DE_STOP) >= 0.08
    if probe != wav:
        probe.unlink(missing_ok=True)
        if is_de:
            return transcribe(wav, "de"), "de"
    elif is_de:
        return de, "de"
    return transcribe(wav, "en_medium"), "en"


# ---------------------------------------------------------------- OCR (Tesseract)
@functools.lru_cache(maxsize=1)
def ocr_langs() -> str:
    """'deu+eng' when German data is installed, else 'eng'; '' when OCR is off or Tesseract is missing.
    English-only is fine for search: FTS5 folds umlauts (remove_diacritics), the 4B keeps them in the text."""
    if not config.OCR or not shutil.which("tesseract"):
        return ""
    try:
        toks = set(run(["tesseract", "--list-langs"], timeout=10).stdout.decode("utf-8", "ignore").split())
    except (OSError, subprocess.SubprocessError):
        return ""
    return "+".join(lang for lang in ("deu", "eng") if lang in toks)


def _clean(text: str) -> str:
    text = text.replace("\f", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _tesseract(src: str, langs: str, data: bytes | None = None, threads: int | None = None, timeout: float = 30) -> str:
    env = {**os.environ, "OMP_THREAD_LIMIT": str(threads)} if threads else None
    p = subprocess.run(["tesseract", src, "stdout", "-l", langs, "--psm", "3"], input=data, capture_output=True,
                       timeout=timeout, env=env)
    return _clean(p.stdout.decode("utf-8", "ignore")) if p.returncode == 0 else ""


def ocr_image(data: bytes, max_side: int = 2400, timeout: float = 20) -> tuple[str, dict]:
    """One image (photo, scan, rendered page) -> text. Grey, long side <= 2400 px; small images are doubled."""
    langs = ocr_langs()
    if not langs:
        return "", {"engine": "off"}
    t = time.time()
    try:
        img = load_image(data).convert("L")
        if max(img.size) < 1200:
            img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
        img.thumbnail((max_side, max_side))
        buf = io.BytesIO()
        img.save(buf, "PNG")
        text = _tesseract("stdin", langs, buf.getvalue(), timeout=timeout)
    except Exception as e:  # OCR is a helper: never fail an upload over it
        return "", {"engine": "tesseract", "error": str(e)[:200]}
    return text, {"engine": "tesseract", "langs": langs, "chars": len(text), "s": round(time.time() - t, 2)}


def ocr_pdf(path: Path, max_pages: int | None = None, dpi: int = 250) -> tuple[list[str], dict]:
    """Every page of a scanned PDF (up to OCR_MAX_PAGES), rendered grey at 250 dpi, 4 pages at a time."""
    langs = ocr_langs()
    if not langs:
        return [], {"engine": "off"}
    max_pages = max_pages or config.OCR_MAX_PAGES
    t = time.time()
    config.WORK.mkdir(parents=True, exist_ok=True)
    out = config.WORK / f"ocr_{os.getpid()}_{int(t * 1000)}"
    run(["pdftoppm", "-png", "-gray", "-r", str(dpi), "-f", "1", "-l", str(max_pages), str(path), str(out)], timeout=180)
    files = sorted(config.WORK.glob(out.name + "-*.png"), key=lambda f: int(f.stem.rsplit("-", 1)[1]))

    def one(f: Path) -> str:
        try:
            return _tesseract(str(f), langs, threads=1)
        except subprocess.SubprocessError:
            return ""

    try:
        with ThreadPoolExecutor(max_workers=4) as ex:
            texts = list(ex.map(one, files))
    finally:
        for f in files:
            f.unlink(missing_ok=True)
    return texts, {"engine": "tesseract", "langs": langs, "pages": len(texts), "dpi": dpi, "s": round(time.time() - t, 2)}
