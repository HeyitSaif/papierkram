"""Speech-to-text (Moonshine) quick-win benchmark.
Run with: models/.venv/bin/python -I notes/agy-optimisation-2026-12-11/bench_stt.py
Measures:
  1. Current auto-detect (full DE transcription on EN audio before running EN model)
  2. Fast-probe auto-detect (DE transcription on first 5s only for language detection)
  3. Memory footprint via footprint -p <self> (single model vs both loaded)
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DIR = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path(os.environ.get("PAPIERKRAM_MODELS_HOME", pathlib.Path.home() / "Models" / "hackathon"))
MOON = HOME / "moonshine" / "download.moonshine.ai" / "model"

AUDIO_FILES = [
    ("de_finanzamt", ROOT / "demo-data" / "2026-12-08_sprachnotiz_finanzamt.m4a"),
    ("en_weekend", ROOT / "demo-data" / "2026-12-09_voice_memo_weekend_ideas.m4a"),
    ("de_arzt", ROOT / "demo-data-plus" / "2026-12-10_diktat_hausarzt_mustermann.m4a"),
    ("de_mandant", ROOT / "demo-data-plus" / "2026-12-10_mandantengespraech_schneider.m4a"),
]

_DE_STOP = {"und", "der", "die", "das", "ich", "nicht", "ist", "ein", "eine", "mit", "sie", "zu", "den", "von",
            "für", "auf", "es", "wir", "habe", "bitte"}


def is_german(text: str) -> bool:
    words = re.findall(r"\w+", text.lower())
    return sum(w in _DE_STOP for w in words) / max(len(words), 1) >= 0.08


def fp_mb() -> str:
    out = subprocess.check_output(["footprint", "-p", str(os.getpid())], text=True, stderr=subprocess.STDOUT)
    for ln in out.splitlines():
        if "phys_footprint:" in ln:
            return ln.strip()
    return ""


def inner(name: str) -> str:
    return str(sorted(p for p in (MOON / name).glob("*/") if p.is_dir())[0])


def to_wav(src: pathlib.Path, dst: pathlib.Path) -> float:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ar", "16000", "-ac", "1", str(dst)], check=True)
    import wave
    with wave.open(str(dst), "rb") as w:
        return round(w.getnframes() / w.getframerate(), 2)


def main():
    from moonshine_voice.moonshine_api import ModelArch
    from moonshine_voice.transcriber import Transcriber
    from moonshine_voice.utils import load_wav_file

    wavs = []
    try:
        for tag, src in AUDIO_FILES:
            if not src.exists():
                continue
            dst = DIR / f"tmp_{tag}.wav"
            dur = to_wav(src, dst)
            wavs.append((tag, dst, dur))

        t0 = time.perf_counter()
        de_model = Transcriber(model_path=inner("small-streaming-de"), model_arch=ModelArch(4))
        t_de_load = round(time.perf_counter() - t0, 2)
        fp_de = fp_mb()

        t0 = time.perf_counter()
        en_model = Transcriber(model_path=inner("medium-streaming-en"), model_arch=ModelArch(5))
        t_en_load = round(time.perf_counter() - t0, 2)
        fp_both = fp_mb()

        print(f"LOAD: de={t_de_load}s ({fp_de}) | +en={t_en_load}s ({fp_both})", flush=True)

        # Warmup
        a0, sr0 = load_wav_file(str(wavs[0][1]))
        de_model.transcribe_without_streaming(a0[: sr0 * 2], sr0)
        en_model.transcribe_without_streaming(a0[: sr0 * 2], sr0)

        results = []
        for tag, dst, dur in wavs:
            audio, sr = load_wav_file(str(dst))

            # Current auto: full DE, then full EN if not DE
            t0 = time.perf_counter()
            tr_de = de_model.transcribe_without_streaming(audio, sr)
            de_text = " ".join((l.text or "").strip() for l in tr_de.lines if (l.text or "").strip())
            if is_german(de_text):
                lang_cur, txt_cur = "de", de_text
            else:
                tr_en = en_model.transcribe_without_streaming(audio, sr)
                lang_cur = "en"
                txt_cur = " ".join((l.text or "").strip() for l in tr_en.lines if (l.text or "").strip())
            t_cur = round(time.perf_counter() - t0, 3)

            # Fast probe: first 5s DE probe; if DE -> transcribe full DE (or keep rest); if EN -> run EN directly!
            t0 = time.perf_counter()
            probe_n = min(len(audio), sr * 5)
            tr_p = de_model.transcribe_without_streaming(audio[:probe_n], sr)
            p_text = " ".join((l.text or "").strip() for l in tr_p.lines if (l.text or "").strip())
            if is_german(p_text):
                if len(audio) > probe_n:
                    tr_full = de_model.transcribe_without_streaming(audio, sr)
                    txt_fast = " ".join((l.text or "").strip() for l in tr_full.lines if (l.text or "").strip())
                else:
                    txt_fast = p_text
                lang_fast = "de"
            else:
                tr_en = en_model.transcribe_without_streaming(audio, sr)
                lang_fast = "en"
                txt_fast = " ".join((l.text or "").strip() for l in tr_en.lines if (l.text or "").strip())
            t_fast = round(time.perf_counter() - t0, 3)

            row = {
                "tag": tag, "dur_s": dur,
                "cur_lang": lang_cur, "cur_s": t_cur,
                "fast_lang": lang_fast, "fast_s": t_fast,
                "same_text": txt_cur == txt_fast,
                "words": len(txt_cur.split()),
            }
            results.append(row)
            print("STT_ROW:", json.dumps(row), flush=True)

        print("STT_AFTER_FP:", fp_mb(), flush=True)
    finally:
        for _, dst, _ in wavs:
            dst.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
