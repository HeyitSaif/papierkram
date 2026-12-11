"use client";
// Type-ahead find (BRAIN_HUB row 5): GET /search as you type (debounce 250 ms, limit 8), no model involved.
// Enter or a click opens the file; "Ask about it" sends the text to the chat instead.
import { Search, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, type ItemCard } from "@/lib/brain";
import { askChat } from "@/lib/chat-bridge";
import { useCanvas } from "@/lib/canvas-store";

export function FindBox() {
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<ItemCard[]>([]);
  const [ms, setMs] = useState<number | null>(null);
  const [sel, setSel] = useState(0);
  const [openList, setOpenList] = useState(false);
  const seq = useRef(0);

  useEffect(() => {
    const text = q.trim();
    if (text.length < 2) { setHits([]); setMs(null); return; }
    const n = ++seq.current;
    const t = setTimeout(() => {
      api.search(text, { limit: "8" }).then((r) => {
        if (n !== seq.current) return; // an older answer arrived late
        setHits(r.results);
        setMs(r.took_ms ?? null);
        setSel(0);
      }, () => n === seq.current && setHits([]));
    }, 250);
    return () => clearTimeout(t);
  }, [q]);

  const openFile = (id: string) => {
    useCanvas.getState().show({ type: "viewer", id });
    setOpenList(false);
  };
  const ask = () => {
    if (!q.trim()) return;
    askChat(q.trim());
    setOpenList(false);
  };

  return (
    <div className="dk-find" onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setOpenList(false); }}>
      <label className="dk-find-box">
        <Search size={15} />
        <input
          value={q}
          placeholder="Find a file: “the letter about my flat key”"
          onChange={(e) => { setQ(e.target.value); setOpenList(true); }}
          onFocus={() => setOpenList(true)}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") { e.preventDefault(); setSel((s) => Math.min(s + 1, hits.length - 1)); }
            if (e.key === "ArrowUp") { e.preventDefault(); setSel((s) => Math.max(s - 1, 0)); }
            if (e.key === "Enter") { e.preventDefault(); if (hits[sel]) openFile(hits[sel].id); else ask(); }
            if (e.key === "Escape") setOpenList(false);
          }}
        />
        {ms != null && q.trim().length >= 2 ? <span className="dk-mono dk-dim">{Math.round(ms)} ms</span> : null}
      </label>
      {openList && q.trim().length >= 2 ? (
        <ul className="dk-find-list">
          {hits.map((h, i) => (
            <li key={h.id}>
              <button type="button" className={i === sel ? "dk-find-sel" : ""} onMouseEnter={() => setSel(i)} onClick={() => openFile(h.id)}>
                <span className="dk-find-t">{h.title || h.name}</span>
                <span className="dk-dim">{h.category}{h.doc_date ? ` · ${h.doc_date.slice(0, 10)}` : ""}</span>
              </button>
            </li>
          ))}
          {hits.length === 0 ? <li className="dk-dim dk-find-none">No file matches yet.</li> : null}
          <li>
            <button type="button" className="dk-find-ask" onClick={ask}><Sparkles size={13} /> Ask about “{q.trim()}”</button>
          </li>
        </ul>
      ) : null}
    </div>
  );
}
