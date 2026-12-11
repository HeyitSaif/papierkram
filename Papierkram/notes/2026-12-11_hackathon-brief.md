# LOCAL HACK — Copernicus Berlin × AMD (Fri 11 Dec 2026)

**Times:** 10:00 check-in · 10:30 AMD workshop (don't skip it) · 12:00–17:00 hacking (5 hours) · 17:15 demos · 19:00 awards.
**Rules:** teams of 4, everyone approved on Luma. The app must run on the device. AMD wants to see **Lemonade** (their local OpenAI-compatible server) and **GAIA** (their agent framework) used. They push their **Ryzen AI NPU**.

---

## How to win (judges are AMD + Copernicus)

1. **Use their stack in a way they can see.** Serve the models through **Lemonade**, and if they lend Ryzen AI laptops, run one model on the **NPU** (FLM/ONNX recipes) and show the Lemonade log. Say "runs on the XDNA2 NPU" on a slide.
2. **Show the demo with Wi-Fi off.** Switch airplane mode on stage. That is the whole point of local AI, and it lands every time.
3. **Show numbers.** Put latency, RAM and model size on screen, for example "the whole stack is 1.1 GB and answers in 300 ms".
4. **Privacy you can feel.** Pick data people would never upload, like letters from the Amt, medical papers, family photos or voice memos.
5. **One demo flow, rehearsed.** Three minutes of pitch and one real run. Record a backup video at 16:30.
6. **Split the work from 12:00:** (1) ingest + embeddings, (2) voice in/out, (3) LLM/agent + tools, (4) UI + pitch.

---

## The 4 ideas (ranked)

### 1. ⭐ "Amt-Pilot": an offline copilot for German paperwork
Snap a photo of a German letter (Finanzamt, Ausländerbehörde, Jobcenter, landlord) and ask out loud in any language: *"What do they want and by when?"* The local vision LLM reads it and explains it in plain words. It pulls out deadlines and the Aktenzeichen, and drafts a German reply. All your letters get indexed, so you can later ask *"where's the letter about my Blue Card?"*
- **Why it wins:** every Berlin judge has had this pain, and the privacy story is obvious (passport numbers and tax IDs never leave the laptop).
- **Stack:** Moonshine STT (en/de) → Inkling-2-Mini-Ora (vision, tool calls) → EmbeddingGemma 2 (letter archive search) → Kokoro TTS for the spoken answer.
- **Tools for GAIA:** `add_calendar_deadline`, `search_letters`, `draft_reply`.

### 2. "Shoebox": one search box for everything on your laptop
Point it at a folder of photos, screenshots, PDFs, voice memos and short videos. **EmbeddingGemma 2 puts text, images, audio and video in the same vector space**, so you can search by meaning across all of them, by voice. One example: *"the whiteboard photo from the pricing meeting"*. Audio is searched natively, without transcribing it first.
- **Why it wins:** it shows off a brand-new model (Oct 2026) and a "wow" cross-modal demo, and it is small (about 700 MB in total).
- **Risk:** it looks like a search demo, so make the UI beautiful.

### 3. "Lecture Buddy": live captions turned into flashcards
Live offline captions (Moonshine streaming), plus photos of the slides. At the end you get a summary, flashcards and a searchable lecture archive. This fits AMD's "helps people study" prompt exactly.

### 4. "Look for me": a voice scene describer for low-vision users
Point the camera at something and ask "what is this? how much? is it expired?". You get a spoken answer, offline. It has heart, but many teams will build it.

**Recommendation:** build **#1, and use #2's archive search inside it.** That is one product with a sharp story.

---

## Model list (what to use and why)

Already downloaded to `~/Models/hackathon/` and tested on your M4 Pro (48 GB):

| Job | Model | Size on disk | Measured here |
|---|---|---|---|
| Embeddings, text | **EmbeddingGemma 2**, Unsloth `UD-Q4_K_XL` | 168 MB | ~20 ms per text (warm), 768d; relevant 0.75 vs irrelevant 0.57 |
| Embeddings, text (higher precision) | EmbeddingGemma 2 `Q8_0` | 296 MB | Q4 vs Q8 vectors agree at cosine 0.993–0.997, so Q4 is enough |
| Embeddings, images/video/audio | EmbeddingGemma 2 `mmproj-Q8_0` | 529 MB | ~140 ms per image; text→image search picks the right image |
| Speech-to-text, fastest | **Moonshine tiny-streaming-en** | 43 MB | 6 s clip in 0.46 s, including load; one small slip ("needing" for "meeting") |
| Speech-to-text, accurate | Moonshine medium-streaming-en | 267 MB | 1.4 s, perfect transcript |
| Speech-to-text, German | Moonshine small-streaming-de | 117 MB | 0.5 s, perfect transcript |
| LLM + vision + tools | **Inkling-2-Mini-Ora 2.4bpw** (Ora-compressed 26B MoE) | 7.2 GB + 0.6 GB vision | read a German Finanzamt letter correctly (deadline + Aktenzeichen); identified an image's colour; **~10 tokens/s generating, ~36 tokens/s reading the prompt**, 9.3 GB RAM. Too slow for quick spoken turns, so use it for reading letters and a small model (Gemma-4-E2B) for chat |

### Wider menu (not downloaded)

**Embeddings**
- `google/embeddinggemma-2` full BF16 (1.5 GB). Use it to check accuracy against the GGUF.
- `litert-community/embeddinggemma-2-text-vision-440m-litert-lm` and `-text-270m-` are already split by modality (on-device/mobile).
- `mlx-community/embeddinggemma-2-nvfp4` / `-8bit` for Apple MLX.
- `FastFlowLM/Embedding-Gemma-300M-NPU2` is EmbeddingGemma v1 **compiled for the AMD NPU** (via Lemonade's FLM recipe). Use it if you get a Ryzen AI laptop.
- **MRL tip:** cut vectors to 256d and re-normalize. That is 3× less storage for roughly 1 point of quality. Never run it in fp16 (it produces NaNs); use bf16 or fp32.

**Speech-to-text**
- `moonshine tiny` (non-streaming, en), `base-en`, `small-streaming-en` are in between the sizes above.
- **NVIDIA Parakeet-TDT-0.6B v3**: 26 languages, about 6000× real-time on a GPU, top of the open ASR leaderboard for its size.
- **Whisper-Large-v3-Turbo** through **Lemonade** (whisper.cpp backend, runs on the NPU on Ryzen AI). Use this to show AMD you used their stack.
- IBM granite-5.0-470m-turboctc is English-only and extremely fast. Qwen3-ASR-1.7B has the best accuracy of the small models.

**Text-to-speech:** **Kokoro v1** (Lemonade has it built in as `lemonade run kokoro-v1`; Moonshine also bundles Kokoro and Piper voices: `moonshine-voice tts`).

**Small LLMs**
- `Gemma-4-E2B-it-GGUF` is Lemonade's default and the fastest sensible chat and tool model.
- `Qwen3-0.6B-GGUF` is tiny, for routing and classification.
- **Ora Computing's compressed models** (all on `huggingface.co/oracomputing`):
  - **Inkling-2-Mini-Ora** 2.4 / 2.6 bpw (7.8 / 8.5 GB). Apache-2.0, open, vision + tool use. ← downloaded
  - Qwen4-35B-A3B-Ora 2.6 bpw (23 GB, 2.1% accuracy drop). Strongest of them, but your disk has only about 30 GB free.
  - Qwen3.8-27B-OQ3 (10.5 GB, 4.5% drop).
  - OraQwen3-Omni-20B-A3B (GGUF/INT4). An "omni" model that takes audio and images directly.
  - Qwen3.5-9B-GGUF (OraQuant, 3.2–5.7 GB). **Gated and for evaluation only, no commercial use.** You must request access on Hugging Face.
  - Qwen3-4B-ORA-W3 (2.2 GB, vLLM only, so not for a Mac).

**Image generation on the AMD NPU:** Lemonade's `ryzenai-sd` recipe (SD 1.5, SDXL-Turbo variants, SD 3.5 medium). It only matters if you have a Ryzen AI machine.

---

## Fastest kernels: what "best performance" means on each machine

- **Your Mac (M4 Pro):** llama.cpp with Metal, flash attention on (`-fa on`), the whole model on the GPU (the default), and batch = ubatch = context for embeddings. That is already set in `start_embed.sh` and `start_llm.sh`. MLX is the alternative and is about as fast.
- **AMD Ryzen AI laptop:** Lemonade. LLMs use the `flm` (FastFlowLM) recipe on the NPU, or `llamacpp` with Vulkan/ROCm on the iGPU. Whisper uses the `whispercpp` NPU backend. Run `lemonade` to see the recipes that machine supports.
- **Quantization rule of thumb:** for embedders Q4_K_XL is fine for the text part, but keep the vision projector at Q8. For LLMs, Ora's 2.4–2.6 bpw keeps about 96–98% of the original's accuracy, where a plain IQ2 drops much more.

---

## Commands

```bash
cd ~/Models/hackathon
./start_embed.sh            # embeddings server on 127.0.0.1:8090
./start_llm.sh              # Ora Inkling-2-Mini on 127.0.0.1:8080 (OpenAI API, vision + tools)
./stt.sh audio/en.wav tiny  # or: medium | de
.venv/bin/moonshine-voice mic --language en      # live captions from the mic
.venv/bin/python -I scripts/embed_test.py embeddinggemma-2   # text + image search self-test
```

Image embedding through llama-server: get the marker from `GET /props` → `media_marker`, then
`POST /embeddings {"content":[{"prompt_string": caption + MARKER, "multimodal_data":[<base64 image>]}]}`.
Text: `POST /v1/embeddings {"input": "task: search result | query: ..."}`; documents use `"title: none | text: ..."`.

**Lemonade on this Mac:** the Homebrew install needs your password, so run `brew install lemonade-server` yourself in a terminal.

## Bring
Laptop + charger, a power strip, headphones with a mic (the venue will be loud), phone for photos of test letters (blank out real data), 5–10 sample German letters and photos **prepared tonight**, HDMI/USB-C adapter.
