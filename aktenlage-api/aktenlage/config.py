"""Settings. Everything is local; override with environment variables. One switch decides where the data lives:
MONGODB_URI (the container on this machine, the firm's own server, or an Atlas cluster for development)."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

LOCAL_URI = os.environ.get("AKTENLAGE_LOCAL_URI", "mongodb://127.0.0.1:27018/?directConnection=true")


def _atlas_uri() -> str | None:
    """The Atlas development cluster's URI from .env.atlas (git-ignored, mode 600). Never printed."""
    if os.environ.get("AKTENLAGE_ATLAS_URI"):
        return os.environ["AKTENLAGE_ATLAS_URI"]
    f = ROOT / ".env.atlas"
    if f.exists():
        for line in f.read_text().splitlines():
            if line.startswith("MONGODB_URI="):
                return line.split("=", 1)[1].strip()
    return None


# Two targets, same code: the firm's own server (here: the container on this Mac) or an Atlas cluster.
TARGETS = {
    "local": {"uri": LOCAL_URI, "label": "Self-hosted", "where": "127.0.0.1:27018 · this machine", "cloud": False},
    "atlas": {"uri": _atlas_uri(), "label": "MongoDB Atlas", "where": "AWS Frankfurt · EU", "cloud": True},
}
TARGET = os.environ.get("AKTENLAGE_TARGET", "atlas" if TARGETS["atlas"]["uri"] else "local")
MONGODB_URI = os.environ.get("MONGODB_URI") or TARGETS[TARGET]["uri"]
MONGODB_DB = os.environ.get("MONGODB_DB", "aktenlage")
ORG = os.environ.get("AKTENLAGE_ORG", "kanzlei-hartmann")

CHAT_URL = os.environ.get("AKTENLAGE_CHAT_URL", "http://127.0.0.1:8181")   # qwen-local (llama.cpp, OpenAI-compatible)
CHAT_MODEL = os.environ.get("AKTENLAGE_CHAT_MODEL", "qwen4-35b-a3b-ora")
EMBED_URL = os.environ.get("AKTENLAGE_EMBED_URL", "http://127.0.0.1:8090")  # EmbeddingGemma 300M, 768-d
EMBED_MODEL = "embeddinggemma-300m@768"
EMBED_DIM = 768

# Client-side field level encryption: the master key is a file outside the repo and outside the database volume.
KMS_KEY_PATH = Path(os.environ.get("AKTENLAGE_KMS_KEY", Path.home() / ".aktenlage" / "master.key"))

CORPUS = Path(os.environ.get("AKTENLAGE_CORPUS", ROOT / "corpus")).resolve()
WORK = Path(os.environ.get("AKTENLAGE_WORK", ROOT / "data" / "aktenlage-work")).resolve()

OCR_MAX_PAGES = int(os.environ.get("AKTENLAGE_OCR_MAX_PAGES", "30"))
WORKERS = int(os.environ.get("AKTENLAGE_WORKERS", "4"))
CHUNK_CHARS = 1100   # the embedding server's slot holds 512 tokens; ~1100 German characters stay below that

ORGS = {
    "kanzlei-hartmann": {"name": "Kanzlei Hartmann", "kind": "law", "host": "kanzlei-srv01"},
    "praxis-dr-krueger": {"name": "Praxis Dr. Krüger", "kind": "practice", "host": "praxis-srv01"},
}
# Demo users (the X-Acting-As header switches between them; a demo switch, not authentication)
USERS = {
    "dr.hartmann": {"name": "Dr. Johanna Hartmann", "org": "kanzlei-hartmann", "initials": "JH"},
    "ra.brenner": {"name": "RA Lukas Brenner", "org": "kanzlei-hartmann", "initials": "LB"},
    "refa.lang": {"name": "ReFa Miriam Lang", "org": "kanzlei-hartmann", "initials": "ML"},
    "dr.krueger": {"name": "Dr. Anna Krüger", "org": "praxis-dr-krueger", "initials": "AK"},
}
DEFAULT_USER = {"kanzlei-hartmann": "dr.hartmann", "praxis-dr-krueger": "dr.krueger"}
