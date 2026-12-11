"use client";
// "reading menu.pdf…" -> "filed: Trattoria Luna Menu (food)". Fed by SSE /api/brain/events and by the drop zone.
// BRAIN_HUB §5a: uploading → reading (spinner) → understood → filed ✓ | needs review (amber); duplicates say so;
// a file due in the next 14 days gets a red "Due 15.12: pay 63,08 €" line and stays longer.
import { CheckCircle2, Copy, Loader2, TriangleAlert, X } from "lucide-react";
import { useEffect } from "react";
import { useIngest } from "@/lib/ingest-store";
import { useCanvas } from "@/lib/canvas-store";

const DONE = new Set(["ready", "needs_review", "fenced", "failed"]);
const SHOW = 5;

const label = (status: string, duplicate?: boolean) => {
  if (duplicate) return "already in your brain:";
  switch (status) {
    case "uploading": return "uploading";
    case "inbox": return "received";
    case "card": return "understood";
    case "ready": return "filed";
    case "needs_review": return "needs a look:";
    case "failed": return "upload failed:";
    default: return "reading";
  }
};

export function IngestToasts() {
  const items = useIngest((s) => s.items);
  const dismiss = useIngest((s) => s.dismiss);
  const all = Object.values(items).sort((a, b) => b.at - a.at);
  const list = all.slice(0, SHOW);
  const more = all.length - list.length;

  useEffect(() => {
    const t = setInterval(() => {
      const now = Date.now();
      for (const it of Object.values(useIngest.getState().items)) {
        const keep = it.due ? 30_000 : 8_000;
        if (DONE.has(it.status) && now - it.at > keep) dismiss(it.id);
      }
    }, 2000);
    return () => clearInterval(t);
  }, [dismiss]);

  if (!list.length) return null;
  return (
    <div className="mb-2 flex flex-col gap-1.5" aria-live="polite">
      {list.map((it) => {
        const done = DONE.has(it.status);
        const bad = it.status === "needs_review" || it.status === "failed";
        const openable = !it.id.startsWith("up_");
        return (
          <div key={it.id} className="pk-fade rounded-control border border-border bg-surface px-3 py-1.5 text-xs shadow-card">
            <div className="flex items-center gap-2">
              {bad ? <TriangleAlert className="size-3.5 shrink-0 text-warn" />
                : it.duplicate ? <Copy className="size-3.5 shrink-0 text-fg-muted" />
                : done ? <CheckCircle2 className="size-3.5 shrink-0 text-ok" />
                : <Loader2 className="size-3.5 shrink-0 animate-spin text-fg-muted" />}
              <button type="button" disabled={!openable} className="min-w-0 flex-1 truncate text-left disabled:cursor-default"
                onClick={() => useCanvas.getState().show({ type: "viewer", id: it.id })}>
                {label(it.status, it.duplicate)}{" "}
                <span className="font-medium">{it.title ?? it.id}</span>
                {it.category && it.category !== "inbox" ? <span className="text-fg-subtle"> · {it.category}</span> : null}
                {!done ? "…" : ""}
              </button>
              <button type="button" aria-label="Dismiss" onClick={() => dismiss(it.id)} className="text-fg-subtle hover:text-fg"><X className="size-3" /></button>
            </div>
            {it.due ? <div className="mt-0.5 pl-5.5 font-mono text-[11px] font-medium text-accent">{it.due}</div> : null}
          </div>
        );
      })}
      {more > 0 ? <div className="px-1 text-[11px] text-fg-subtle">+ {more} more in the queue</div> : null}
    </div>
  );
}
