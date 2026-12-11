"use client";
// "reading menu.pdf…" -> "filed: Trattoria Luna Menu (food)". Fed by SSE /api/brain/events.
import { CheckCircle2, Loader2, TriangleAlert, X } from "lucide-react";
import { useEffect } from "react";
import { useIngest } from "@/lib/ingest-store";
import { useCanvas } from "@/lib/canvas-store";

const DONE = new Set(["ready", "needs_review", "fenced"]);

export function IngestToasts() {
  const items = useIngest((s) => s.items);
  const dismiss = useIngest((s) => s.dismiss);
  const list = Object.values(items).sort((a, b) => b.at - a.at).slice(0, 4);

  useEffect(() => {
    const t = setInterval(() => {
      const now = Date.now();
      for (const it of Object.values(useIngest.getState().items)) if (DONE.has(it.status) && now - it.at > 8000) dismiss(it.id);
    }, 2000);
    return () => clearInterval(t);
  }, [dismiss]);

  if (!list.length) return null;
  return (
    <div className="mb-2 flex flex-col gap-1.5">
      {list.map((it) => {
        const done = DONE.has(it.status);
        return (
          <div key={it.id} className="pk-fade flex items-center gap-2 rounded-control border border-border bg-surface px-3 py-1.5 text-xs shadow-card">
            {it.status === "needs_review" ? <TriangleAlert className="size-3.5 text-warn" /> : done ? <CheckCircle2 className="size-3.5 text-ok" /> : <Loader2 className="size-3.5 animate-spin text-fg-muted" />}
            <button type="button" className="min-w-0 flex-1 truncate text-left" onClick={() => useCanvas.getState().show({ type: "viewer", id: it.id })}>
              {done ? "filed" : it.status === "card" ? "understood" : "reading"}{" "}
              <span className="font-medium">{it.title ?? it.id}</span>
              {it.category && it.category !== "inbox" ? <span className="text-fg-subtle"> · {it.category}</span> : null}
              {!done ? "…" : ""}
            </button>
            <button type="button" onClick={() => dismiss(it.id)} className="text-fg-subtle hover:text-fg"><X className="size-3" /></button>
          </div>
        );
      })}
    </div>
  );
}
