"use client";
import { Info, Link2, ListChecks, Loader2, MessageCircleQuestion } from "lucide-react";
import { askChat } from "@/lib/chat-bridge";
import { Button } from "@/components/ui/button";
import type { ItemCard } from "@/lib/brain";
import { useCanvas } from "@/lib/canvas-store";
import { useItem } from "@/lib/use-item";
import { fmtBytes } from "@/lib/utils";
import { FactsDrawer } from "./facts-drawer";
import { KindIcon } from "./file-card";
import { AudioViewer } from "./viewers/audio-viewer";
import { ImageViewer } from "./viewers/image-viewer";
import { PdfViewer } from "./viewers/pdf-viewer";
import { TextViewer } from "./viewers/text-viewer";

export function ItemViewer({ id, startS, page, query, more, embedded }: { id: string; startS?: number; page?: number; query?: string; more?: ItemCard[]; embedded?: boolean }) {
  const { item, error } = useItem(id);
  const factsOpen = useCanvas((s) => s.factsOpen);
  if (error) return <div className="p-6 text-sm text-danger">Could not load {id}.</div>;
  if (!item) return <div className="flex h-full items-center justify-center text-fg-subtle"><Loader2 className="size-5 animate-spin" /></div>;
  const body = (() => {
    switch (item.kind) {
      case "image": return <ImageViewer item={item} />;
      case "pdf": return <PdfViewer item={item} page={page} />;
      case "audio":
      case "video": return <AudioViewer item={item} startS={startS} />;
      case "text":
      case "email": return <TextViewer item={item} query={query} />;
      default:
        return (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-fg-muted">
            <KindIcon kind={item.kind} className="size-10" />
            <div className="text-sm">{item.name}</div>
            <div className="text-xs">{fmtBytes(item.size)} · {item.path}</div>
          </div>
        );
    }
  })();
  return (
    <div className={`flex h-full min-h-0 ${embedded ? "h-[480px] rounded-card border border-border" : ""}`}>
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex items-center gap-2 border-b border-border bg-surface px-4 py-2">
          <KindIcon kind={item.kind} className="size-4 text-fg-muted" />
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-semibold">{item.title}</div>
            <div className="truncate text-[11px] text-fg-muted">{item.doc_date ?? "no date"} · {item.category} · {item.name}</div>
          </div>
          {more?.length ? (
            <Button variant="outline" size="sm" onClick={() => useCanvas.getState().show({ type: "results", query: query ?? "", mode: "many", items: [{ ...item, why: ["opened"], score: 1 }, ...more], source: "tool" })}>
              {more.length} more {more.length === 1 ? "match" : "matches"}
            </Button>
          ) : null}
          {!factsOpen && !embedded ? (
            <Button variant="ghost" size="sm" onClick={() => useCanvas.getState().setFactsOpen(true)}><Info className="size-3.5" /> Facts</Button>
          ) : null}
        </div>
        {!embedded ? <AskBar title={item.title} /> : null}
        <div className="min-h-0 flex-1">{body}</div>
      </div>
      {factsOpen && !embedded ? <FactsDrawer item={item} /> : null}
    </div>
  );
}

/** "Talk to this file": three questions that make the chat read and explain the open file. */
function AskBar({ title }: { title: string }) {
  const asks = [
    { icon: <MessageCircleQuestion className="size-3.5" />, label: "Explain this file", q: `Explain “${title}”: what is it, and what does it mean for me?` },
    { icon: <ListChecks className="size-3.5" />, label: "What do I have to do?", q: `What do I have to do about “${title}”, and by when?` },
    { icon: <Link2 className="size-3.5" />, label: "Connect related files", q: `Which of my other files belong with “${title}”, and how do they connect?` },
  ];
  return (
    <div className="flex flex-wrap items-center gap-1.5 border-b border-border bg-surface/70 px-4 py-1.5">
      <span className="mr-1 font-mono text-[10.5px] uppercase tracking-[0.08em] text-fg-subtle">Ask this file</span>
      {asks.map((a) => (
        <button key={a.label} type="button" onClick={() => askChat(a.q, { speculative: false })}
          className="inline-flex items-center gap-1 rounded-chip border border-border bg-surface px-2.5 py-1 text-xs text-fg-muted hover:border-fg-subtle hover:text-fg">
          {a.icon} {a.label}
        </button>
      ))}
    </div>
  );
}
