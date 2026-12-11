"use client";
import { FileAudio, FileImage, FileText, FileType2, File as FileIcon, Loader2 } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { thumbUrl, type ItemCard } from "@/lib/brain";
import { useIngest } from "@/lib/ingest-store";
import { cn, fmtDuration } from "@/lib/utils";

export function KindIcon({ kind, className }: { kind: string; className?: string }) {
  const C = kind === "image" ? FileImage : kind === "audio" || kind === "video" ? FileAudio : kind === "pdf" ? FileType2 : kind === "text" || kind === "email" ? FileText : FileIcon;
  return <C className={className} />;
}

const WHY_LABEL: Record<string, string> = {
  "ref-id": "exact id", "image-match": "image match", "audio-match": "audio match", "passage-match": "passage",
  "text-match": "meaning", "bm25:title": "title", "bm25:refs": "id / name", "bm25:keywords": "keywords",
  "bm25:entities": "names", "bm25:items": "line items", "bm25:full_text": "text", "bm25:questions": "questions", "bm25:summary": "summary",
};

export function WhyBadge({ why }: { why: string[] }) {
  const w = why.find((x) => x === "ref-id") ?? why.find((x) => x.endsWith("-match")) ?? why[0];
  if (!w) return null;
  return <Badge tone={w === "ref-id" ? "accent" : "outline"}>{WHY_LABEL[w] ?? w.replace(/^bm25:/, "")}</Badge>;
}

function Thumb({ item, className }: { item: ItemCard; className?: string }) {
  const [failed, setFailed] = useState(false);
  const blur = item.sensitivity === "sensitive";
  if (failed || item.kind === "text" || item.kind === "email" || item.kind === "other") {
    return (
      <div className={cn("flex items-center justify-center bg-surface-2 text-fg-subtle", className)}>
        <KindIcon kind={item.kind} className="size-8" />
      </div>
    );
  }
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={thumbUrl(item.id)} alt="" onError={() => setFailed(true)} loading="lazy"
      className={cn("bg-surface-2 object-cover object-top", item.kind === "audio" && "object-contain p-3", blur && "blur-md", className)} />
  );
}

export function FileCard({ item, onOpen, layout = "grid" }: { item: ItemCard; onOpen: () => void; layout?: "grid" | "list" }) {
  const live = useIngest((s) => s.items[item.id]);
  const processing = (live?.status ?? item.status) === "processing" || live?.status === "reading" || live?.status === "card";
  const title = live?.title && live.status !== "processing" ? live.title : item.title;
  if (layout === "list") {
    return (
      <button type="button" onClick={onOpen} className="pk-fade flex w-full items-center gap-3 rounded-card border border-border bg-surface p-2 text-left shadow-card transition hover:-translate-y-0.5 hover:shadow-lift">
        <Thumb item={item} className="size-14 shrink-0 rounded-control" />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="truncate text-sm font-medium">{title}</span>
            {processing ? <Loader2 className="size-3.5 animate-spin text-fg-subtle" /> : null}
          </div>
          <div className="truncate text-xs text-fg-muted">{item.summary}</div>
          <div className="mt-1 flex items-center gap-1.5 text-[11px] text-fg-subtle">
            <KindIcon kind={item.kind} className="size-3.5" /> {item.doc_date ?? "no date"} · {item.category}
            {item.hit?.start_s != null ? <span>· at {fmtDuration(item.hit.start_s)}</span> : null}
            <WhyBadge why={item.why} />
          </div>
        </div>
      </button>
    );
  }
  return (
    <button type="button" onClick={onOpen} className="pk-fade group flex flex-col overflow-hidden rounded-card border border-border bg-surface text-left shadow-card transition hover:-translate-y-0.5 hover:shadow-lift">
      <Thumb item={item} className="aspect-[4/3] w-full" />
      <div className="flex flex-col gap-1 p-2.5">
        <div className="flex items-center gap-1.5">
          <span className="truncate text-sm font-medium">{title}</span>
          {processing ? <Loader2 className="size-3.5 shrink-0 animate-spin text-fg-subtle" /> : null}
        </div>
        <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-fg-muted">
          <KindIcon kind={item.kind} className="size-3.5" />
          <span>{item.doc_date ?? "no date"}</span>
          <Badge>{item.category}</Badge>
          <WhyBadge why={item.why} />
        </div>
      </div>
    </button>
  );
}
