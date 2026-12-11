"use client";
// Dashboard inbox (BRAIN_HUB row 4, Lily's drop zone on Matteo's dashboard): a visible place to drop letters or
// pick them, and one live row per file: Sending → Reading → Filed (or "Already in your brain" / failed).
// The window-wide overlay (components/drop-zone.tsx) catches drops anywhere else; both use ingestFiles().
import { Check, Copy, FolderInput, Loader2, TriangleAlert, X } from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { filesFromDrop, ingestFiles } from "@/components/drop-zone";
import { useCanvas } from "@/lib/canvas-store";
import { useIngest, type IngestEvent } from "@/lib/ingest-store";

const STEP: Record<string, string> = {
  uploading: "Sending to this Mac",
  inbox: "Received",
  processing: "Reading",
  reading: "Reading",
  card: "Understanding",
  ready: "Filed",
  needs_review: "Filed, please check",
  failed: "Could not send",
};
const SHOW_MS = 90_000; // a finished row stays for 90 s, then the overview below has it

function Row({ e }: { e: IngestEvent & { at: number } }) {
  const done = e.status === "ready" || e.status === "needs_review";
  const bad = e.status === "failed" || !!e.error;
  const icon = e.duplicate ? <Copy size={14} /> : bad ? <TriangleAlert size={14} /> : done ? <Check size={14} /> : <Loader2 size={14} className="dk-spin" />;
  const step = e.duplicate ? "Already in your brain, not added twice" : STEP[e.status] ?? e.status;
  const openIt = () => !e.id.startsWith("up_") && useCanvas.getState().show({ type: "viewer", id: e.id });
  return (
    <li className={`dk-in-row ${done ? "dk-in-done" : ""} ${bad ? "dk-in-bad" : ""}`}>
      <button type="button" onClick={openIt} disabled={!done}>
        <span className="dk-in-ico">{icon}</span>
        <span className="dk-in-main">
          <span className="dk-in-t">{e.title || e.id}</span>
          <span className="dk-dim">
            {step}
            {done && e.category ? <> · filed under <b>{e.category}</b></> : null}
          </span>
          {e.due ? <span className="dk-in-due">{e.due}</span> : null}
        </span>
      </button>
      {done || bad ? (
        <button type="button" className="dk-in-x" aria-label="Hide" onClick={() => useIngest.getState().dismiss(e.id)}><X size={12} /></button>
      ) : null}
    </li>
  );
}

export function InboxDrop() {
  const [over, setOver] = useState(false);
  const pick = useRef<HTMLInputElement>(null);
  const items = useIngest((s) => s.items);
  const rows = useMemo(
    () => Object.values(items)
      .filter((e) => !(e.status === "ready" || e.status === "needs_review") || Date.now() - e.at < SHOW_MS)
      .sort((a, b) => b.at - a.at)
      .slice(0, 6),
    [items],
  );

  return (
    <section
      data-chat-drop="" // the window overlay leaves drops here to this card (same attribute as the chat pane)
      className={`dk-card dk-inbox ${over ? "dk-inbox-over" : ""}`}
      onDragOver={(e) => { if (e.dataTransfer.types.includes("Files")) { e.preventDefault(); e.stopPropagation(); setOver(true); } }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        e.stopPropagation(); // the window overlay must not ingest it a second time
        setOver(false);
        void filesFromDrop(e.dataTransfer).then(({ files }) => (files.length ? ingestFiles(files) : undefined));
      }}
    >
      <button type="button" className="dk-inbox-target" onClick={() => pick.current?.click()}>
        <FolderInput size={22} strokeWidth={1.6} />
        <span className="dk-inbox-t">{over ? "Let go to add them" : "Drop letters, photos, PDFs or voice memos"}</span>
        <span className="dk-dim">or click to choose · read and filed on this Mac, nothing is uploaded anywhere</span>
      </button>
      <input
        ref={pick}
        type="file"
        multiple
        hidden
        onChange={(e) => {
          const files = Array.from(e.target.files ?? []);
          e.target.value = "";
          if (files.length) void ingestFiles(files);
        }}
      />
      {rows.length ? <ul className="dk-in-list">{rows.map((e) => <Row key={e.id} e={e} />)}</ul> : null}
    </section>
  );
}
