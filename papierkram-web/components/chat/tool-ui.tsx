"use client";
// Tool-call chips in the chat. When a tool result arrives, it is mapped to a canvas view (deterministic, from
// the result, never from model text). Each chip also reports its step to the progress card (lib/activity-store).
// Clicking a chip shows that view again.
import type { ToolCallMessagePartComponent, ToolCallMessagePartProps } from "@assistant-ui/react";
import { BookOpenText, CalendarClock, FileText, FolderOpen, LayoutDashboard, Loader2, Search, TriangleAlert } from "lucide-react";
import { useEffect, type ReactNode } from "react";
import type { DeadlineEvent, ItemCard, SearchResponse } from "@/lib/brain";
import { validateCanvas } from "@/lib/blocks";
import { useActivity } from "@/lib/activity-store";
import { useCanvas, viewFromSearch, type View } from "@/lib/canvas-store";

function Chip({ icon, children, onClick, running, error }: { icon: ReactNode; children: ReactNode; onClick?: () => void; running?: boolean; error?: boolean }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`my-1 mr-1.5 inline-flex max-w-full items-center gap-1.5 rounded-chip border px-2.5 py-1 text-xs transition-colors ${
        error ? "border-danger/40 text-danger" : "border-border bg-surface text-fg-muted hover:border-fg-subtle hover:text-fg"
      }`}
    >
      {running ? <Loader2 className="size-3.5 animate-spin" /> : error ? <TriangleAlert className="size-3.5" /> : icon}
      <span className="truncate">{children}</span>
    </button>
  );
}

/** A view is "the same file already open" when the canvas shows a viewer for that id: keep it (and its audio position). */
function sameFileOpen(id: string) {
  const cur = useCanvas.getState().current();
  return cur.type === "viewer" && cur.id === id;
}

/** Do not paint "nothing found" over a canvas that already shows something useful. */
function canvasBusy() {
  const cur = useCanvas.getState().current();
  return cur.type !== "home" && cur.type !== "empty";
}

