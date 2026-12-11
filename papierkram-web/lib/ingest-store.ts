// Live ingest progress from the brain API's SSE stream (GET /events), shown as toasts and on cards.
// Status: uploading (browser) → inbox → reading → card → ready | needs_review; "failed" when the upload itself failed.
import { create } from "zustand";
import { api, brainUrl } from "./brain";

export type IngestEvent = {
  id: string;
  status: string;
  title?: string;
  category?: string;
  kind?: string;
  summary?: string;
  error?: string;
  duplicate?: boolean;
  /** "Due 15.12: pay 63,08 €" when the file has a deadline in the next 14 days (BRAIN_HUB §5a). */
  due?: string;
};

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

const DUE_DAYS = 14;
const checked = new Set<string>();

const dayMs = 86_400_000;
const fmtDate = (iso: string) => {
  const [, m, d] = iso.split("-");
  return `${d}.${m}`;
};
const fmtMoney = (amount: number, currency: string) =>
  new Intl.NumberFormat("de-DE", { style: "currency", currency: currency || "EUR" }).format(amount);

/** Once a new file is ready: if it has a deadline in the next 14 days, attach a due line to its toast. */
async function checkDue(id: string) {
  if (checked.has(id)) return;
  checked.add(id);
  try {
    const it = await api.item(id);
    const today = new Date(new Date().toISOString().slice(0, 10)).getTime();
    const soon = (it.verticals.deadlines ?? [])
      .filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d.date))
      .map((d) => ({ ...d, t: new Date(d.date).getTime() }))
      .filter((d) => d.t >= today && d.t - today <= DUE_DAYS * dayMs)
      .sort((a, b) => a.t - b.t)[0];
    if (!soon) return;
    const money = (it.verticals.money ?? []).find((m) => m.amount > 0);
    const what = money ? `pay ${fmtMoney(money.amount, money.currency)}` : soon.what;
    useIngest.getState().upsert({ id, status: "ready", due: `Due ${fmtDate(soon.date)}: ${what}` });
  } catch {
    /* the toast simply has no due line */
  }
}

let started = false;
export function startIngestEvents() {
  if (started || typeof window === "undefined") return;
  started = true;
  const es = new EventSource(brainUrl("/events"));
  es.onmessage = (m) => {
    try {
      const e = JSON.parse(m.data) as IngestEvent;
      // due check only for files this tab is already following (it added them or saw them being read)
      const known = !!useIngest.getState().items[e.id];
      useIngest.getState().upsert(e);
      if (e.status === "ready" && known) void checkDue(e.id);
    } catch {
      /* ignore keep-alives */
    }
  };
}

