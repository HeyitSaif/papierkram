"use client";
import { EyeOff, Minus, Plus, RotateCcw, ScanText } from "lucide-react";
import { useRef, useState, type PointerEvent, type WheelEvent } from "react";
import { Button } from "@/components/ui/button";
import { fileUrl, type ItemFull } from "@/lib/brain";

export function ImageViewer({ item }: { item: ItemFull }) {
  const [scale, setScale] = useState(1);
  const [pos, setPos] = useState({ x: 0, y: 0 });
  const [showText, setShowText] = useState(false);
  const [revealed, setRevealed] = useState(item.sensitivity !== "sensitive");
  const drag = useRef<{ x: number; y: number; px: number; py: number } | null>(null);

  const onWheel = (e: WheelEvent) => setScale((s) => Math.min(6, Math.max(0.5, s * (e.deltaY < 0 ? 1.1 : 0.9))));
  const onDown = (e: PointerEvent) => {
    drag.current = { x: e.clientX, y: e.clientY, px: pos.x, py: pos.y };
    (e.target as Element).setPointerCapture(e.pointerId);
  };
  const onMove = (e: PointerEvent) => {
    if (drag.current) setPos({ x: drag.current.px + e.clientX - drag.current.x, y: drag.current.py + e.clientY - drag.current.y });
  };
  const reset = () => { setScale(1); setPos({ x: 0, y: 0 }); };

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center gap-1 border-b border-border px-3 py-1.5">
        <Button variant="ghost" size="icon" onClick={() => setScale((s) => Math.min(6, s * 1.25))} title="Zoom in"><Plus className="size-4" /></Button>
        <Button variant="ghost" size="icon" onClick={() => setScale((s) => Math.max(0.5, s / 1.25))} title="Zoom out"><Minus className="size-4" /></Button>
        <Button variant="ghost" size="icon" onClick={reset} title="Reset"><RotateCcw className="size-4" /></Button>
        <span className="ml-1 text-xs text-fg-subtle">{Math.round(scale * 100)}%</span>
        <Button variant={showText ? "outline" : "ghost"} size="sm" className="ml-auto" onClick={() => setShowText((v) => !v)}>
          <ScanText className="size-3.5" /> {showText ? "Image" : "Read text"}
        </Button>
      </div>
      {showText ? (
        <pre className="min-h-0 flex-1 overflow-auto whitespace-pre-wrap p-5 font-mono text-[13px] leading-relaxed">{item.full_text || "No text read yet."}</pre>
      ) : (
        <div className="relative min-h-0 flex-1 cursor-grab overflow-hidden bg-surface-2 active:cursor-grabbing"
          onWheel={onWheel} onPointerDown={onDown} onPointerMove={onMove} onPointerUp={() => (drag.current = null)}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={fileUrl(item.id)} alt={item.title} draggable={false}
            className={`absolute inset-0 m-auto max-h-full max-w-full select-none object-contain transition-[filter] ${revealed ? "" : "blur-xl"}`}
            style={{ transform: `translate(${pos.x}px, ${pos.y}px) scale(${scale})` }} />
          {!revealed ? (
            <button type="button" onClick={() => setRevealed(true)} className="absolute inset-0 m-auto flex h-10 w-48 items-center justify-center gap-2 rounded-chip bg-surface text-sm shadow-lift">
              <EyeOff className="size-4" /> Sensitive · click to show
            </button>
          ) : null}
        </div>
      )}
    </div>
  );
}