function useApply(props: ToolCallMessagePartProps, toView: (result: unknown) => View | null,
  step?: { running: string; done: (result: unknown) => { label: string; detail?: string; error?: boolean } }) {
  const { toolCallId, result, status, isError } = props as ToolCallMessagePartProps & { isError?: boolean };
  const done = status.type === "complete" && result !== undefined && !isError;
  const running = status.type === "running";
  useEffect(() => {
    if (!done) return;
    const v = toView(result);
    if (v) useCanvas.getState().applyToolResult(toolCallId, v);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [done, toolCallId]);
  useEffect(() => {
    if (!step) return;
    const a = useActivity.getState();
    if (running) a.step(toolCallId, step.running, "active");
    else if (done) { const d = step.done(result); a.step(toolCallId, d.label, d.error ? "error" : "done", d.detail); }
    else if (isError) a.step(toolCallId, step.running, "error", "failed");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running, done, isError, toolCallId]);
  return { done, running, show: () => { const v = done ? toView(result) : null; if (v) useCanvas.getState().show(v); } };
}

const args = (p: ToolCallMessagePartProps) => (p.args ?? {}) as Record<string, unknown>;
const titles = (xs: { title: string }[]) => xs.map((x) => x.title).slice(0, 3).join(", ") + (xs.length > 3 ? ` +${xs.length - 3}` : "");

export const SearchFilesUI: ToolCallMessagePartComponent = (p) => {
  const q = String(args(p).query ?? "");
  const { running, show } = useApply(p, (r) => {
    const res = r as SearchResponse;
    if (res.mode === "none" && canvasBusy()) return null;
    if (res.mode === "single" && sameFileOpen(res.results[0]?.id)) return null;
    return viewFromSearch(res, "tool");
  }, {
    running: `Searching your files for “${q}”`,
    done: (r) => {
      const res = r as SearchResponse;
      if (res.mode === "none") return { label: `Nothing found for “${q}”` };
      if (res.mode === "single") return { label: "Found 1 clear match", detail: res.results[0]?.title };
      return { label: `Found ${res.results.length} files`, detail: titles(res.results) };
    },
  });
  const r = p.result as SearchResponse | undefined;
  if (r?.mode === "none" && p.status.type === "complete") return null; // a dead-end search is noise in the chat
  const n = r?.results?.length ?? 0;
  const label = r ? (r.mode === "single" ? "1 clear match" : `${n} files`) : "searching…";
  return <Chip icon={<Search className="size-3.5" />} running={running} onClick={show}>searched “{q}” · {label}</Chip>;
};

type ReadRes = { ok: boolean; files: { id: string; title: string; card: ItemCard }[]; question: string; missing: string[] };

export const ReadFilesUI: ToolCallMessagePartComponent = (p) => {
  const n = (args(p).ids as unknown[] | undefined)?.length ?? 1;
  const { running, show } = useApply(p, (r) => {
    const res = r as ReadRes;
    if (!res.ok || !res.files.length) return null;
    if (res.files.length === 1) {
      const f = res.files[0];
      return sameFileOpen(f.id) ? null : { type: "viewer", id: f.id, start_s: f.card.hit?.start_s };
    }
    if (/\b(compare|comparison|vergleich\w*|versus|vs\.?|which (one|of))\b/i.test(res.question)) {
      const cats = new Set(res.files.map((f) => f.card.category));
      const fields = cats.has("food") ? ["items"] : cats.has("bills") ? ["money", "deadlines", "sender"] : ["sender", "deadlines", "actions", "money"];
      const c = validateCanvas({ title: "Compared", blocks: [{ type: "compare", ids: res.files.map((f) => f.id).slice(0, 6), fields }] });
      if (c?.blocks.length) return { type: "generated", canvas: c };
    }
    return { type: "results", query: res.question, mode: "many", items: res.files.map((f) => f.card), source: "tool" };
  }, {
    running: n > 1 ? `Reading ${n} files` : "Reading the file",
    done: (r) => {
      const res = r as ReadRes;
      if (!res.ok) return { label: "Could not read those files", error: true };
      return { label: res.files.length > 1 ? `Read ${res.files.length} files` : "Read the file", detail: titles(res.files) };
    },
  });
  const r = p.result as ReadRes | undefined;
  return (
    <Chip icon={<BookOpenText className="size-3.5" />} running={running} error={r?.ok === false} onClick={show}>
      {r ? (r.ok ? `read ${titles(r.files)}` : "could not read those files") : `reading ${n > 1 ? `${n} files` : "the file"}…`}
    </Chip>
  );
};

type OpenRes = { ok: boolean; id: string; title?: string; start_s?: number };

export const OpenFileUI: ToolCallMessagePartComponent = (p) => {
  const { running, show } = useApply(p, (r) => {
    const o = r as OpenRes;
    if (!o.ok || sameFileOpen(o.id)) return null;
    return { type: "viewer", id: o.id, start_s: o.start_s };
  }, {
    running: "Opening the file",
    done: (r) => ((r as OpenRes).ok ? { label: "Opened the file", detail: (r as OpenRes).title } : { label: "No such file", error: true }),
  });
  const r = p.result as OpenRes | undefined;
  return <Chip icon={<FileText className="size-3.5" />} running={running} onClick={show}>opened {r?.title ?? String(args(p).id ?? "")}</Chip>;
};

export const BrowseFolderUI: ToolCallMessagePartComponent = (p) => {
  const path = String(args(p).path ?? "brain");
  const { running, show } = useApply(p, (r) => ({ type: "folder", path: (r as { path: string }).path ?? path }), {
    running: `Opening ${path}`,
    done: () => ({ label: `Opened ${path}` }),
  });
  return <Chip icon={<FolderOpen className="size-3.5" />} running={running} onClick={show}>opened folder {path}</Chip>;
};

export const DeadlinesUI: ToolCallMessagePartComponent = (p) => {
  const { running, show } = useApply(p, (r) => ({ type: "timeline", title: "Deadlines", events: (r as { events: DeadlineEvent[] }).events ?? [] }), {
    running: "Collecting deadlines from all files",
    done: (r) => ({ label: `Found ${(r as { events?: unknown[] }).events?.length ?? 0} deadlines` }),
  });
  const n = (p.result as { events?: unknown[] } | undefined)?.events?.length;
  return <Chip icon={<CalendarClock className="size-3.5" />} running={running} onClick={show}>deadlines{n != null ? ` · ${n}` : ""}</Chip>;
};

export const RenderCanvasUI: ToolCallMessagePartComponent = (p) => {
  const title = String(args(p).title ?? "a view");
  const { running, show, done } = useApply(p, (r) => {
    if ((r as { ok?: boolean } | null)?.ok === false) return null; // unknown ids: nothing to draw
    const c = validateCanvas(r);
    return c && c.blocks.length ? { type: "generated", canvas: c } : null;
  }, {
    running: `Drawing ${title}`,
    done: (r) => ((r as { ok?: boolean }).ok === false ? { label: "Could not draw: unknown files", error: true } : { label: `Drew ${title}` }),
  });
  const ok = (p.result as { ok?: boolean } | null)?.ok !== false;
  const valid = done && ok ? validateCanvas(p.result) : null;
  if (done && !ok) return null; // the model recovers by searching first; the refused attempt is noise
  return (
    <Chip icon={<LayoutDashboard className="size-3.5" />} running={running} error={done && !valid?.blocks.length} onClick={show}>
      {done && !valid?.blocks.length ? "could not draw this view" : `drew ${title}`}
    </Chip>
  );
};

export const FallbackToolUI: ToolCallMessagePartComponent = (p) => (
  <Chip icon={<Search className="size-3.5" />} running={p.status.type === "running"}>{p.toolName}</Chip>
);

export const toolComponents = {
  by_name: {
    search_files: SearchFilesUI,
    read_files: ReadFilesUI,
    open_file: OpenFileUI,
    browse_folder: BrowseFolderUI,
    get_deadlines: DeadlinesUI,
    render_canvas: RenderCanvasUI,
  },
  Fallback: FallbackToolUI,
};
