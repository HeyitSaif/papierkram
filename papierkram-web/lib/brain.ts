// Shared contract with the brain API (Papierkram/plan/ARCHITECTURE.md: ItemCard, /search, /items).
// The browser only talks to /api/brain/* on this origin; the Next route proxies to 127.0.0.1:8765.

export type Kind = "image" | "pdf" | "audio" | "video" | "text" | "email" | "other";

export type Hit = { start_s?: number; page?: number; snippet?: string };

export type ItemCard = {
  id: string;
  title: string;
  summary: string;
  kind: Kind;
  mime: string;
  category: string;
  doc_date: string | null;
  path: string;
  thumb_url: string;
  file_url: string;
  score: number;
  why: string[];
  hit?: Hit;
  // additions beyond the ARCHITECTURE.md contract (noted there under "Findings while building")
  status?: string;
  name?: string;
  urgency?: string | null;
  sensitivity?: string | null;
  duration_s?: number | null;
};

export type Verticals = {
  title: string;
  summary: string;
  category: string;
  doc_type: string;
  doc_date: string | null;
  sender: string | null;
  people: string[];
  orgs: string[];
  places: string[];
  deadlines: { date: string; what: string }[];
  money: { amount: number; currency: string; what: string }[];
  reference_ids: string[];
  actions: string[];
  decisions: string[];
  items: { name: string; price: number | null }[];
  keywords: string[];
  language: string[];
  urgency: string;
  sensitivity: string;
  questions: string[];
};

export type Segment = { chunk: number; start_s: number | null; end_s: number | null; page: number | null; text: string };

export type ItemFull = ItemCard & {
  verticals: Partial<Verticals>;
  full_text: string;
  segments: Segment[];
  related: ItemCard[];
  size?: number;
  pages?: number | null;
  timings?: Record<string, unknown>;
};

export type SearchResponse = {
  query: string;
  parsed: Record<string, unknown>;
  mode: "single" | "many" | "none";
  reason?: string;
  results: ItemCard[];
  took_ms?: number;
};

export type DeadlineEvent = { date: string; label: string; who?: string | null; id: string; urgency?: string | null; item: ItemCard };

/** GET /due-soon (API_GUIDE §4): open deadlines grouped by code, done ones hidden, amount when it is a payment. */
export type DueEntry = DeadlineEvent & { money?: string | null; refs?: string[] };
export type DueSoon = {
  today: string; days: number;
  counts: Record<string, number>;
  groups: { overdue: DueEntry[]; today: DueEntry[]; next_7_days: DueEntry[]; later: DueEntry[] };
};

export type BrowseResponse = {
  path: string;
  breadcrumb: { name: string; path: string }[];
  folders: { path: string; name: string; count: number; from: string | null; to: string | null }[];
  items: ItemCard[];
};

export const BRAIN_PREFIX = "/api/brain";

/** Browser URL for an API-relative path such as `/items/f_x/thumb`. */
export function brainUrl(p: string) {
  return BRAIN_PREFIX + (p.startsWith("/") ? p : `/${p}`);
}

export const thumbUrl = (id: string) => brainUrl(`/items/${id}/thumb`);
export const fileUrl = (id: string) => brainUrl(`/items/${id}/file`);

async function getJson<T>(p: string): Promise<T> {
  const r = await fetch(brainUrl(p), { cache: "no-store" });
  if (!r.ok) throw new Error(`${p}: ${r.status}`);
  return (await r.json()) as T;
}

export const api = {
  search: (q: string, extra: Record<string, string> = {}) =>
    getJson<SearchResponse>(`/search?${new URLSearchParams({ q, ...extra }).toString()}`),
  item: (id: string) => getJson<ItemFull>(`/items/${id}`),
  browse: (path: string) => getJson<BrowseResponse>(`/browse?${new URLSearchParams({ path })}`),
  deadlines: (from?: string, to?: string) =>
    getJson<{ events: DeadlineEvent[] }>(
      `/deadlines?${new URLSearchParams({ ...(from ? { from } : {}), ...(to ? { to } : {}) })}`,
    ),
  dueSoon: (days = 31, overdueDays = 30) =>
    getJson<DueSoon>(`/due-soon?${new URLSearchParams({ days: String(days), overdue_days: String(overdueDays) })}`),
  recent: (limit = 24) => getJson<{ items: ItemCard[] }>(`/recent?limit=${limit}`),
  stats: () => getJson<Record<string, unknown>>(`/stats`),
  ingest: async (files: File[]) => {
    const fd = new FormData();
    for (const f of files) fd.append("files", f, f.name);
    const r = await fetch(brainUrl("/ingest"), { method: "POST", body: fd });
    if (!r.ok) throw new Error(`ingest: ${r.status}`);
    return (await r.json()) as { id: string; status: string; title: string; path: string; kind?: string; duplicate?: boolean }[];
  },
};

// v2 proactive cards (API_GUIDE.md §4d). Live updates arrive on /events as a NAMED event:
// es.addEventListener("draft", (e) => JSON.parse(e.data) as DraftCard)  (es.onmessage keeps getting ingest progress only)
export type DraftStatus = "ready" | "blocked" | "stale" | "approved" | "dismissed";
export type DraftCard = {
  draft_id: string; item_id: string; case_id: string | null;
  skill: string;                                   // "pay-invoice" | "appointment-checklist" | "reply-letter" | ...
  status: DraftStatus;
  title: string; why: string;                      // "Pay 63,08 € to the Beitragsservice" / why it matters, with the link
  due: string | null; urgency: "none" | "low" | "high" | "overdue";
  slots: Record<string, string | number | null>;   // payee, iban, amount, currency, reference, date, time, place, ...
  body: string | null; gloss: string | null;       // the letter (German), and the reading aid (English)
  checklist: { label: string; state: "have" | "missing" | "bring" | "partial"; item_id?: string; note?: string }[] | null;
  checks: { name: string; ok: boolean; note?: string }[];   // a failed check sets status "blocked"; the card still shows
  sources: { item_id: string; title: string; why: string; quote?: string }[];
  outputs: ("copy" | "ics" | "epc" | "print" | "txt" | "mailto" | "pdf" | "qr" | "zip")[];  // epc = GiroCode text (GET /drafts/{id}/epc)
  updated_at: string;
};
