# Local AI Stack Optimisation Report — Papierkram (LOCAL HACK Berlin × AMD)

**Date:** 2026-12-11  
**Hardware:** Apple M4 Pro, 48 GB unified memory, macOS 15, llama.cpp 1.1.1 (Metal, Flash Attention)  
**Status:** In progress — updating continuously as experiments complete.

---

## Live Stack Baseline (Measured before experiments)

Measured via `footprint -p <pid>` on the running demo stack (untouched):

| Port | Role | Current Model / Config | `phys_footprint` | `phys_footprint_peak` | Mapped Weights | Key Memory Driver |
|---:|---|---|---:|---:|---:|---|
| 8080 | Chat + Vision | Qwen3.5-4B Q4_K_M MTP + mmproj F16, `-np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-draft-n-max 2` | **9,640 MB** | 10 GB | 2,652 MB | 7.5 GB `MALLOC_LARGE` prompt cache (`--cache-ram` default 8192 MiB, `-ctxcp 32`) + 1.76 GB GPU VM |
| 8081 | Extraction | Qwen3.5-2B Q4_K_M MTP + **mmproj F16**, `-np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-draft-n-max 2` | **2,733 MB** | 2,807 MB | 1,248 MB | 637 MB unused `mmproj-F16.gguf` + 1.29 GB `MALLOC_LARGE` prompt cache + oversized 2×16k KV |
| 8090 | Embeddings | EmbeddingGemma 2 UD-Q4_K_XL + mmproj Q8, `-c 8192 -b 8192 -ub 8192` | **917 MB** | 927 MB | 88 MB | 529 MB mmproj + 8192 compute buffer |
| 8091 | Speech-to-Text | Moonshine small-de + medium-en (loaded once) | **614 MB** | 662 MB | — | Both models resident |
| **Total AI Stack** | | | **13,904 MB (13.6 GiB)** | — | **~4.0 GB** | |

---

## 1. Experiment Results Table (updating live)

### 1A. Chat Server (8080 → tested on spare port 8083 + web copy 3001)

| Config | Key Flags (diff vs baseline) | Runs | Idle FP | After FP | Peak FP | Median (s) | Slowest (s) | Avg 1st Tool (s) | Checks | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `live_8080` (untouched) | baseline after hours of use (`--cache-ram 8192`, `-ctxcp 32` defaults) | — | — | **9,640 MB** | 10 GB | 6.4* | 11.2* | 2.6* | 80/80* | *Prior bench on idle Mac; 7.5 GB MALLOC heap |
| `chat_base` | exact `start_llm_chat.sh` flags | 2 | 1,851 MB | 4,181 MB | 4,277 MB | 14.78 | 24.96 | 6.44 | 78/80 | Contended with live 8081 activity during run; heap grew to 2,187 MB in 2 runs |
| `chat_base_1r` | exact `start_llm_chat.sh` flags | 1 | 1,851 MB | 3,334 MB | 3,337 MB | 12.91 | 20.14 | 5.37 | 40/40 | Early contention on q6 (24 tok/s); heap 1,330 MB in 1 run |
| `chat_cram2048_cp8` | `--cache-ram 2048 -ctxcp 8` | 1 | 1,764 MB | 2,936 MB | 2,992 MB | 10.21 | 11.63 | 4.51 | 39/40 | Q5/Q6 fast (ft 3.75s / 1.37s); heap 951 MB |
| **`chat_cram1024_cp8`** | **`--cache-ram 1024 -ctxcp 8`** | **1** | **1,796 MB** | **2,887 MB** | **2,962 MB** | **7.99** | **11.66** | **4.16** | **40/40** | **Sweet spot so far: Q5/Q6 ft 3.40s / 1.36s; heap capped at 912 MB (vs 7.5 GB live!)** |
| `chat_cram512_cp4` | `--cache-ram 512 -ctxcp 4` | 1 | 1,793 MB | 2,509 MB | 2,652 MB | 11.29 | 16.52 | 7.02 | 39/40 | Cliff! Evicts checkpoints → Q5/Q6 ft spike to 9.07s / 9.45s (5,377 tok re-prefill) |
| `chat_cram0_nocacheidle` | `--cache-ram 0 -ctxcp 4` | 1 | 1,780 MB | 2,123 MB | 2,126 MB | 9.50 | 16.16 | 6.12 | 40/40 | Smallest FP (2.12 GB), but Q5/Q6 ft 8.00s / 8.49s (5,080 tok re-prefill) |
| `chat_b2048_ub512` | `-b 2048 -ub 512 --cache-ram 1024 -ctxcp 8` | 1 | 1,825 MB | 2,648 MB | 2,871 MB | 7.59 | 10.81 | 3.66 | 40/40 | Saves 239 MB vs `-b 4096 -ub 2048` and faster (total 45.5s vs 50.0s) |
| `chat_np1_b2048_ub512` | `-np 1 -c 16384 -b 2048 -ub 512 --cache-ram 1024 -ctxcp 8` | 1 | 1,361 MB | 2,203 MB | 2,424 MB | 8.21 | 11.09 | 3.71 | 39/40 | Saves 445 MB vs `-np 2` q8, but loses concurrent chat+vision |
| `chat_kv_q4` | `-ctk q4_0 -ctv q4_0 -b 2048 -ub 512 --cache-ram 1024 -ctxcp 8` | 1 | 1,498 MB | 2,299 MB | 2,538 MB | 7.61 | 10.20 | 3.67 | 40/40 | Saves 349 MB vs q8_0, fastest total (44.6s), 40/40 checks |
| `chat_kv_f16` | `-ctk f16 -ctv f16 -b 2048 -ub 512 --cache-ram 1024 -ctxcp 8` | 1 | 2,231 MB | 3,259 MB | 3,347 MB | 7.59 | 13.89 | 4.21 | 40/40 | +960 MB vs q4_0 and slower Q4 (larger checkpoints evict cache) |
| `chat_kvu_12k_ub1024` | `-kvu --kv-unified-per-slot 12288 -b 2048 -ub 1024 --cache-ram 1024 -ctxcp 8` | 1 | 1,551 MB | 2,259 MB | 2,573 MB | 7.72 | 10.67 | 3.47 | 40/40 | Unified KV pool (24k shared across 2 slots), heap 575 MB, 40/40 |

### 1B. Extraction Server & Ingest (8081 → tested on spare port 8084)

*(pending)*

### 1C. Embeddings (8090 → spare port 8085) & STT (8091 → spare port 8086)

*(pending)*
