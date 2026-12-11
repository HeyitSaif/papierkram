"""Paths and endpoints. Everything is local (127.0.0.1); override with env vars."""
from __future__ import annotations

import os
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent
ROOT = API_DIR.parent

BRAIN = Path(os.environ.get("PAPIERKRAM_BRAIN", ROOT / "data" / "brain")).resolve()
INDEX_DIR = BRAIN / ".index"
DB_PATH = INDEX_DIR / "brain.sqlite"
THUMBS = INDEX_DIR / "thumbs"
WORK = INDEX_DIR / "work"  # wav conversions, page renders
INBOX = BRAIN / "inbox"

CHAT_URL = os.environ.get("PAPIERKRAM_CHAT_URL", "http://127.0.0.1:8080")  # Qwen3.5-4B: chat + vision
EXTRACT_URL = os.environ.get("PAPIERKRAM_EXTRACT_URL", "http://127.0.0.1:8081")  # Qwen3.5-2B: text extraction
IMAGE_EXTRACT_URL = os.environ.get("PAPIERKRAM_IMAGE_EXTRACT_URL", EXTRACT_URL)
EMBED_URL = os.environ.get("PAPIERKRAM_EMBED_URL", "http://127.0.0.1:8090")  # EmbeddingGemma 2
STT_URL = os.environ.get("PAPIERKRAM_STT_URL", "http://127.0.0.1:8091")  # speech server: models loaded once

# Moonshine speech-to-text lives in the model folder's own venv (read only).
MODELS_HOME = Path(os.environ.get("PAPIERKRAM_MODELS_HOME", "/Users/mac/Models/hackathon"))
MOONSHINE_PY = MODELS_HOME / ".venv" / "bin" / "python"
MOONSHINE_CLI = MODELS_HOME / ".venv" / "bin" / "moonshine-voice"
MOONSHINE_MODELS = MODELS_HOME / "moonshine" / "download.moonshine.ai" / "model"

CATEGORIES = ["letters", "bills", "contracts", "ids", "health", "tax", "work", "meetings", "food",
              "travel", "home", "receipts", "photos", "notes", "other"]
KINDS = ["image", "pdf", "audio", "video", "text", "email", "other"]

# Embeddings: EmbeddingGemma 2 returns 768-d. We keep all 768 dims as float32 (see README "Embeddings").
EMBED_DIM = 768

WORKERS = int(os.environ.get("PAPIERKRAM_WORKERS", "2"))

# Tesseract OCR (CPU, ~0.3 s a page): photos and scans are findable by their words within a second of upload,
# and every page of a scanned PDF is read (the 4B vision model reads the image / page 1). PAPIERKRAM_OCR=0 turns it off.
OCR = os.environ.get("PAPIERKRAM_OCR", "1") != "0"
OCR_MAX_PAGES = int(os.environ.get("PAPIERKRAM_OCR_MAX_PAGES", "30"))


def ensure_dirs() -> None:
    for d in (BRAIN, INDEX_DIR, THUMBS, WORK, INBOX):
        d.mkdir(parents=True, exist_ok=True)
