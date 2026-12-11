"use client";
// render_canvas: blocks from the whitelisted catalogue (validated with zod). Data-bearing blocks (compare, facts,
// file grids) fetch values by id from the brain, so every number on screen comes from a stored vertical.
import { TriangleAlert } from "lucide-react";
import ReactMarkdown from "react-markdown";
import type { Block, ValidatedCanvas } from "@/lib/blocks";
import { useCanvas } from "@/lib/canvas-store";
import { useItem } from "@/lib/use-item";
import { FileCard } from "./file-card";
import { ItemViewer } from "./item-viewer";
import { TimelineView } from "./views";

function IdCard({ id, layout }: { id: string; layout?: "grid" | "list" }) {
  const { item } = useItem(id);
  const show = useCanvas((s) => s.show);
  if (!item) return <div className="h-24 animate-pulse rounded-card bg-surface-2" />;
  return <FileCard item={item} layout={layout} onOpen={() => show({ type: "viewer", id })} />;
}

function fmt(v: unknown): string {
  if (v == null || (Array.isArray(v) && !v.length)) return "–";
  if (Array.isArray(v)) {
    return v.map((x) => {
      if (x && typeof x === "object") {
        const o = x as Record<string, unknown>;
        if ("amount" in o) return `${Number(o.amount).toFixed(2)} ${o.currency ?? ""} ${o.what ?? ""}`.trim();
        if ("date" in o) return `${o.date}: ${o.what ?? ""}`;
        if ("name" in o) return `${o.name}${o.price != null ? ` ${Number(o.price).toFixed(2)}` : ""}`;
      }
      return String(x);
    }).join("\n");
  }
  return String(v);
}

function CompareColumn({ id, fields }: { id: string; fields: string[] }) {
  const { item } = useItem(id);
  const show = useCanvas((s) => s.show);
  if (!item) return <td className="p-2 text-fg-subtle">…</td>;
  const v = item.verticals as Record<string, unknown>;
  return (
    <td className="min-w-48 border-l border-border p-0 align-top">
      <button type="button" onClick={() => show({ type: "viewer", id })} className="block w-full border-b border-border bg-surface-2 px-3 py-2 text-left text-sm font-medium hover:underline">{item.title}</button>
      {fields.map((f) => <div key={f} className="whitespace-pre-wrap border-b border-border px-3 py-2 text-xs">{fmt(v[f])}</div>)}
    </td>
  );
}

function FactsBlock({ id, keys }: { id: string; keys?: string[] }) {
  const { item } = useItem(id);
  if (!item) return <div className="h-24 animate-pulse rounded-card bg-surface-2" />;
  const v = item.verticals as Record<string, unknown>;
  const ks = keys?.length ? keys : ["sender", "doc_date", "deadlines", "money", "reference_ids", "actions"];
  return (
    <div className="rounded-card border border-border bg-surface p-3 text-xs">
      <div className="mb-2 text-sm font-medium">{item.title}</div>
      {ks.map((k) => <div key={k} className="grid grid-cols-[110px_1fr] gap-2 border-t border-border py-1"><span className="text-fg-muted">{k}</span><span className="whitespace-pre-wrap">{fmt(v[k])}</span></div>)}
    </div>
  );
}

function BlockView({ b }: { b: Block }) {
  switch (b.type) {
    case "file_grid":
      return <div className="grid gap-3" style={{ gridTemplateColumns: `repeat(${b.columns ?? 3}, minmax(0, 1fr))` }}>{b.ids.map((id) => <IdCard key={id} id={id} />)}</div>;
    case "file_list":
      return <div className="flex flex-col gap-2">{b.ids.map((id) => <IdCard key={id} id={id} layout="list" />)}</div>;
    case "viewer":
      return <ItemViewer id={b.id} startS={b.start_s} page={b.page} embedded />;
    case "timeline":
      return <TimelineView events={b.events} />;
    case "table":
      return (
        <div className="overflow-auto rounded-card border border-border bg-surface">
          <table className="w-full text-xs">
            <thead><tr>{b.columns.map((c) => <th key={c} className="bg-surface-2 px-3 py-2 text-left font-medium">{c}</th>)}</tr></thead>
            <tbody>{b.rows.map((r, i) => <tr key={i} className="border-t border-border">{r.map((c, j) => <td key={j} className="px-3 py-1.5">{String(c)}</td>)}</tr>)}</tbody>
          </table>
          {b.source_ids?.length ? <div className="border-t border-border px-3 py-1.5 text-[11px] text-fg-subtle">Sources: {b.source_ids.join(", ")}</div> : null}
        </div>
      );
    case "compare":
      return (
        <div className="overflow-auto rounded-card border border-border bg-surface">
          <table className="text-left"><tbody><tr>
            <td className="w-28 p-0 align-top">
              <div className="border-b border-border px-3 py-2 text-sm">&nbsp;</div>
              {b.fields.map((f) => <div key={f} className="border-b border-border px-3 py-2 text-xs font-medium text-fg-muted">{f}</div>)}
            </td>
            {b.ids.map((id) => <CompareColumn key={id} id={id} fields={b.fields} />)}
          </tr></tbody></table>
        </div>
      );
    case "facts":
      return <FactsBlock id={b.id} keys={b.keys} />;
    case "stat":
      return (
        <div className="rounded-card border border-border bg-surface p-4">
          <div className="text-xs text-fg-muted">{b.label}</div>
          <div className="text-2xl font-semibold tabular-nums">{b.value}</div>
          {b.sub ? <div className="text-xs text-fg-subtle">{b.sub}</div> : null}
        </div>
      );
    case "markdown":
      return <div className="pk-md text-sm"><ReactMarkdown>{b.text}</ReactMarkdown></div>;
  }
}

export function GeneratedView({ canvas }: { canvas: ValidatedCanvas }) {
  return (
    <div className="p-4">
      <h2 className="mb-3 text-base font-semibold">{canvas.title}</h2>
      <div className={canvas.layout === "two-col" ? "grid grid-cols-2 gap-4" : "flex flex-col gap-4"}>
        {canvas.blocks.map((b, i) => <BlockView key={i} b={b} />)}
      </div>
      {canvas.rejected ? (
        <p className="mt-3 flex items-center gap-1.5 text-xs text-fg-subtle"><TriangleAlert className="size-3.5" /> Could not draw {canvas.rejected === 1 ? "one part" : `${canvas.rejected} parts`} of this view.</p>
      ) : null}
    </div>
  );
}
