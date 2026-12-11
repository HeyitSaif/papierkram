"use client";
// The right pane. Header: breadcrumb/title, history back/forward, grid/list toggle. Body: the current view.
import { ChevronLeft, ChevronRight, FolderTree, LayoutGrid, List } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { api, type ItemCard } from "@/lib/brain";
import { useCanvas, type View } from "@/lib/canvas-store";
import { useIngest } from "@/lib/ingest-store";
import { GeneratedView } from "./generated-view";
import { ItemViewer } from "./item-viewer";
import { EmptyView, FolderView, ResultsView, TimelineView } from "./views";
import { ProgressCard } from "@/components/progress";

function title(v: View): string {
  switch (v.type) {
    case "home": return "Recently added";
    case "results": return `“${v.query}” · ${v.items.length} files`;
    case "viewer": return v.query ? `“${v.query}”` : "File";
    case "folder": return v.path.replace(/\//g, " › ");
    case "timeline": return v.title;
    case "generated": return v.canvas.title;
    case "empty": return `“${v.query}”`;
  }
}

function Home({ layout }: { layout: "grid" | "list" }) {
  const [items, setItems] = useState<ItemCard[] | null>(null);
  const version = useIngest((s) => s.version);
  useEffect(() => {
    api.recent(24).then((r) => setItems(r.items), () => setItems([]));
  }, [version]);
  if (items === null) return <div className="p-6 text-sm text-fg-muted">Loading the brain…</div>;
  if (!items.length) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 p-8 text-center text-fg-muted">
        <FolderTree className="size-8 text-fg-subtle" />
        <div className="text-sm">The brain is empty. Drop files on the chat, or run <code>scripts/seed_demo.sh</code>.</div>
      </div>
    );
  }
  return <ResultsView items={items} layout={layout} />;
}

export function Canvas() {
  const { history, index, layout, back, forward, setLayout, show } = useCanvas();
  const v = history[index];
  const gridable = v.type === "results" || v.type === "folder" || v.type === "home";
  return (
    <section className="flex h-full min-h-0 flex-col">
      <div className="flex h-11 shrink-0 items-center gap-1 border-b border-border bg-surface px-2">
        <Button variant="ghost" size="icon" onClick={back} disabled={index === 0} title="Back"><ChevronLeft className="size-4" /></Button>
        <Button variant="ghost" size="icon" onClick={forward} disabled={index >= history.length - 1} title="Forward"><ChevronRight className="size-4" /></Button>
        <button type="button" onClick={() => show({ type: "folder", path: "brain" })} className="ml-1 text-xs text-fg-muted hover:text-fg">brain</button>
        <span className="text-xs text-fg-subtle">›</span>
        <span className="truncate text-sm font-medium">{title(v)}</span>
        {gridable ? (
          <div className="ml-auto flex items-center gap-0.5">
            <Button variant={layout === "grid" ? "outline" : "ghost"} size="icon" onClick={() => setLayout("grid")} title="Grid"><LayoutGrid className="size-4" /></Button>
            <Button variant={layout === "list" ? "outline" : "ghost"} size="icon" onClick={() => setLayout("list")} title="List"><List className="size-4" /></Button>
          </div>
        ) : null}
      </div>
      <div className="relative min-h-0 flex-1">
      <ProgressCard />
      <div key={`${index}-${v.type}`} className="pk-fade h-full overflow-auto">
        {v.type === "home" ? <Home layout={layout} /> : null}
        {v.type === "results" ? <ResultsView items={v.items} layout={layout} /> : null}
        {v.type === "viewer" ? <ItemViewer id={v.id} startS={v.start_s} page={v.page} query={v.query} more={v.more} /> : null}
        {v.type === "folder" ? <FolderView path={v.path} layout={layout} /> : null}
        {v.type === "timeline" ? <TimelineView events={v.events} /> : null}
        {v.type === "generated" ? <GeneratedView canvas={v.canvas} /> : null}
        {v.type === "empty" ? <EmptyView query={v.query} /> : null}
      </div>
      </div>
    </section>
  );
}
