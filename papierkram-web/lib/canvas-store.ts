// The right pane is driven by TOOL RESULTS (and the speculative /search on submit), never by model text.
import { create } from "zustand";
import type { DeadlineEvent, ItemCard, SearchResponse } from "./brain";
import type { ValidatedCanvas } from "./blocks";

export type View =
  | { type: "home" }
  | { type: "results"; query: string; mode: SearchResponse["mode"]; items: ItemCard[]; source: "speculative" | "tool" }
  | { type: "viewer"; id: string; start_s?: number; page?: number; query?: string; more?: ItemCard[] }
  | { type: "folder"; path: string }
  | { type: "timeline"; title: string; events: DeadlineEvent[] }
  | { type: "generated"; canvas: ValidatedCanvas }
  | { type: "empty"; query: string };

type CanvasState = {
  history: View[];
  index: number;
  layout: "grid" | "list";
  factsOpen: boolean;
  appliedToolCalls: Record<string, true>;
  current: () => View;
  show: (v: View) => void;
  /** Apply a tool result once per toolCallId (tool UIs re-render while streaming). */
  applyToolResult: (toolCallId: string, v: View) => void;
  back: () => void;
  forward: () => void;
  setLayout: (l: "grid" | "list") => void;
  setFactsOpen: (o: boolean) => void;
};

function sameView(a: View | undefined, b: View) {
  return !!a && JSON.stringify(a) === JSON.stringify(b);
}

export const useCanvas = create<CanvasState>((set, get) => ({
  history: [{ type: "home" }],
  index: 0,
  layout: "grid",
  factsOpen: true,
  appliedToolCalls: {},
  current: () => get().history[get().index],
  show: (v) =>
    set((s) => {
      const cur = s.history[s.index];
      if (sameView(cur, v)) return s;
      // a tool result for the same query replaces the speculative paint instead of stacking history
      const replace = cur?.type === "results" && cur.source === "speculative";
      const base = s.history.slice(0, replace ? s.index : s.index + 1);
      const history = [...base, v].slice(-50);
      return { history, index: history.length - 1 };
    }),
  applyToolResult: (toolCallId, v) => {
    if (get().appliedToolCalls[toolCallId]) return;
    set((s) => ({ appliedToolCalls: { ...s.appliedToolCalls, [toolCallId]: true } }));
    get().show(v);
  },
  back: () => set((s) => ({ index: Math.max(0, s.index - 1) })),
  forward: () => set((s) => ({ index: Math.min(s.history.length - 1, s.index + 1) })),
  setLayout: (layout) => set({ layout }),
  setFactsOpen: (factsOpen) => set({ factsOpen }),
}));

/** Map a /search response to a canvas view (DESIGN.md "Canvas modes"). */
export function viewFromSearch(res: SearchResponse, source: "speculative" | "tool"): View {
  if (res.mode === "none" || res.results.length === 0) return { type: "empty", query: res.query };
  if (res.mode === "single") {
    const top = res.results[0];
    return { type: "viewer", id: top.id, start_s: top.hit?.start_s, page: top.hit?.page, query: res.query, more: res.results.slice(1) };
  }
  return { type: "results", query: res.query, mode: res.mode, items: res.results, source };
}
