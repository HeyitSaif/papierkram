# Papierkram Local Inference & Prompt Optimisation Report

**Hardware / Build:** Apple M4 Pro (10P + 4E cores, 48 GB unified RAM), `llama-server` 1.1.1 (build 12977, Metal).  
**Already landed (checked in HEAD `8f46228`):** `c496dc2` server flags, `9614e07` language note move, `fc74108` Moonshine `_lang_of` EN-stopword rule + `checked_title()` prompt-leak guard.  
**Audit method:** Static code review + measured timings/logs from [srv_final_q4_mtp4_2r.log](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/srv_final_q4_mtp4_2r.log), [ext_srv_ext_mtp3_2call_par_c1.log](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/ext_srv_ext_mtp3_2call_par_c1.log), [ext_srv_ext_np4_2call_c4.log](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/ext_srv_ext_np4_2call_c4.log), and [REPORT.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/REPORT.md). Zero files edited.

---

## Ranked Priority Table (Ordered by Demo Gain Before 16:30 Freeze)

| Rank | Area | File(s) | Exact Change | Expected Gain (ms / GB / quality) | Risk | Est. Time |
|---:|---|---|---|---|---|---:|
| **1** | Cache prefix + Bubble cap | [route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts) | Fix 3 remaining KV-cache breaks after `9614e07`: (a) make `toModelOutput` pure (remove `ctx.lang`/`ctx.voice`/`ctx.userText`/`today()`), (b) replay stable per-message notes (`noteCache`) so Turn `k` doesn't vanish on Turn `k+1`, (c) static `SYSTEM` for web/bubble/voice + `maxOutputTokens: 220` for bubble | **-2.5 to -6.5 s** on Turn 2+ & every DE↔EN switch; **-2.8 s** switching web↔bubble; fixes bubble >3 sentences | Low (verify with `model_bench.py`) | 10 min |
| **2** | Concurrent chat + 16-file ingest | [start_llm_chat.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/start_llm_chat.sh), [start_llm_extract.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/start_llm_extract.sh), [ingest.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py), [extract.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py) | `:8080`: `--cache-ram 2048`, `--reasoning off`, drop dead `--swa-full`, `-t 6 -tb 8 --prio 1`; **cap `_vision` to `Semaphore(1)` + `"cache_prompt": False`**. `:8081`: **`-np 4 -kvu --kv-unified-per-slot 6144`**, `-t 4 -tb 6 --poll 0 --prio -1` | Eliminates **3.6–9 s** chat stalls during ingest; **-43% bulk 16-file ingest time** (`~70→~40 s`); stops `:8080` cache evictions (`+0.3 GB` on `:8081`, `+0.5–1.0 GB` peak cap on `:8080`) | Very low | 5 min |
| **3** | Shorter 4B prompt + tools | [route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts) | Trim `SYSTEM` + 8 tool schemas from **1,929 → ~1,200 tok** (-38%), add explicit party-attribution + date-grounding + single length rule | **-1.0 to -1.2 s** cold Turn 1 prefill; fewer date/party/length errors; +730 tok ctx headroom | Medium (must re-run `model_bench.py` once) | 10 min |
| **4** | `/ask` attribution & grounding | [manage.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py), [understand.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/understand.py) | Structured text facts (drop `json.dumps` & internal `id`), add `Today` + speaker/party attribution + date/STT rules, pull top-3 + 2 linked files (1,200 chars each) on `SYNTH_Q`, reuse `AsyncClient` + `"cache_prompt": False`, reuse stored chunks in `_passages()` | Fixes Baufix client-vs-opponent mix-up; includes court order + team note; **-1.2 to -2.0 s** on synthesis `/ask` (~7.5 s → ~5.5 s); zero `:8080` cache pollution | Low | 10 min |
| **5** | Ingest wasted model/OCR calls | [ingest.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py), [media.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/media.py) | (a) Stop re-running Tesseract in `process()` when `ingest_bytes` already ran it; (b) skip `:8090` `embed.media()` on text-layer PDFs; (c) vision `max_side=1120` (from `1536`); (d) batch step-8 text+chunk embeds into 1 call; (e) overlap audio embed + STT | **-1.2 to -1.5 s** per photo/scan (`:8080` GPU time -35%); **-0.6 s** per text PDF upload (~5 s/batch); **-0.5 to -1.2 s** per audio file | Low | 10 min |
| **6** | `extract.py` 2B prompt, leaks & split | [extract.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py) | Remove `"Steuer, tax, Finanzamt, tax office"` example from `keywords`; expand `_PROMPT_NAMES` with English terms; `questions` 5→3, `keywords` 15→10, `items` 40→30 + skip `items` when no price pattern; balance `CARD`/`DETAIL` split (or adaptive `one_call` when queue > 0); cap doc text at 8,000 chars | **-0.8 to -1.3 s/file** single-drop; **-40% total `:8081` prefill** in bulk; eliminates keyword leak on bad audio; stops train-ticket deadline noise | Low (re-check 11-doc bench) | 10 min |
| **7** | Double `/context` + warm-up + STT fallback | [route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts), [up.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/scripts/up.sh), [media.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/media.py) | Fetch only `linked` IDs on `SYNTHESIS` (stop re-fetching `top`); warm `/api/chat` in `up.sh`; mirror `fc74108` `_lang_of` in `media.py` L224 fallback | **-1.5 to -2.5 s** on live Q1 cold start; cuts redundant `/context` work in half | Negligible | 5 min |

---

## 1. `llama-server` Flags & Slots (`:8080` and `:8081` Under Concurrent Chat + 16-File Ingest)

