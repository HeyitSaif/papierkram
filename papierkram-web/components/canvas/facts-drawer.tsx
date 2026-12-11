"use client";
// The 20 verticals as a compact table: deadlines and money first; questions are chips that ask the chat.
import { MessageCircleQuestion, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ItemFull, Verticals } from "@/lib/brain";
import { askChat } from "@/lib/chat-bridge";
import { useCanvas } from "@/lib/canvas-store";

const ORDER: (keyof Verticals)[] = ["deadlines", "money", "reference_ids", "sender", "doc_date", "doc_type", "actions", "decisions",
  "people", "orgs", "places", "items", "keywords", "language", "urgency", "sensitivity", "category"];
const LABEL: Partial<Record<keyof Verticals, string>> = {
  deadlines: "Deadlines", money: "Money", reference_ids: "Reference ids", sender: "Sender", doc_date: "Date", doc_type: "Type",
  actions: "Actions", decisions: "Decisions", people: "People", orgs: "Organisations", places: "Places", items: "Items",
  keywords: "Keywords", language: "Language", urgency: "Urgency", sensitivity: "Sensitivity", category: "Folder",
};

/** A money label as people read it: no markdown, no image description, no paragraph (labels made before 11 Dec). */
const label = (s?: string) => {
  const t = (s ?? "").replace(/[*_#|`]+/g, " ").replace(/\s+/g, " ").trim().replace(/[:\s]*(?:EUR|€)?\s*\d[\d.]*,\d{2}\s*(?:EUR|€)?$/, "");
  return !t || /^IMAGE\b/i.test(t) || t.length > 60 ? "amount due" : t;
};

function Value({ k, v }: { k: keyof Verticals; v: unknown }) {
  if (v == null || (Array.isArray(v) && v.length === 0) || v === "") return <span className="text-fg-subtle">–</span>;
  if (k === "deadlines") return <ul>{(v as Verticals["deadlines"]).map((d, i) => <li key={i}><span className="font-medium tabular-nums">{d.date}</span> {d.what}</li>)}</ul>;
  if (k === "money") return <ul>{(v as Verticals["money"]).map((m, i) => <li key={i}><span className="font-medium tabular-nums">{m.amount.toLocaleString("de-DE", { minimumFractionDigits: 2 })} {m.currency}</span> {label(m.what)}</li>)}</ul>;
  if (k === "items") return <ul>{(v as Verticals["items"]).map((m, i) => <li key={i} className="flex justify-between gap-2"><span>{m.name}</span><span className="tabular-nums text-fg-muted">{m.price != null ? m.price.toFixed(2) : ""}</span></li>)}</ul>;
  if (k === "keywords") return <div className="flex flex-wrap gap-1">{(v as string[]).map((x) => <Badge key={x}>{x}</Badge>)}</div>;
  if (k === "urgency") return <Badge tone={v === "high" || v === "overdue" ? "accent" : "muted"}>{String(v)}</Badge>;
  if (Array.isArray(v)) return <ul>{(v as string[]).map((x, i) => <li key={i}>{x}</li>)}</ul>;
  return <span>{String(v)}</span>;
}

export function FactsDrawer({ item }: { item: ItemFull }) {
  const close = () => useCanvas.getState().setFactsOpen(false);
  const v = item.verticals ?? {};
  return (
    <aside className="pk-fade flex h-full w-80 shrink-0 flex-col border-l border-border bg-surface">
      <div className="flex items-center justify-between border-b border-border px-4 py-2.5">
        <span className="text-sm font-semibold">Facts</span>
        <button type="button" onClick={close} className="text-fg-subtle hover:text-fg"><X className="size-4" /></button>
      </div>
      <div className="min-h-0 flex-1 overflow-auto px-4 py-3 text-[13px]">
        {item.status === "processing" ? <p className="mb-2 text-xs text-fg-muted">Still reading this file; facts arrive in a few seconds.</p> : null}
        <p className="mb-3 text-fg-muted">{v.summary || item.summary}</p>
        <table className="w-full">
          <tbody>
            {ORDER.map((k) => (
              <tr key={k} className="border-t border-border align-top">
                <td className="w-28 py-1.5 pr-2 text-fg-muted">{LABEL[k]}</td>
                <td className="py-1.5"><Value k={k} v={v[k]} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        {v.questions?.length ? (
          <div className="mt-4">
            <div className="mb-1.5 text-xs font-medium text-fg-muted">Questions this file answers</div>
            <div className="flex flex-col gap-1">
              {v.questions.map((q) => (
                <button key={q} type="button" onClick={() => askChat(`${q} (${item.id})`)}
                  className="flex items-start gap-1.5 rounded-control px-2 py-1 text-left text-xs text-fg-muted hover:bg-surface-2 hover:text-fg">
                  <MessageCircleQuestion className="mt-0.5 size-3.5 shrink-0" /> {q}
                </button>
              ))}
            </div>
          </div>
        ) : null}
        {item.related?.length ? (
          <div className="mt-4">
            <div className="mb-1.5 text-xs font-medium text-fg-muted">Linked files</div>
            {item.related.map((r) => (
              <button key={r.id} type="button" onClick={() => useCanvas.getState().show({ type: "viewer", id: r.id })}
                className="block w-full truncate rounded-control px-2 py-1 text-left text-xs hover:bg-surface-2">{r.title}</button>
            ))}
          </div>
        ) : null}
        <p className="mt-4 break-all text-[11px] text-fg-subtle">{item.path}</p>
      </div>
    </aside>
  );
}
