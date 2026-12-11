"""EmbeddingGemma 2 benchmark on spare port 8085.
Measures: query latency (1 text), batch-64 text latency, and image embedding latency.
"""
from __future__ import annotations

import base64
import io
import json
import pathlib
import statistics
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
IMG_PATH = ROOT / "demo-data" / "2026-11-28_brief_finanzamt_erinnerung.png"


def post(url: str, body: dict) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"content-type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def main():
    base = sys.argv[1].rstrip("/")
    has_mm = sys.argv[2] == "1"

    # Warmup
    post(f"{base}/v1/embeddings", {"input": ["task: search result | query: Finanzamt Steuer"]})

    # 1. Single search query latency (10 runs)
    q_ms = []
    for q in [
        "Finanzamt Einkommensteuer Frist",
        "vegan dishes under 12 euros",
        "Stromrechnung Dezember",
        "Hausverwaltung Nebenkosten Heizung",
        "Ausländerbehörde Termin",
    ] * 2:
        t0 = time.perf_counter()
        post(f"{base}/v1/embeddings", {"input": [f"task: search result | query: {q}"]})
        q_ms.append((time.perf_counter() - t0) * 1000)

    # 2. Batch of 64 doc texts (typical ingest chunks)
    batch64 = [
        f"title: Document {i} | text: Finanzamt Berlin-Mitte Erinnerung Einkommensteuererklärung 2025 Frist 15.01.2027 Betrag 186.40 EUR"
        for i in range(64)
    ]
    b_ms = []
    for _ in range(3):
        t0 = time.perf_counter()
        res = post(f"{base}/v1/embeddings", {"input": batch64})
        assert len(res["data"]) == 64
        b_ms.append((time.perf_counter() - t0) * 1000)

    # 3. Image embedding (if mmproj enabled)
    img_ms = []
    if has_mm:
        marker = json.loads(urllib.request.urlopen(f"{base}/props", timeout=10).read().decode())["media_marker"]
        img_b64 = base64.b64encode(IMG_PATH.read_bytes()).decode()
        for _ in range(3):
            t0 = time.perf_counter()
            post(f"{base}/embeddings", {
                "content": [{"prompt_string": "title: none | text: " + marker, "multimodal_data": [img_b64]}]
            })
            img_ms.append((time.perf_counter() - t0) * 1000)

    out = {
        "query_median_ms": round(statistics.median(q_ms), 2),
        "batch64_median_ms": round(statistics.median(b_ms), 1),
        "batch64_ms_per_text": round(statistics.median(b_ms) / 64, 2),
        "image_median_ms": round(statistics.median(img_ms), 1) if img_ms else None,
    }
    print("EMBED_SUMMARY:", json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
