"use client";
// Window-wide drop zone (BRAIN_HUB.md §5a): drop files or whole folders anywhere outside the chat pane and they go
// straight to POST /ingest. The chat pane keeps its own drop (assistant-ui), which also tells the model about the file.
// Progress, duplicates and the "Due 15.12: pay 63,08 €" toast come from lib/ingest-store (fed by SSE /events).
import { FolderInput } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/brain";
import { useIngest } from "@/lib/ingest-store";

const MAX_FILES = 200;
const BATCH = 8;

const hidden = (name: string) => name.startsWith(".") || name === "Thumbs.db" || name === "desktop.ini";

function readAll(reader: FileSystemDirectoryReader): Promise<FileSystemEntry[]> {
  // readEntries returns at most ~100 entries per call: keep calling until it returns none.
  return new Promise((resolve, reject) => {
    const out: FileSystemEntry[] = [];
    const next = () =>
      reader.readEntries((batch) => {
        if (!batch.length) return resolve(out);
        out.push(...batch);
        next();
      }, reject);
    next();
  });
}

async function walk(entry: FileSystemEntry, out: File[]): Promise<void> {
  if (out.length >= MAX_FILES || hidden(entry.name)) return;
  if (entry.isFile) {
    const f = await new Promise<File>((res, rej) => (entry as FileSystemFileEntry).file(res, rej));
    if (out.length < MAX_FILES) out.push(f);
    return;
  }
  if (entry.isDirectory) {
    for (const child of await readAll((entry as FileSystemDirectoryEntry).createReader())) await walk(child, out);
  }
}

/** Files from a drop, folders walked recursively; hidden files skipped; at most MAX_FILES. */
export async function filesFromDrop(dt: DataTransfer): Promise<{ files: File[]; capped: boolean }> {
  const out: File[] = [];
  const entries = Array.from(dt.items ?? [])
    .filter((i) => i.kind === "file")
    .map((i) => i.webkitGetAsEntry?.())
    .filter((e): e is FileSystemEntry => !!e);
  if (entries.length) {
    for (const e of entries) await walk(e, out);
  } else {
    for (const f of Array.from(dt.files)) if (!hidden(f.name) && out.length < MAX_FILES) out.push(f);
  }
  return { files: out, capped: out.length >= MAX_FILES };
}

/** Upload in small batches so the first files become searchable while the rest are still sending. */
export async function ingestFiles(files: File[]) {
  const { upsert } = useIngest.getState();
  for (let i = 0; i < files.length; i += BATCH) {
    const chunk = files.slice(i, i + BATCH);
    const temp = chunk.map((f) => `up_${Math.random().toString(36).slice(2, 9)}`);
    temp.forEach((id, k) => upsert({ id, status: "uploading", title: chunk[k].name }));
    try {
      const res = await api.ingest(chunk);
      const { dismiss } = useIngest.getState();
      temp.forEach((id) => dismiss(id));
      for (const r of res) upsert({ id: r.id, status: r.duplicate ? "ready" : r.status, title: r.title, kind: r.kind, duplicate: r.duplicate });
    } catch {
      temp.forEach((id, k) => upsert({ id, status: "failed", title: chunk[k].name }));
    }
  }
}

const hasFiles = (e: DragEvent) => Array.from(e.dataTransfer?.types ?? []).includes("Files");
// The chat pane handles its own drops (attachment + note to the model).
const inChat = (e: Event) => e.target instanceof Element && !!e.target.closest("[data-chat-drop]");

export function DropZone() {
  const [over, setOver] = useState(false);
  const depth = useRef(0);

  useEffect(() => {
    const enter = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth.current += 1;
      setOver(!inChat(e));
    };
    const overFn = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      if (inChat(e)) return setOver(false);
      e.preventDefault(); // allow the drop
      if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
      setOver(true);
    };
    const leave = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth.current = Math.max(0, depth.current - 1);
      if (depth.current === 0) setOver(false);
    };
    const drop = (e: DragEvent) => {
      depth.current = 0;
      setOver(false);
      if (!hasFiles(e) || inChat(e) || !e.dataTransfer) return;
      e.preventDefault();
      const dt = e.dataTransfer; // read entries synchronously, before the event ends
      void filesFromDrop(dt).then(({ files }) => (files.length ? ingestFiles(files) : undefined));
    };
    window.addEventListener("dragenter", enter);
    window.addEventListener("dragover", overFn);
    window.addEventListener("dragleave", leave);
    window.addEventListener("drop", drop);
    return () => {
      window.removeEventListener("dragenter", enter);
      window.removeEventListener("dragover", overFn);
      window.removeEventListener("dragleave", leave);
      window.removeEventListener("drop", drop);
    };
  }, []);

  if (!over) return null;
  return (
    <div className="pointer-events-none fixed inset-0 z-50 flex items-center justify-center bg-bg/70 backdrop-blur-[1px] pk-fade">
      <div className="flex flex-col items-center gap-3 rounded-card border-2 border-dashed border-fg/50 bg-surface px-12 py-10 shadow-card">
        <FolderInput className="size-8 text-fg" aria-hidden />
        <div className="font-serif text-xl text-fg">Drop to add to your brain</div>
        <div className="text-xs text-fg-muted">Files or whole folders · up to {MAX_FILES} at once · stays on this laptop</div>
      </div>
    </div>
  );
}
