"""Text out of a file, on this machine: pdftotext for PDFs with a text layer, Tesseract (German) for scans and
photos, the email module for .eml, plain reads for text. Returns one string per page."""
from __future__ import annotations

import email
import email.policy
import mimetypes
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config

KIND = {".pdf": "pdf", ".png": "image", ".jpg": "image", ".jpeg": "image", ".tif": "image", ".tiff": "image",
        ".eml": "email", ".txt": "text", ".md": "text", ".csv": "text", ".json": "text",
        ".m4a": "audio", ".wav": "audio", ".mp3": "audio", ".mp4": "video", ".mov": "video"}


def kind_of(name: str) -> str:
    return KIND.get(Path(name).suffix.lower(), "other")


def mime_of(name: str) -> str:
    if name.lower().endswith(".eml"):
        return "message/rfc822"
    if name.lower().endswith(".md"):
        return "text/markdown"
    return mimetypes.guess_type(name)[0] or "application/octet-stream"


def _run(cmd: list[str], timeout: int = 120) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def ocr_image(path: Path) -> str:
    return _run(["tesseract", str(path), "-", "-l", "deu+eng", "--psm", "4"])


def pdf_pages(path: Path) -> tuple[list[str], bool]:
    txt = _run(["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"])
    pages = txt.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    if sum(len(p.strip()) for p in pages) > 40:
        return [_tidy(p) for p in pages], False
    # image-only PDF: render the pages and read them
    tmp = Path(tempfile.mkdtemp(dir=_work()))
    try:
        _run(["pdftoppm", "-r", "150", "-gray", "-l", str(config.OCR_MAX_PAGES), "-png", str(path), str(tmp / "p")], timeout=300)
        out = [ocr_image(p) for p in sorted(tmp.glob("p*.png"))]
        return [_tidy(p) for p in out], True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


OCR_FIX = [(re.compile(r"(?<=[a-zäöü])stra[RBf8]e\b"), "straße"), (re.compile(r"\bVerf(?:ii|ti|u)gung\b"), "Verfügung"),
           (re.compile(r"(?<=Wand)flache\b"), "fläche")]


def _tidy(s: str) -> str:
    for rx, rep in OCR_FIX:
        s = rx.sub(rep, s)
    lines = [" ".join(l.split()) for l in s.splitlines()]
    out, blank = [], False
    for l in lines:
        if not l:
            if not blank:
                out.append("")
            blank = True
        else:
            out.append(l)
            blank = False
    return "\n".join(out).strip()


def _work() -> Path:
    config.WORK.mkdir(parents=True, exist_ok=True)
    return config.WORK


def extract(path: Path) -> dict:
    k = kind_of(path.name)
    res: dict = {"kind": k, "mime": mime_of(path.name), "pages": [], "ocr": False, "email": None}
    if k == "pdf":
        res["pages"], res["ocr"] = pdf_pages(path)
    elif k == "image":
        res["pages"], res["ocr"] = [_tidy(ocr_image(path))], True
    elif k == "email":
        msg = email.message_from_bytes(path.read_bytes(), policy=email.policy.default)
        body = msg.get_body(preferencelist=("plain", "html"))
        text = body.get_content() if body else ""
        res["email"] = {"from": str(msg["From"] or ""), "to": str(msg["To"] or ""), "subject": str(msg["Subject"] or ""),
                        "date": str(msg["Date"] or ""), "in_reply_to": str(msg["In-Reply-To"] or "")}
        res["pages"] = [_tidy(f"Von: {msg['From']}\nAn: {msg['To']}\nBetreff: {msg['Subject']}\n\n{text}")]
    elif k == "text":
        res["pages"] = [_tidy(path.read_text(encoding="utf-8", errors="replace"))]
    return res
