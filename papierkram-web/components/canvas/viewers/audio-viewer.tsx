"use client";
// <audio> + wavesurfer waveform + transcript; auto-seeks to hit.start_s and highlights that line.
import { Pause, Play } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import WaveSurfer from "wavesurfer.js";
import { Button } from "@/components/ui/button";
import { fileUrl, type ItemFull } from "@/lib/brain";
import { fmtDuration } from "@/lib/utils";

export function AudioViewer({ item, startS }: { item: ItemFull; startS?: number }) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const waveRef = useRef<HTMLDivElement>(null);
  const [t, setT] = useState(startS ?? 0);
  const [playing, setPlaying] = useState(false);
  const segs = item.segments.filter((s) => s.start_s != null);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || !waveRef.current) return;
    const css = getComputedStyle(document.documentElement);
    const ws = WaveSurfer.create({
      container: waveRef.current, media: audio, height: 72, barWidth: 2, barGap: 1, barRadius: 2,
      waveColor: css.getPropertyValue("--pk-muted").trim() || "#ddd",
      progressColor: css.getPropertyValue("--pk-accent").trim() || "#ed1c24",
      cursorColor: css.getPropertyValue("--pk-fg").trim() || "#111",
    });
    return () => ws.destroy();
  }, [item.id]);

  useEffect(() => {
    const a = audioRef.current;
    if (!a) return;
    // opened from a search hit: jump there and play (the Enter key that sent the question counts as the user gesture)
    const seek = () => { if (startS != null) { a.currentTime = startS; void a.play().catch(() => undefined); } };
    if (a.readyState >= 1) seek();
    else a.addEventListener("loadedmetadata", seek, { once: true });
  }, [item.id, startS]);

  const seekTo = (s: number) => {
    const a = audioRef.current;
    if (!a) return;
    a.currentTime = s;
    void a.play();
  };
  const active = segs.reduce<number>((acc, s, i) => ((s.start_s ?? 0) <= t + 0.05 ? i : acc), -1);

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="border-b border-border p-4">
        <div ref={waveRef} className="w-full" />
        <audio ref={audioRef} src={fileUrl(item.id)} preload="metadata" className="hidden"
          onTimeUpdate={(e) => setT(e.currentTarget.currentTime)} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} />
        <div className="mt-2 flex items-center gap-2">
          <Button variant="accent" size="sm" onClick={() => { const a = audioRef.current; if (a) { if (a.paused) void a.play(); else a.pause(); } }}>
            {playing ? <Pause className="size-3.5" /> : <Play className="size-3.5" />} {playing ? "Pause" : "Play"}
          </Button>
          <span className="text-xs tabular-nums text-fg-muted">{fmtDuration(t)} / {fmtDuration(item.duration_s)}</span>
          {startS != null ? <span className="text-xs text-fg-subtle">· jumped to the match at {fmtDuration(startS)}</span> : null}
        </div>
      </div>
      <ol className="min-h-0 flex-1 overflow-auto p-3">
        {segs.length === 0 ? <li className="p-2 text-sm text-fg-muted">Transcript not ready yet.</li> : null}
        {segs.map((s, i) => (
          <li key={s.chunk}>
            <button type="button" onClick={() => seekTo(s.start_s ?? 0)}
              className={`flex w-full gap-3 rounded-control px-2 py-1.5 text-left text-sm transition-colors ${i === active ? "bg-hit" : "hover:bg-surface-2"}`}>
              <span className="w-10 shrink-0 tabular-nums text-xs leading-5 text-fg-subtle">{fmtDuration(s.start_s)}</span>
              <span>{s.text}</span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  );
}
