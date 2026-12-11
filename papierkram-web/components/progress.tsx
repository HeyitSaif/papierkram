"use client";
// Progress while the assistant works: a card on the canvas listing each step (searching, reading, drawing, writing)
// with a live timer, and one quiet line under the chat messages. Both read lib/activity-store.ts.
import { ThreadPrimitive } from "@assistant-ui/react";
import { Check, Loader2, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { useActivity, type Step } from "@/lib/activity-store";

/** Mounted only while a run is in progress (inside ThreadPrimitive.If running). */
function RunTracker() {
  useEffect(() => {
    useActivity.getState().begin();
    return () => useActivity.getState().end();
  }, []);
  return null;
}

export function RunTrackerMount() {
  return (
    <ThreadPrimitive.If running>
      <RunTracker />
    </ThreadPrimitive.If>
  );
}

function useElapsed(running: boolean, startedAt: number, endedAt: number) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => setNow(Date.now()), 200);
    return () => clearInterval(t);
  }, [running]);
  const end = running ? now : endedAt || now;
  return Math.max(0, (end - startedAt) / 1000);
}

function StepIcon({ s }: { s: Step }) {
  if (s.state === "active") return <Loader2 className="size-3.5 shrink-0 animate-spin text-fg" />;
  if (s.state === "error") return <TriangleAlert className="size-3.5 shrink-0 text-danger" />;
  return <Check className="size-3.5 shrink-0 text-fg-subtle" />;
}

/** Floating card in the bottom-right of the canvas (top-right covered the first result card; browser QA 11 Dec). Stays 1.5 s after the run ends, then fades out. */
export function ProgressCard() {
  const { running, steps, question, startedAt, endedAt } = useActivity();
  const elapsed = useElapsed(running, startedAt, endedAt);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    if (running) { setVisible(true); return; }
    if (!endedAt) return;
    const t = setTimeout(() => setVisible(false), 1500);
    return () => clearTimeout(t);
  }, [running, endedAt]);
  if (!visible || !steps.length) return null;
  return (
    <div
      role="status"
      aria-live="polite"
      className={`pointer-events-none absolute bottom-3 right-3 z-20 w-[300px] overflow-hidden rounded-card border border-border bg-surface shadow-card transition-opacity duration-300 ${running ? "opacity-100" : "opacity-0"}`}
    >
      <div className="flex items-center gap-2 border-b border-border px-3.5 py-2.5">
        <span className={`size-2 rounded-full ${running ? "animate-pulse bg-[var(--pk-stamp)]" : "bg-fg-subtle"}`} />
        <span className="font-serif text-[13px] font-semibold">{running ? "Working on it" : "Done"}</span>
        <span className="ml-auto font-mono text-[11px] tabular-nums text-fg-muted">{elapsed.toFixed(1)} s</span>
      </div>
      {question ? <div className="truncate px-3.5 pt-2 text-[12px] italic text-fg-muted">“{question}”</div> : null}
      <ol className="space-y-1.5 px-3.5 py-2.5">
        {steps.map((s) => (
          <li key={s.key} className={`flex items-start gap-2 text-[12.5px] leading-snug ${s.state === "active" ? "text-fg" : "text-fg-muted"}`}>
            <span className="mt-[2px]"><StepIcon s={s} /></span>
            <span className="min-w-0">
              <span className={s.state === "active" ? "font-medium" : ""}>{s.label}</span>
              {s.detail ? <span className="block truncate text-[11.5px] text-fg-subtle">{s.detail}</span> : null}
            </span>
          </li>
        ))}
      </ol>
      <div className="h-0.5 w-full bg-[var(--pk-sunken,#eee)]">
        {running ? <div className="pk-progress h-full w-1/3 bg-fg" /> : <div className="h-full w-full bg-fg-subtle" />}
      </div>
    </div>
  );
}

/** One line under the chat messages while the assistant works: the current step and the time so far. */
export function WorkingLine() {
  const { running, steps, startedAt, endedAt } = useActivity();
  const elapsed = useElapsed(running, startedAt, endedAt);
  if (!running) return null;
  const cur = [...steps].reverse().find((s) => s.state === "active") ?? steps[steps.length - 1];
  return (
    <div className="pk-fade flex items-center gap-2 py-2 text-[12.5px] text-fg-muted" role="status" aria-live="polite">
      <Loader2 className="size-3.5 animate-spin" />
      <span className="truncate">{cur?.label ?? "Working"}…</span>
      <span className="ml-auto font-mono text-[11px] tabular-nums text-fg-subtle">{elapsed.toFixed(0)} s</span>
    </div>
  );
}
