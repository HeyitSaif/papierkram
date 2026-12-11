"use client";
// Live proof of "local": brain size, models reachable, queue. Polls /stats.
import { useEffect, useState } from "react";
import { api } from "@/lib/brain";
import { useIngest } from "@/lib/ingest-store";

type Stats = { files: number; queue: number; embed_ok: boolean; by_status?: Record<string, number>; vectors?: Record<string, number> };

export function TopBar() {
  const [s, setS] = useState<Stats | null>(null);
  const [err, setErr] = useState(false);
  const version = useIngest((x) => x.version);
  useEffect(() => {
    let alive = true;
    const load = () => api.stats().then((r) => { if (alive) { setS(r as Stats); setErr(false); } }, () => alive && setErr(true));
    load();
    const t = setInterval(load, 10000);
    return () => { alive = false; clearInterval(t); };
  }, [version]);
  const processing = (s?.by_status?.processing ?? 0) + (s?.by_status?.reading ?? 0);
  return (
    <header className="flex h-12 shrink-0 items-center gap-3 bg-[var(--pk-ink)] px-4 text-sm text-[var(--pk-sheet)]">
      <span className="font-[family-name:var(--pk-font-serif)] text-[17px] font-semibold tracking-tight">Papierkram</span>
      <span className="inline-flex items-center gap-1.5 font-[family-name:var(--pk-font-mono)] text-xs text-[var(--pk-on-ink-2)]">
        <span className={`size-2 rounded-full ${err ? "bg-[var(--pk-mute)]" : "bg-[var(--pk-stamp)]"}`} /> {err ? "brain API offline" : "local"}
      </span>
      <span className="ml-auto flex items-center gap-3 font-[family-name:var(--pk-font-mono)] text-xs text-[var(--pk-on-ink-2)]">
        {s ? <span>{s.files} files</span> : null}
        {processing ? <span>{processing} reading…</span> : null}
        {s ? <span>embeddings {s.embed_ok ? "ok" : "down"}</span> : null}
        <span className="hidden md:inline">Qwen3.5-4B · Qwen3.5-2B · EmbeddingGemma 2 · Moonshine</span>
      </span>
    </header>
  );
}
