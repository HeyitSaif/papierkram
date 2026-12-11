// Live ingest progress from the brain API's SSE stream (GET /events), shown as toasts and on cards.
import { create } from "zustand";
import { brainUrl } from "./brain";

export type IngestEvent = { id: string; status: string; title?: string; category?: string; kind?: string; summary?: string; error?: string };

type IngestState = {
  items: Record<string, IngestEvent & { at: number }>;
  version: number; // bumps on every event so viewers can refetch
  upsert: (e: IngestEvent) => void;
  dismiss: (id: string) => void;
};

export const useIngest = create<IngestState>((set) => ({
  items: {},
  version: 0,
  upsert: (e) => set((s) => ({ items: { ...s.items, [e.id]: { ...s.items[e.id], ...e, at: Date.now() } }, version: s.version + 1 })),
  dismiss: (id) => set((s) => {
    const items = { ...s.items };
    delete items[id];
    return { items };
  }),
}));

let started = false;
export function startIngestEvents() {
  if (started || typeof window === "undefined") return;
  started = true;
  const es = new EventSource(brainUrl("/events"));
  es.onmessage = (m) => {
    try {
      useIngest.getState().upsert(JSON.parse(m.data) as IngestEvent);
    } catch {
      /* ignore keep-alives */
    }
  };
}