### What Breaks Today Under Concurrent Use
1. **`:8080` slot starvation & cache thrashing:** [config.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/config.py#L36) runs `WORKERS=2`, and [ingest.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L196-L234) has **no concurrency limit on `_vision()`**. When 2 workers hit `:8080` with images at the same time, **both `-np 2` slots are occupied by vision OCR** → live chat queues for 3.6–9 s, and `vision_transcribe()` (missing `"cache_prompt": False`) overwrites `--cache-ram 1024`, evicting chat checkpoints (measured at **463.4 MiB** for one 9.4k-token chat slot in [srv_final_q4_mtp4_2r.log](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/srv_final_q4_mtp4_2r.log#L145)).
2. **`:8081` 4-to-2 slot mismatch:** [extract.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L228-L237) now launches `card` + `details` **in parallel** (2 requests/worker × 2 workers = **4 concurrent calls**), while [start_llm_extract.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/start_llm_extract.sh#L10) only has **`-np 2`** → workers constantly queue behind each other and thrash the 2 slots.
3. **Dead/deprecated flags & CPU thread contention:** Both servers log `W swa_full is not supported by this model, it will be disabled` (Qwen3.5 uses Gated DeltaNet recurrent layers, not SWA) and `W Setting 'enable_thinking' via --chat-template-kwargs is deprecated`. Both spawn 10 CPU threads with default `--poll 50` busy-waiting, competing with Moonshine STT (`:8091`) and Tesseract CPU OCR during ingest.

### Exact Parameter Audit (All 11 Knobs)

| Parameter | `:8080` (Qwen3.5-4B Chat+Vision) | `:8081` (Qwen3.5-2B Extract) | Why (Verified on Build 12977 / M4 Pro) |
|---|---|---|---|
| **Slots & Ctx** | `-np 2 -kvu --kv-unified-per-slot 12288` *(pool 24k)* + `Semaphore(1)` on `_vision` | **`-np 4 -kvu --kv-unified-per-slot 6144`** *(pool 24k)* | `:8080`: guarantees 1 slot is always free for chat while ≤1 vision runs. `:8081`: matches `2 workers × 2 calls` (or `4 workers × 1 call`), **+293 MB** only, **70.1 s → 34–40 s** bulk. |
| **KV Quant** | Keep `-ctk q4_0 -ctv q4_0` | Keep `-ctk q4_0 -ctv q4_0` | Measured **80/80** chat & **103/110** extract, saves ~350 MB vs `q8_0`, keeps checkpoints smaller inside `--cache-ram`. Never mix K/V types (`MODELS_READY.md` L47). |
| **Batch / uBatch** | Keep `-b 2048 -ub 512` | Keep `-b 2048 -ub 512` | Measured faster + `-239 MB` compute buffer vs `4096/2048`; `-ub 512` has identical vision latency (`3.61 s`). |
| **MTP Draft** | Keep `--spec-type draft-mtp --spec-draft-n-max 4` *(drop to `3` if heavy chat+vision overlap)* | Keep `--spec-type draft-mtp --spec-draft-n-max 3` | `:8080` single chat hits 90–94% tool-call acceptance (109 tok/s) at `4`; `:8081` parallel slots already proved `3` beats `4` (`46.1 s` vs `47.7 s`). |
| **Prompt Cache (`--cache-ram`, `-ctxcp`, `cache_prompt`)** | **`--cache-ram 2048 -ctxcp 8`**; send **`"cache_prompt": false`** on `vision_transcribe` & `/ask` & `/due-soon?advice=1` | Keep `--cache-ram 512 -ctxcp 4`; keep `"cache_prompt": true` (default) | `:8080` 6-turn slot hit `463 MiB` and evicted at `1024`; `2048` eliminates eviction cliffs on 48 GB Mac while staying 4× below 8 GB default. Disabling `cache_prompt` on one-shots protects chat cache. |
| **`--cache-reuse`** | **Omit** (disabled by server when `--mmproj` loaded) | **Omit** (measured `53.5 s` vs `51.4 s` — zero gain) | Qwen3.5 hybrid Gated DeltaNet recurrent state cannot KV-shift; exact prefix cache (`--cache-prompt`, default on) already reuses the full prefix. |
| **Flash Attention** | Keep `-fa on` | Keep `-fa on` | Required for quantized KV (`q4_0`) and optimal Metal prefill/decode. |
| **SWA / Reasoning** | **Remove `--swa-full`**; replace `--chat-template-kwargs` with **`--reasoning off`** | **Remove `--swa-full`**; replace `--chat-template-kwargs` with **`--reasoning off`** | Removes 2 startup warnings; `--swa-full` is ignored on Qwen3.5. |
| **Threads & Priority** | **`-t 6 -tb 8 --prio 1`** | **`-t 4 -tb 6 --poll 0 --prio -1`** | Prevents 20 busy-wait threads from starving Moonshine STT & Tesseract on the 10 P-cores; Metal GPU does the matmuls. |
| **mlock (`--load-mode`)** | **`--load-mode mmap+mlock`** *(optional, `:8080` only)* | Omit (`auto`/mmap) | Pins `:8080`'s 2.8 GB weights in wired RAM so macOS cannot page them out before stage demo. Risk: +2.8 GB non-evictable RAM (safe on 48 GB; check `./scripts/up.sh status` free RAM). |

### Drop-In Start Script Diffs

#### [papierkram-models/start_llm_chat.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/start_llm_chat.sh#L7-L13)
```diff
 exec llama-server -m "$H/akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf" \
   --mmproj "$H/bench/qwen/mmproj-Qwen3.5-4B-F16.gguf" \
-  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
+  --jinja --reasoning off \
   -fa on -ngl 99 -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
   --spec-type draft-mtp --spec-draft-n-max 4 \
-  --cache-ram 1024 -ctxcp 8 --swa-full \
+  --cache-ram 2048 -ctxcp 8 -t 6 -tb 8 --prio 1 --load-mode mmap+mlock \
   --host 127.0.0.1 --port 8080
```

#### [papierkram-models/start_llm_extract.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/start_llm_extract.sh#L8-L13)
```diff
 exec llama-server -m "$H/akte-models/qwen35-2b-mtp/Qwen3.5-2B-Q4_K_M.gguf" \
-  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
-  -fa on -ngl 99 -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
+  --jinja --reasoning off \
+  -fa on -ngl 99 -np 4 -kvu --kv-unified-per-slot 6144 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
   --spec-type draft-mtp --spec-draft-n-max 3 \
-  --cache-ram 512 -ctxcp 4 --swa-full \
+  --cache-ram 512 -ctxcp 4 -t 4 -tb 6 --poll 0 --prio -1 \
   --host 127.0.0.1 --port 8081
```

#### Protect `:8080` From Vision Starvation & Cache Eviction
- In [ingest.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L196-L203): wrap `_vision()` in `_VISION_SEM = threading.Semaphore(1)` so at most 1 of the 2 slots on `:8080` is ever used by ingest.
- In [extract.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L32-L36) & [L286](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L286): add `cache_prompt: bool | None = None` to `chat()`; pass `cache_prompt=False` in `vision_transcribe()` (and in `manage.py` `/ask` and `/due-soon?advice=1`).

**Gain:** Chat stays responsive (<1 s queue wait instead of 3.6–9 s) during 16-file ingest; bulk extraction 1.7–2.0× faster; `:8080` chat checkpoints never evicted by vision/ask.  
**Risk:** Very low (all flags verified in `llama-server --help` and `REPORT.md`).

---

## 2. Prompt-Prefix Stability in `route.ts` (What STILL Breaks KV Reuse After `9614e07`)

Commit `9614e07` moved `ctx.lang` out of `SYSTEM` line 2, **but 3 things in [route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts) STILL invalidate the KV+DeltaNet prefix on every turn or mode switch:**

1. **`withNote()` mutates ONLY the last user message ([L445-L450](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L445-L450), [L473-L476](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L473-L476)):**
   - Turn 1 sends `u1 + "\n\n(Answer in English...)"` → cached.
   - Turn 2 receives client `body.messages = [u1, a1, u2]` where `u1` has **no note** (the client doesn't persist server-appended notes). `withNote` only appends to `u2`, so **`u1` shrinks and diverges at Turn 1**! Every turn after `9614e07` now re-prefills the entire prior turn's tool output + answer!
2. **`toModelOutput` closes over current-turn `ctx` ([L116-L120](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L116-L120), [L242-L249](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L242-L249), [L273-L274](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L273-L274), [L319-L322](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L319-L322), [L340](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L340), [L368](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L368), [L406](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L406)):**
   - Confirmed in AI SDK v7.1.4 (`convertToModelMessages` → `createToolModelOutput`): on every request, `convertToModelMessages(..., { tools })` **re-runs `toModelOutput({ output })` on EVERY historical tool result**!
   - Because `answerRule(ctx)` interpolates `ctx.lang` and `ctx.voice`, switching EN→DE on Turn 3 **rewrites Turn 1's and Turn 2's historical `role: "tool"` messages** (`Answer in English` → `Answer in German`) AND `checkedItems(..., ctx.userText)` **vanishes** from Turn 2's `search_files`/`render_canvas` tool output! That invalidates ~2,500–4,400 cached tokens (**4–6.5 s wasted prefill**) on every language switch.
   - **Bonus bug caused by this:** `read_files.toModelOutput` ([L274](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L274)) and `search_files.toModelOutput` ([L243](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L243)) end with `"Up to 5 short bullets"` when `!ctx.voice`, which **directly overrides bubble mode's 3-sentence limit** right before generation!
3. **`instructions` mutates across `web` / `bubble` / `voice` ([L425](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L425), [L428](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L428), [L480](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L480)):**
   - Opening the floating bubble or toggling voice changes `SYSTEM(ctx)` + appends `VOICE_RULES`/`BUBBLE_RULES`, busting the 1,929-token prefix cache shared on `:8080`.

### Exact Fixes in [papierkram-web/app/api/chat/route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts)

1. **Make `SYSTEM` 100% static** (no `ctx.voice` or `ctx.client` branches — put `PANEL MODE` and `VOICE MODE` rules inside the single static `SYSTEM` prompt, triggered by the per-turn note).
2. **Make every `toModelOutput` a pure function of `output` ONLY** (zero closure over `ctx` or `today()`):
   - Compute `checked?: string` inside `execute()` of `search_files`, `read_files`, and `render_canvas` and include it in the returned object; `toModelOutput` simply reads `o.checked ?? ""`.
   - Compute `today: t0` inside `get_deadlines.execute()` and return `{ today: t0, events: rows }`.
   - Replace `answerRule(ctx)` with a **constant string** `ANSWER_RULE` (no `ctx.lang`, no `ctx.voice`, no `"Up to 5 short bullets"`).
3. **Preserve historical turn notes via a tiny server-side LRU `noteCache`:**
```ts
const noteCache = new Map<string, string>(); // key: `${m.id}:${text}` -> exact note sent on that turn
const msgText = (m: UIMessage) =>
  m.parts.map((p) => (p.type === "text" ? p.text : "")).join(" ").trim();

function withStableNotes(messages: UIMessage[], currentNote: string): UIMessage[] {
  const lastUserIdx = messages.map((m) => m.role).lastIndexOf("user");
  return messages.map((m, idx) => {
    if (m.role !== "user") return m;
    const text = msgText(m);
    const key = `${m.id}:${text.slice(0, 120)}`;
    let note: string;
    if (idx === lastUserIdx) {
      note = currentNote;
      if (noteCache.size > 200) noteCache.delete(noteCache.keys().next().value!);
      noteCache.set(key, note);
    } else {
      note = noteCache.get(key) ?? `\n\n[Lang: ${detectLang(text)}]`;
    }
    return note ? { ...m, parts: [...m.parts, { type: "text" as const, text: note }] } : m;
  });
}
```
4. **Fix bubble length directly:**
   - In `currentNote` for bubble: `\n\n[PANEL MODE: max 3 short sentences total, no bullet list; lead with action + deadline.]`
   - In `streamText` ([L487](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L487)): change `maxOutputTokens: ctx.voice ? 180 : ctx.client === "bubble" ? 220 : 800`.
5. **Warm the actual prefix in [scripts/up.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/scripts/up.sh#L43-L45):** after `start_all.sh`, send one tiny throwaway query to `http://127.0.0.1:3000/api/chat` (`"Hi"`, or `open` empty) so `:8080` caches the ~1,200-token `SYSTEM + tools` prefix before the demo starts (saves **1.7–2.8 s** on Turn 1!).

**Gain:** **100% prefix retention** across Turn 2–6, DE↔EN switches, open-file changes, and web↔bubble↔voice (**-2.5 to -6.5 s/turn**); bubble answers stay ≤3 sentences.  
**Risk:** Low. If Next.js restarts mid-conversation, `noteCache` misses degrade gracefully to deterministic `[Lang: ...]`.

---

## 3. Rewritten `SYSTEM` Prompt & Tool Descriptions for Qwen3.5-4B ([route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts))

**Why rewrite:** Current `SYSTEM` + 8 tools = **1,929 tokens** (`2,777 ms` cold prefill). Instructions repeat 3×, length limits contradict each other, and there is no party-attribution or invalid-date rule. The rewrite below cuts to **~1,200 tokens (-38%, ~1.1 s faster Turn 1)**, keeps all `model_bench.py` routing triggers intact, and unifies web/bubble/voice into one static prefix.

### Drop-In `SYSTEM` (Static — Replace [L129-L149](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L129-L149) and [L416-L440](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L416-L440))

```ts
const SYSTEM = () => `You are Papierkram, an offline assistant for the user's private files (letters, bills, menus, voice memos, notes, photos). Today is ${today()}.
Always answer in the language named in the turn's [Lang: ...] note, even if the files are in another language.

Rules:
1. SEARCH first with search_files using the user's key words. Only set kind/category when explicitly named ("menus" -> food); never guess.
2. READ with read_files (1-5 ids) to explain content, connect files, or check details. Skip read_files if search_files returned "One clear match" or already included file contents.
3. SPECIAL TOOLS:
   - Deadlines / "what's due / to pay / overdue": get_deadlines (this month: from "${today().slice(0, 8)}01" to "${monthEnd()}"; before Christmas: to "${today().slice(0, 4)}-12-24").
   - Prepared action cards ("what have you prepared", "what should I do about X letter"): manage_draft (list / create with item_id / show / revise). Never claim anything was paid or sent.
   - Linked files for one item ("what else belongs to this"): get_case_memory.
   - Side-by-side comparison ("compare my menus"): render_canvas with compare block and real ids from search_files.
   - "This file / dieser Brief / hier" refers to the [Open: ...] id in the turn note; call read_files on it.
4. GROUNDING & ATTRIBUTION:
   - Use ONLY facts returned by tools. If missing, say so; never invent.
   - Copy dates ONLY from Facts (YYYY-MM-DD) or text; never compute or invent calendar dates (e.g. never "31. Februar").
   - Keep parties separate: check who sent each letter, who demands payment, who refuses, and who speaks in a recording. Never mix up client and opposing party.
   - Voice transcripts have speech-recognition glitches: ignore nonsense words and prefer numbers from letters.
   - Cite each file by its **Title** in bold, never by raw ids like f_ab12c.
5. LENGTH (follow any mode tag in the turn note):
   - Default: 1-2 sentences to show files; up to 5 short bullets to explain or connect files.
   - If [PANEL MODE]: at most 3 short sentences, plain prose (no bullet list); lead with action and deadline.
   - If [VOICE MODE]: at most 2 short spoken sentences, plain text only (no markdown, lists, or ids); speak dates and currencies as words.

Routing examples:
- "bring me my food menus" -> search_files {"query":"food menus","category":"food"}
- "Compare my menus: vegan under 12 euros?" -> search_files (or reuse ids) -> render_canvas {"title":"Menus compared","blocks":[{"type":"compare","ids":[...],"fields":["items"]}]}
- "What's going on with my taxes?" -> search_files {"query":"Finanzamt Steuer tax"} -> read_files top ids
- "What should I do about the Krankenkasse letter?" -> search_files {"query":"Krankenkasse"} -> manage_draft {"action":"create","item_id":"<id>"}
- "What have you prepared?" / "Was liegt an?" -> manage_draft {"action":"list"}`;
```

### Drop-In Pure `ANSWER_RULE` & Shortened Tool Descriptions

```ts
const ANSWER_RULE =
  "Answer in the turn's [Lang] from these files only. Quote exact dates (from Facts, never invented), amounts, names, and refs. " +
  "Keep parties/speakers separate. Ignore garbled STT words. Name files by title (never f_xxxxx). Follow any [PANEL MODE] or [VOICE MODE] length cap.";
```

Replace the verbose tool `description` and `.describe()` strings in [makeTools](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L198-L409):
- **`search_files`:** `"Find user files by keywords. Single clear match already includes content."`
  - `query`: `"Key words (names, numbers, topic)"` | `kind`: `"Only if user named file type"` | `category`: `"Only if explicitly named; never guess"` | `from`/`to`: `"YYYY-MM-DD"`
- **`read_files`:** `"Read 1-5 files (facts, text, linked files) to explain or connect them."`
  - `ids`: `"File ids from earlier results"` | `question`: `"User question"`
- **`open_file`:** `"Open one file by id in the right pane."` (`id`: `"File id"`)
- **`browse_folder`:** `"List a brain/ folder (e.g. brain/tax)."` (`path`: `"brain/..."`)
- **`get_deadlines`:** `"List open/overdue deadlines and unpaid bills across all files."` (`from`/`to`: `"YYYY-MM-DD"`)
- **`get_case_memory`:** `"Get linked files, proof lines, open dates, and cards around one file id."` (`id`: `"File id"`)
- **`manage_draft`:** `"Prepared cards (payments, checklists, reply letters). Actions: list, show(id), create(item_id), revise(id, body/slots). Never approves or sends."`
  - `id`: `"draft_id"` | `item_id`: `"file id"` | `body`: `"revised letter"` | `slots`: `"changed fields"`
- **`render_canvas`:** `"Draw a comparison or overview from real file ids. Blocks: compare{type,ids,fields}, file_grid{type,ids}, file_list{type,ids}, timeline{type,events}, markdown{type,text}. compare fields: items, money, deadlines, sender, doc_date."`

**Also fix `fmtFact` ([L79-L84](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L79-L84)):** format `deadlines` as `${d.date}: ${d.what}${d.basis ? ` (${d.basis})` : ""}` and `money` as `${m.amount} ${m.currency} (${m.what})` instead of dumping raw `source: "rule"` via `Object.values()`. And in `fmtFile` ([L91-L93](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L91-L93)), label audio transcripts explicitly: `Transcript (speakers unlabeled — check who says "I"/"we"):`.

**Gain:** **-730 prompt tokens** (~1.1 s faster Turn 1), stronger attribution & date safety, zero bubble length override.  
**Risk:** Medium — run `python3 scripts/model_bench.py opt http://127.0.0.1:3000/api/chat 1` right after editing (takes ~40 s) to confirm 40/40 checks.

---

## 4. `/ask` Prompt ([manage.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py)) & Context Builder ([understand.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/understand.py))

### Why "Everything about Baufix" Took 7.5 s and Swapped Client vs Opposing Party
1. **[manage.py L357-L359](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py#L357-L359) (`ASK_SYSTEM`):** Missing today's date (non-due path), missing party-attribution rule, missing verified-date rule, missing STT-noise rule.
2. **[manage.py L398-L399](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py#L398-L399):** Dumps raw `json.dumps(f['facts'])` (bloated, hides `sender` & `deadlines` inside minified JSON), prints internal `id f_xxxxx`, omits `kind` (model isn't warned that `mandantengespraech_schneider.m4a` is an unlabeled two-speaker transcript where `"Baufix wants 8,400... I won't pay"` alternates speakers!), and sends up to 3 × 3,000 = **9,000 chars** (~2,400 tok).
3. **[manage.py L390-L391](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py#L390-L391):** Only reads `results[:3]` even on `SYNTH_Q` questions, missing linked Baufix files (`Landgericht Verfügung` + `Teamrunde Kanzlei`).
4. **[manage.py L411-L418](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py#L411-L418):** Opens a fresh `httpx.AsyncClient()` on every call and leaves `cache_prompt` enabled (polluting `:8080` chat cache).
5. **[understand.py L41-L44](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/understand.py#L41-L44):** `_passages()` calls `embed.texts()` on all 600-char windows **live on every query** for files >2,500 chars, ignoring the chunk vectors already stored in `store.VECS["chunk"]`!

### Exact Changes

#### A. [papierkram-api/papierkram/understand.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/understand.py#L34-L50) — Reuse Stored Chunks + Shared Formatter
```python
def _passages(item_id: str, text: str, question: str) -> list[str]:
    rows = store.q("SELECT chunk, text FROM chunks WHERE id=? ORDER BY chunk", (item_id,))
    if rows:
        if len(rows) <= 3:
            return [r["text"] for r in rows]
        terms = [t for t in search.expand(search.tokenize(question)) if len(t) > 2 and t not in search.STOP]
        lex = [sum((r["text"] or "").lower().count(t) for t in terms) for r in rows]
        cvec = {}
        try:
            cvec = search._chunk_cos(item_id, embed.query(question))
        except Exception:
            pass
        mlex = 1 + max(lex, default=0)
        scored = sorted(range(len(rows)), key=lambda i: -(lex[i] / mlex + cvec.get(rows[i]["chunk"], 0.0)))[:3]
        return [rows[i]["text"] for i in sorted(scored)]
    # fallback only if no chunks exist (e.g., text <= 2500 wasn't chunked)
    wins = _windows(text)
    return [w for _, w in wins[:3]]


def format_for_llm(f: dict, max_text: int = 1800) -> str:
    """Compact, attributed, token-efficient file block for /ask (no raw JSON or internal ids)."""
    facts = f.get("facts") or {}
    head = f"### {f['title']} ({f['kind']}/{f['category']}, date: {f.get('doc_date') or 'unknown'})"
    lines = [head]
    if facts.get("sender"):
        lines.append(f"Sender/Author: {facts['sender']}")
    if facts.get("deadlines"):
        dl = "; ".join(f"{d['date']}: {d.get('what', '')}" + (f" [{d['basis']}]" if d.get("basis") else "")
                       for d in facts["deadlines"] if isinstance(d, dict))
        if dl:
            lines.append(f"Verified deadlines: {dl}")
    if facts.get("money"):
        mn = "; ".join(f"{m.get('amount')} {m.get('currency', '')} ({m.get('what', '')})"
                       for m in facts["money"][:5] if isinstance(m, dict))
        if mn:
            lines.append(f"Amounts: {mn}")
    for k, label in (("reference_ids", "Refs"), ("people", "People"), ("orgs", "Orgs"), ("actions", "Actions")):
        if facts.get(k):
            lines.append(f"{label}: {', '.join(str(x) for x in facts[k][:8])}")
    if facts.get("items"):
        lines.append("Items: " + "; ".join(
            f"{i.get('name')}" + (f" {i['price']} €" if i.get("price") is not None else "")
            for i in facts["items"][:30] if isinstance(i, dict)))
    lbl = ("Transcript (multi-speaker audio — speakers unlabeled; track who is addressed vs speaking, ignore STT glitches):"
           if f.get("kind") in ("audio", "video") else "Text:")
    lines.append(f"{lbl}\n<<<\n{(f.get('text') or '')[:max_text]}\n>>>")
    rel = [r for r in f.get("related", []) if r.get("why")][:3]
    if rel:
        lines.append("Linked files:\n" + "\n".join(
            f'- "{r["title"]}" ({r["why"]})' + (f': "{r["passage"]}"' if r.get("passage") else "") for r in rel))
    return "\n".join(lines)
```
*(Update L101 call from `_passages(text, question)` to `_passages(item_id, text, question)`.)*

#### B. [papierkram-api/papierkram/manage.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py#L357-L425) — Rewritten `ASK_SYSTEM`, Linked Synthesis, Persistent Client
```python
ASK_SYSTEM = (
    "You are Papierkram, an offline assistant for the user's private files. "
    "Answer ONLY from the files below, in the language of the question. "
    "Be concise and concrete (max 5 short bullets): state what happened, amounts, dates, and what to do. "
    "Keep parties strictly separate: check each file's Sender/Author and who speaks/demands/refuses; never swap client and opposing party. "
    "Dates: use ONLY exact dates from Verified deadlines or the file text; never invent or compute calendar dates. "
    "Audio transcripts have speech-recognition errors: ignore garbled words and prefer numbers printed in letters. "
    "Cite files by title only (never internal ids). If the files do not say it, say so."
)
```
And in `ask()` ([L389-L424](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/manage.py#L389-L424)):
- For synthesis (`SYNTH_Q.search(body.question)`): expand `ids` with up to 2 linked files from `memory.linked(ids[0], 3)` (max 5 files total), and call `understand.format_for_llm(f, max_text=1100 if len(ctx["files"]) > 2 else 2200)`.
- Prepend `Today is {dt.date.today().isoformat()}.\n\n` to the user prompt on the non-due path too.
- Use a module-level `_ask_client = httpx.AsyncClient(base_url=config.CHAT_URL, timeout=None)` and add **`"cache_prompt": False`** to `payload` (L406).

**Gain:** Fixes Baufix party swap + pulls in all 5 Baufix files (incl. court order); **-1.2 to -2.0 s** on synthesis `/ask`; eliminates live `:8090` re-embedding on long docs; stops `/ask` from evicting web chat's cache.  
**Risk:** Low.

---

## 5. `extract.py` Prompts, Leak Prevention & Parallel Split for Qwen3.5-2B

*(Reviewed against current HEAD `fc74108`, which already fixed the title example and added `checked_title()`.)*

### Remaining Problems in [papierkram-api/papierkram/extract.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py)
1. **Keyword prompt leak ([L104](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L104)):** `(e.g. Steuer, tax, Finanzamt, tax office)` is still a concrete example — on short/garbled transcripts, the 2B leaks these into `keywords`, making unrelated broken files match `"Finanzamt"`/`"tax"`. Also `_PROMPT_NAMES` ([L249](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L249)) checks German words (`finanzamt`, `hausverwaltung`) but misses English prompt words (`tax office`, `restaurant menu`, `landlord`, `service charges`).
2. **Unbalanced 2-call split wastes ~2 s per file:** Measured in [ext_srv_ext_mtp3_2call_par_c1.log](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/ext_srv_ext_mtp3_2call_par_c1.log): `CARD_KEYS` emits **200–270 tok (~2.2 s)** while `DETAIL_KEYS` emits **400–622 tok (~4.5 s)**. Wall time = `max(2.2, 4.5) = 4.5 s` while Slot 0 sits idle for 2.3 s!
3. **Wasted output tokens in `DETAIL_KEYS`:**
   - `questions`: 5 full sentences (~100 tok) — bench only checks ≥3 (`REPORT.md` L65). Trimming to **3 short questions** saves ~50 tok (**~0.45 s/file**).
   - `keywords`: `CAPS["keywords"] = 15` → **`10`** saves ~25 tok (**~0.2 s/file**).
   - `items`: `CAPS["items"] = 40` even though [understand.py L93](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/understand.py#L93) and [route.ts L81](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L81) slice `[:30]`; AND `items` is sent in the JSON schema even for files with zero prices/currency (letters, memos, court orders), where 2B occasionally wastes tokens listing bullets as `items`.
4. **Train-ticket / non-action dates & 6144-slot safety:** `deadlines` doesn't exclude travel/ticket/start dates (Gap 8); `_doc_block` truncates at 10,000 chars (~3,500 tok), which is tight for `--kv-unified-per-slot 6144` when output is 1,500 tok.

### Exact Diffs in [papierkram-api/papierkram/extract.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py)
```diff
-CAPS = {"keywords": 15, "questions": 5, "people": 8, "orgs": 8, "places": 6, "deadlines": 6, "money": 8,
-        "reference_ids": 8, "actions": 6, "decisions": 6, "items": 40, "language": 3}
+CAPS = {"keywords": 10, "questions": 3, "people": 8, "orgs": 8, "places": 6, "deadlines": 6, "money": 8,
+        "reference_ids": 8, "actions": 6, "decisions": 6, "items": 30, "language": 3}

-CARD_KEYS = ["title", "summary", "category", "doc_type", "doc_date", "sender", "deadlines", "money", "urgency", "sensitivity"]
-DETAIL_KEYS = ["people", "orgs", "places", "reference_ids", "actions", "decisions", "items", "keywords", "language", "questions"]
+CARD_KEYS = ["title", "summary", "category", "doc_type", "doc_date", "sender", "deadlines", "money", "urgency", "sensitivity",
+             "language", "reference_ids"]
+DETAIL_KEYS = ["people", "orgs", "places", "actions", "decisions", "items", "keywords", "questions"]
```
In `system_prompt(today)` ([L88-L112](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L88-L112)) — keep all category rules (removing them regressed `105→96/110` in `REPORT.md`), tighten only these lines:
```diff
-        "summary: 2 sentences in English. sender: the issuing organisation if there is one, else the person.\n"
-        "keywords: 8-15 search words in German AND English with synonyms (e.g. Steuer, tax, Finanzamt, tax office).\n"
+        "summary: 1-2 concise sentences in English (max 40 words). sender: the issuing organisation if there is one, else the person.\n"
+        "keywords: 6-10 search words in German AND English drawn ONLY from this document's topic and synonyms.\n"
...
-        "items: every menu dish or invoice line with its full name exactly as printed, including notes in brackets such as (vegan), (vegetarisch) or (scharf), and its price as a number (null if none). Section headings are not items.\n"
-        "deadlines: each date by which something must be done; what = the action due by then in plain words. A possible "
-        "extension (Fristverlängerung bis …) is its own entry whose what says it is the extended deadline if an extension is granted.\n"
-        "questions: 5 questions a person would ask that this document answers."
+        "items: ONLY for menus, invoices, or receipts (otherwise []); every dish or line item with its full printed name incl. bracket notes like (vegan)/(vegetarisch)/(scharf), and numeric price (null if none). Headings are not items.\n"
+        "deadlines: ONLY dates by which the user must act, pay, reply, or attend an appointment (never birth, contract-start, travel-ticket, or paid-receipt dates; never invalid dates like Feb 31); what = action due. Put any extension deadline as its own entry.\n"
+        "questions: 3 short questions this document answers."
```
And in `_doc_block`, `_PROMPT_NAMES`, and `verticals()` ([L117](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L117), [L224-L250](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L224-L250)):
- Cap `_doc_block` at `8000` chars (`text[:6000] + "\n[…]\n" + text[-2000:]`) to guarantee fit inside `--kv-unified-per-slot 6144`.
- Expand `_PROMPT_NAMES` with `"tax office", "restaurant menu", "landlord", "service charges"`.
- **Skip `items` schema on non-priced docs:** `has_prices = bool(re.search(r"\d+[.,]\d{2}|\d+\s*(?:€|EUR\b)", text))`; pass `d_keys = DETAIL_KEYS if has_prices else [k for k in DETAIL_KEYS if k != "items"]`.
- **Adaptive bulk vs single-file split (`one_call` parameter on `verticals`):** when `ingest.queue().qsize() > 0` (bulk 16-file folder drop), run **one** `ALL_KEYS` call (`max_tokens=1600`) instead of 2 parallel calls. That halves HTTP calls (16 vs 32), eliminates duplicate document prefill, cuts bulk wall time to **~3.1–3.6 s/file**, and cuts GPU contention with live chat; single-file drops keep balanced 2-call parallel (`on_card` in ~2.4 s, finish in ~3.4 s).

**Gain:** **-0.8 to -1.3 s/file** single drop; **-40% total `:8081` prefill** in bulk; removes last keyword prompt leak + train-ticket deadline noise.  
**Risk:** Low — keep strict `json_schema` (switching to `json_object` caused a 30.6 s repetition loop in `REPORT.md`).

---

## 6. Wasted Model & Pipeline Time in Ingest ([ingest.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py), [media.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/media.py), [stt_server.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/stt_server.py))

Ranked by wall-clock & GPU savings during a 16-file ingest:

1. **Duplicate Tesseract OCR & 4× `pdftoppm` renders ([ingest.py L136-L150](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L136-L150) vs [L220-L238](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L220-L238)):**
   - Every image runs `media.ocr_image(data)` at upload (`L150`, stored in `files.full_text`) and **runs `media.ocr_image(data)` a SECOND time** in `process()` (`L222`).
   - Every PDF runs `media.pdf_text()` twice (`L136` + `L228`); every scanned PDF renders page 1 with `pdftoppm` **4 times** (`L138`, `L144`, `L229`, `L230`) and OCRs page 1 twice!
   - **Fix:** For `image`, reuse `ocr_text = text` from `row["full_text"]` (only call `media.ocr_image` if `not tm.get("ocr_fast") or "error" in tm["ocr_fast"]`). For `pdf`, skip `media.pdf_text(src)` when `len(text.strip()) >= 40` already; for scanned PDFs, pass `start_page=2` to `ocr_pdf()` (reuse page 1's `ocr_fast` as `ocr_extra`) and run `ocr_pdf(pages 2..N)` **in parallel** with `_vision(page 1)`!
   - **Gain:** **-0.4 to -0.8 s CPU/image**, **-1.5 to -2.5 s per scanned multi-page PDF** (e.g., Baufix 3-page scan). **Risk:** Negligible.

2. **Skip `:8090` `embed.media()` on text-layer PDFs ([ingest.py L138-L141](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L138-L141), [L173-L174](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L173-L174)):**
   - Every digital text PDF (8 of 16 files in `demo-data-expat/`) renders page 1 to PNG and calls `embed.media()` on `:8090` (**592 ms synchronous** inside `POST /ingest/path`!) even though `embed.texts()` embeds the full text and `screen.py` L123 already matches screenshots against `("image", "text")` vectors.
   - **Fix:** Only set `img_for_vec` for `kind == "image"` or scanned PDFs (`len(text.strip()) < 40`). Keep `media.write_thumb(png, item_id)` for UI thumbnails.
   - **Gain:** **-0.6 s per text PDF** (~4.8 s off 16-file `/ingest/path` upload & `:8090` GPU load). **Risk:** Very low (visual-only diagrams inside text PDFs won't have a separate `image` vector).

3. **Resize `:8080` vision input from `1536` → `1120` px ([media.py L89](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/media.py#L89), [extract.py L286](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py#L286)):**
   - `image_for_model(data, max_side=1536)` sends ~1.67 MP to Qwen3.5-4B vision; `1120` px (~0.89 MP) preserves all 10–12 pt invoice/IBAN digits while cutting vision patch tokens by **~45%**. Also lower `vision_transcribe` `max_tokens` from `1500` → `1000` to cap any scan hallucination loop.
   - **Gain:** **-1.0 to -1.4 s per photo/scan** (~10–14 s `:8080` GPU time saved across `demo-data-plus/`). **Risk:** Low (spot-check `2026-12-06_rechnung_heizung_meyer.jpg` and `2026-12-09_landgericht_verfuegung.png`). *(Do **not** skip vision OCR on images/scans: Tesseract on this Mac only has `eng` traineddata and misses German umlauts, handwriting, and `12 O 345/26`.)*

4. **Overlap audio embedding (`:8090` GPU) with Moonshine STT (`:8091` CPU) ([ingest.py L248-L253](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L248-L253)):**
   - Currently runs `embed.media(b)` sequentially per 30 s window, THEN calls `media.transcribe_auto(wav, item_id)`. Run both concurrently in a 2-thread `ThreadPoolExecutor`.
   - **Gain:** **-0.4 to -1.2 s per audio file** (audio embedding hidden completely behind STT). **Risk:** Negligible.

5. **Batch step-8 text + chunk embeddings into ONE `:8090` call ([ingest.py L340-L349](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py#L340-L349)):**
   - Currently sends `embed.texts([doc])` then `embed.texts(chunk_texts)` as 2 separate HTTP requests and triggers `VECS.mark_dirty()` twice. Combine into `all_vecs = embed.texts([doc_str] + chunk_strs)`.
   - **Gain:** **-20 to -50 ms/file** + half the `:8090` requests. **Risk:** None.

6. **Minor cleanups (quick wins):**
   - **[route.ts L225-L227](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L225-L227):** On `SYNTHESIS` queries, `readContext([...top, ...linked], raw)` re-fetches `top` a second time; fetch only `linked` and merge `[...c.files, ...c2.files]`.
   - **STT status ([stt_server.py L101-L131](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/stt_server.py#L101-L131)):** Commit `fc74108` already fixed the short German dictation bug (`en >= 0.15 and en > de`). Mirror that exact `_lang_of` rule in [media.py L224](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/media.py#L224) (the fallback still has the old broken `de >= 0.08` rule).

---

## Suggested 30-Minute Cut List Before 16:30 Code Freeze

1. **Minutes 0–5 (Server flags + vision isolation):** Apply diffs to [start_llm_chat.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/start_llm_chat.sh) and [start_llm_extract.sh](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-models/start_llm_extract.sh), add `_VISION_SEM = Semaphore(1)` in [ingest.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/ingest.py) + `cache_prompt=False` in [extract.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/extract.py) `vision_transcribe()`. Restart 8080/8081.
2. **Minutes 5–15 (`route.ts` cache + prompt + bubble):** Apply Section 2 (`noteCache`, pure `toModelOutput`, static `SYSTEM`, `maxOutputTokens: 220` for bubble, `SYNTHESIS` single-fetch) + Section 3 rewritten `SYSTEM` & tool descriptions. Rebuild web (`scripts/start_all.sh`) and run `python3 scripts/model_bench.py postopt http://127.0.0.1:3000/api/chat 1` to confirm 40/40 + sub-2 s Turn 3/4 first-tool latency.
3. **Minutes 15–23 (`/ask` + `understand.py`):** Apply Section 4 (`ASK_SYSTEM`, `format_for_llm`, chunk reuse in `_passages`, `SYNTH_Q` linked expansion, persistent `AsyncClient` + `cache_prompt=False`). Spot-test `"Everything about Baufix"` on the plus brain.
4. **Minutes 23–30 (`extract.py` + `ingest.py`):** Apply Section 5 (`keywords` leak fix, `CAPS`, balanced split + adaptive `one_call` in bulk, `8000` char cap) + Section 6 (dedupe OCR, skip text-PDF image embed, vision `1120` px, parallel audio embed+STT, batched step-8 embed). Restart `:8765`, run `node security/selfcheck.mjs`, commit & push.
