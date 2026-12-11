"use client";
import { CalendarClock, Folder, SearchX } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type BrowseResponse, type DeadlineEvent, type ItemCard } from "@/lib/brain";
import { askChat } from "@/lib/chat-bridge";
import { useCanvas } from "@/lib/canvas-store";
import { FileCard } from "./file-card";

export function ResultsView({ items, layout }: { items: ItemCard[]; layout: "grid" | "list" }) {
  const show = useCanvas((s) => s.show);
  const open = (it: ItemCard) => show({ type: "viewer", id: it.id, start_s: it.hit?.start_s, page: it.hit?.page });
  if (layout === "list") {
    return <div className="flex flex-col gap-2 p-4">{items.map((it) => <FileCard key={it.id} item={it} layout="list" onOpen={() => open(it)} />)}</div>;
  }
  return (
    <div className="grid grid-cols-[repeat(auto-fill,minmax(190px,1fr))] gap-3 p-4">
      {items.map((it) => <FileCard key={it.id} item={it} onOpen={() => open(it)} />)}
    </div>
  );
}

export function FolderView({ path, layout }: { path: string; layout: "grid" | "list" }) {
  const [data, setData] = useState<BrowseResponse | null>(null);
  const show = useCanvas((s) => s.show);
  useEffect(() => { api.browse(path).then(setData, () => setData(null)); }, [path]);
  if (!data) return <div className="p-6 text-sm text-fg-muted">Loading {path}…</div>;
  return (
    <div>
      <div className="flex flex-wrap items-center gap-1 px-4 pt-3 text-xs text-fg-muted">
        {data.breadcrumb.map((b, i) => (
          <span key={b.path}>
            {i ? " › " : ""}
            <button type="button" className="hover:text-fg" onClick={() => show({ type: "folder", path: b.path })}>{b.name}</button>
          </span>
        ))}
      </div>
      {data.folders.length ? (
        <div className="grid grid-cols-[repeat(auto-fill,minmax(160px,1fr))] gap-3 px-4 pt-3">
          {data.folders.map((f) => (
            <button key={f.path} type="button" onClick={() => show({ type: "folder", path: f.path })}
              className="flex items-center gap-2 rounded-card border border-border bg-surface p-3 text-left shadow-card hover:shadow-lift">
              <Folder className="size-5 text-fg-muted" />
              <div className="min-w-0">
                <div className="truncate text-sm font-medium">{f.name}</div>
                <div className="text-[11px] text-fg-subtle">{f.count} files{f.from ? ` · ${f.from}${f.to && f.to !== f.from ? ` – ${f.to}` : ""}` : ""}</div>
              </div>
            </button>
          ))}
        </div>
      ) : null}
      <ResultsView items={data.items} layout={layout} />
    </div>
  );
}

export function TimelineView({ events }: { events: { date: string; label: string; id?: string; urgency?: string | null; item?: ItemCard }[] }) {
  const show = useCanvas((s) => s.show);
  const today = new Date().toISOString().slice(0, 10);
  if (!events.length) return <div className="p-6 text-sm text-fg-muted">No deadlines found.</div>;
  return (
    <ol className="relative mx-4 my-4 border-l border-border pl-5">
      {events.map((e, i) => {
        const overdue = e.date < today;
        return (
          <li key={`${e.date}-${i}`} className="pk-fade mb-4">
            <span className={`absolute -left-[5px] mt-1.5 size-2.5 rounded-full ${overdue || e.urgency === "high" || e.urgency === "overdue" ? "bg-accent" : "bg-fg-subtle"}`} />
            <div className="flex items-center gap-2 text-xs tabular-nums text-fg-muted">
              <CalendarClock className="size-3.5" /> {e.date}{overdue ? " · past" : ""}
            </div>
            <div className="text-sm font-medium">{e.label}</div>
            {e.id ? (
              <button type="button" className="text-xs text-fg-muted underline-offset-2 hover:underline" onClick={() => show({ type: "viewer", id: e.id! })}>
                {e.item?.title ?? e.id}
              </button>
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}

export function DeadlinesFromApi({ events }: { events: DeadlineEvent[] }) {
  return <TimelineView events={events} />;
}

export function EmptyView({ query }: { query: string }) {
  const [cats, setCats] = useState<string[]>([]);
  useEffect(() => {
    api.stats().then((s) => setCats(Object.keys((s as { by_category?: Record<string, number> }).by_category ?? {}).filter((c) => c !== "inbox").slice(0, 3)), () => undefined);
  }, []);
  const suggestions = cats.length ? cats.map((c) => `Show my ${c}`) : ["Bring me my food menus", "What do I have to do this month?"];
  return (
    <div className="flex h-full flex-col items-center justify-center gap-3 p-6 text-center">
      <SearchX className="size-8 text-fg-subtle" />
      <div className="text-sm">Nothing found for “{query}”.</div>
      <div className="flex flex-wrap justify-center gap-2">
        {suggestions.map((s) => (
          <button key={s} type="button" onClick={() => askChat(s)} className="rounded-chip border border-border bg-surface px-3 py-1.5 text-xs text-fg-muted hover:text-fg">{s}</button>
        ))}
      </div>
    </div>
  );
}
