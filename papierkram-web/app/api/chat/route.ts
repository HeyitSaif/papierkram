// Chat: AI SDK v7 streamText against the local llama-server (OpenAI-compatible) with six tools that call the
// brain API on 127.0.0.1:8765. Tool results drive the canvas; the model gets a compact text version of each result
// (toModelOutput). The model can FIND files (search_files) and UNDERSTAND them (read_files: facts + text + linked
// files), so it can explain a file, answer questions about its content, and connect several files.
import { createOpenAICompatible } from "@ai-sdk/openai-compatible";
import { convertToModelMessages, isStepCount, streamText, tool, type StreamTextTransform, type ToolSet, type UIMessage } from "ai";
import { z } from "zod";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 120;

const BRAIN = process.env.BRAIN_URL ?? "http://127.0.0.1:8765";
const llama = createOpenAICompatible({
  name: "llama-server",
  baseURL: process.env.CHAT_BASE_URL ?? "http://127.0.0.1:8080/v1",
  includeUsage: true,
});
const model = llama.chatModel(process.env.CHAT_MODEL ?? "qwen3.5-4b");

async function brain<T = unknown>(path: string, params: Record<string, string | number | undefined> = {}): Promise<T> {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") qs.set(k, String(v));
  const r = await fetch(`${BRAIN}${path}${qs.size ? `?${qs}` : ""}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`brain ${path}: ${r.status}`);
  return (await r.json()) as T;
}

async function brainSend<T = unknown>(method: "POST" | "PATCH", path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BRAIN}${path}`, { method, cache: "no-store", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(`brain ${path}: ${r.status} ${(await r.text()).slice(0, 200)}`);
  return (await r.json()) as T;
}

type Draft = {
  draft_id: string; item_id: string; skill: string; status: string; title: string; why: string; due: string | null;
  slots: Record<string, unknown>; body: string | null; gloss: string | null;
  checklist: { label: string; state: string; note?: string }[] | null; checks: { name: string; ok: boolean; note?: string }[];
};
const draftText = (c: Draft, full = false) =>
  `- ${c.draft_id} [${c.skill}, ${c.status}${c.due ? `, due ${c.due}` : ""}] ${c.title}. ${c.why}` +
  (c.status === "blocked" && c.checks.some((k) => !k.ok) ? " Blocked because: " + c.checks.filter((k) => !k.ok).map((k) => k.note || k.name).join("; ") + "." : "") +
  (!full && c.checklist?.length ? ` Found: ${c.checklist.filter((x) => x.state === "have").map((x) => x.label).join(", ") || "none"}.` +
    (c.checklist.some((x) => x.state !== "have") ? ` Still to get: ${c.checklist.filter((x) => x.state !== "have").map((x) => `${x.label} (${x.state})`).join(", ")}.` : " Nothing missing.") : "") +
  (full ? (c.checklist?.length ? "\n  Checklist: " + c.checklist.map((x) => `${x.label}: ${x.state}${x.note ? ` (${x.note})` : ""}`).join("; ") : "") +
    (c.status !== "blocked" && c.checks.some((k) => !k.ok) ? "\n  To check: " + c.checks.filter((k) => !k.ok).map((k) => k.note || k.name).join("; ") : "") +
    (c.gloss ? `\n  What the letter does: ${c.gloss}` : "") : "");

type DueRow = { date: string; label: string; id: string; item: Card; money: string | null; days_left: number; also: { id: string; title: string }[] };
type Card = {
  id: string; title: string; summary: string; kind: string; category: string; doc_date: string | null;
  why: string[]; hit?: { start_s?: number; page?: number; snippet?: string }; sensitivity?: string | null;
  status?: string; thumb_url?: string; file_url?: string; mime?: string; path?: string; score?: number; name?: string;
  duration_s?: number | null; urgency?: string | null;
};
type FileContext = {
  id: string; card: Card; title: string; kind: string; category: string; doc_date: string | null; summary: string;
  facts: Record<string, unknown>; text: string; text_is_whole: boolean;
  related: { id: string; title: string; category: string; doc_date: string | null; why?: string; passage?: string | null }[];
  cards?: { draft_id: string; skill: string; status: string; title: string; why: string; due: string | null }[];
};
type ContextRes = { question: string; files: FileContext[]; missing: string[] };
type SearchRes = { query: string; mode: "single" | "many" | "none"; reason?: string; results: Card[]; took_ms?: number;
  context?: FileContext[]; rescued?: boolean; checked?: string };

const CATEGORIES = ["letters", "bills", "contracts", "ids", "health", "tax", "work", "meetings", "food", "travel", "home",
  "receipts", "photos", "notes", "other"] as const;
const VERTICALS = ["title", "summary", "category", "doc_type", "doc_date", "sender", "deadlines", "money", "urgency",
  "sensitivity", "people", "orgs", "places", "reference_ids", "actions", "decisions", "items", "keywords", "language", "questions"];
// words a small model uses for compare fields -> the stored vertical that holds them
const FIELD_ALIASES: Record<string, string> = {
  price: "items", prices: "items", cost: "items", costs: "items", dish: "items", dishes: "items", menu: "items",
  vegan: "items", food: "items", amount: "money", amounts: "money", total: "money", totals: "money", due: "deadlines",
  deadline: "deadlines", date: "doc_date", dates: "doc_date", from: "sender", who: "sender", todo: "actions", todos: "actions",
};

const unmark = (s?: string) => (s ?? "").replace(/[«»]/g, "");
const line = (c: Card) =>
  `- ${c.id} | ${c.title} | ${c.kind}/${c.category} | ${c.doc_date ?? "no date"}` +
  (c.hit?.start_s != null ? ` | at ${c.hit.start_s}s` : "") + (c.summary ? ` | ${c.summary.slice(0, 180)}` : "");

function fmtFact(k: string, v: unknown): string {
  if (Array.isArray(v) && (k === "deadlines" || k === "money")) {
    return v.slice(0, 20).map((x) => {
      const o = (x ?? {}) as Record<string, unknown>;
      if (k === "deadlines") return `${o.date ?? "?"}: ${o.what ?? o.label ?? ""}${o.basis ? ` (${o.basis})` : ""}`;
      return `${o.amount ?? "?"} ${o.currency ?? ""}${o.what ? ` (${o.what})` : ""}`.replace(/ +/g, " ");
    }).join("; ");
  }
  if (Array.isArray(v)) {
    return v.slice(0, 30).map((x) => (typeof x === "object" && x ? Object.values(x as object).filter((y) => y != null && y !== "").join(" ") : String(x))).join("; ");
  }
  return typeof v === "object" && v ? JSON.stringify(v) : String(v);
}

/** One file as the model reads it (Fable review 11 Dec: half the tokens, fewer party mix-ups). With the whole text in the
 *  prompt only the checked dates go on top of it; the 2B summary and actions repeat the text and are sometimes wrong.
 *  `shown` = ids already in this result, so they are not listed again as linked files. */
function fmtFile(f: FileContext, maxText = 2500, shown: string[] = []): string {
  const fa = f.facts as Record<string, unknown>;
  const whole = f.text_is_whole;
  const dl = (fa.deadlines as { date?: string; what?: string }[] | undefined) ?? [];
  const rows = [dl.length ? "Dates to act on (checked): " + dl.map((d) => `${d.date} ${d.what ?? ""}`).join("; ") : ""];
  if (Array.isArray(fa.items) && ["food", "bills", "receipts"].includes(f.category)) rows.push(`Items: ${fmtFact("items", fa.items)}`);
  if (!whole) {
    if (f.summary) rows.push(`Summary: ${f.summary}`);
    if (fa.money) rows.push(`Amounts: ${fmtFact("money", fa.money)}`);
    if (fa.reference_ids) rows.push(`Reference numbers: ${fmtFact("reference_ids", fa.reference_ids)}`);
    for (const k of ["actions", "decisions"]) if (fa[k]) rows.push(`${k}: ${fmtFact(k, fa[k])}`);
  }
  const rel = f.related.filter((r) => !shown.includes(r.id)).slice(0, 3);
  const label = f.kind === "audio" ? "Transcript (speakers are not labelled: work out who says \"I\" and \"we\" before you attribute anything)"
    : whole ? "Full text" : "Most relevant passages";
  return [`FILE "${f.title}" (id ${f.id}): ${f.kind}, ${f.category}, ${f.doc_date ?? "no date"}${fa.sender && f.kind !== "audio" ? `, from ${fa.sender}` : ""}`,
    ...rows, `${label}:\n<<<\n${f.text.slice(0, maxText).trim()}\n>>>`,
    rel.length ? "Linked files:\n" + rel.map((r) => `- "${r.title}" (id ${r.id}${r.why ? `; ${r.why}` : ""})${r.passage ? `: "${r.passage.slice(0, 220)}"` : ""}`).join("\n") : "",
    f.cards?.length ? "Already prepared (tell the user; the card is on the Today panel):\n" + f.cards.map((c) => `- [${c.skill}, ${c.status}] ${c.title}. ${c.why}`).join("\n") : ""]
    .filter(Boolean).join("\n");
}

/** "vegan dishes under 12 euros": filter the stored items in code, so the model reads out a checked list instead of
 *  judging each dish itself (browser QA 11 Dec: the 4B model called Tom Kha Gai vegan). */
function checkedItems(files: FileContext[], question: string): string {
  const diet = /\bvegan/i.test(question) ? /vegan/i : /vegetari/i.test(question) ? /vegan|vegetari/i : null;
  const m = question.match(/(?:under|below|less than|cheaper than|unter|weniger als|max(?:imal)?|<)\s*(\d+(?:[.,]\d+)?)/i);
  const max = m ? parseFloat(m[1].replace(",", ".")) : null;
  if (!diet && max == null) return "";
  const rows = files.filter((f) => Array.isArray(f.facts.items) && (f.facts.items as unknown[]).length).map((f) => {
    const hits = (f.facts.items as { name?: string; price?: number | null }[]).filter((it) =>
      (!diet || diet.test(it.name ?? "")) && (max == null || (typeof it.price === "number" && it.price < max)));
    return `- ${f.title}: ${hits.length ? hits.map((it) => `${it.name}${typeof it.price === "number" ? ` ${it.price.toFixed(2)} €` : ""}`).join("; ") : "none"}`;
  });
  if (!rows.length) return "";
  const what = [diet ? (diet.source.includes("vegetari") ? "vegetarian" : "vegan") : "", max != null ? `under ${max} €` : ""].filter(Boolean).join(", ");
  return `\nItems that match (${what}), checked by code against the printed menus. Use exactly this list, add nothing:\n${rows.join("\n")}\n`;
}

// Tool outputs must not depend on the current turn: the AI SDK re-renders every earlier tool result on each request, so
// anything turn-specific here (language, voice, the question) would rewrite history and void llama-server's prompt cache
// (agy review 11 Dec). Language and length come from the note on the user's message instead.
const ANSWER_RULE = "Answer in the language the note on the user's message names, from these files only: what it means for the user and what to do by when. " +
  "Copy dates, amounts, names and reference numbers exactly. Never work out a date or a sum yourself, and never add a number, dose or earlier value the files do not state: use the \"Dates to act on\" lines, and leave a vague date (\"Ende Februar\") as written. " +
  "Say who writes, says or wants each thing (the \"from\" of its file) and keep the two sides of a dispute apart; in a letter \"wir/unsere\" is the sender, \"Sie/Ihre\" the recipient. " +
  "Name files by title, never by id. Recordings have speech-recognition errors: skip words that make no sense. If the files do not say it, say so. Keep to the length the note asks for.";

type Screen = { screen_id: string; app: string; title: string; screen_text: string; matches: Card[]; hints: string[] };
type Ctx = {
  userText: string; lang: "German" | "English"; open?: { id: string; title?: string } | null; voice?: boolean;
  client?: "web" | "bubble"; screen?: Screen | null;
};


// What the user is looking at (POST /screen/context on the brain). It goes into the user's own turn, not the system prompt:
// the system prompt stays the same between questions (llama-server reuses its cache) and the 4B follows notes in the user turn.
function screenNote(s: Screen): string {
  const files = s.matches.slice(0, 5).map((m) => `- "${m.title}" (${m.id}, ${m.category}, ${m.doc_date ?? "no date"}; matched by ${m.why.join("+")})`);
  return `\n\n(On my screen now: ${s.app || "an app"}${s.title ? `, window "${s.title}"` : ""}. Text on screen:\n"""${s.screen_text.slice(0, 1200)}"""` +
    (s.hints.length ? `\nLinks to my files: ${s.hints.slice(0, 3).join("; ")}` : "") +
    (files.length ? `\nMy files that match the screen:\n${files.join("\n")}\nUse read_files with these ids when the question is about what is on screen.` : "") + ")";
}


// The 4B model follows a note in the user's own turn more than the system prompt, so voice mode adds one there.
const VOICE_NOTE = "\n\n(Voice mode: answer in at most 2 short spoken sentences, plain text, no list.)";

// Voice mode safety net: whatever the model writes, the stream that reaches speechSynthesis has no markdown and no
// file ids. Text is held back to the last space (and before an unclosed "(") so a split "**" or id is cleaned whole.
const ID_GROUP = /\(\s*f_[a-z0-9]{5}(?:\s*,\s*f_[a-z0-9]{5})*\s*\)|\bf_[a-z0-9]{5}\b/g;
const speakText = (t: string) => t.replace(ID_GROUP, "").replace(/[*_#`]+/g, "").replace(/(^|\s)[-•](?=\s)/g, "$1")
  .replace(/\s*\n+\s*/g, " ").replace(/ {2,}/g, " ").replace(/ ([.,;:])/g, "$1");
function speakable<T extends ToolSet>(): StreamTextTransform<T> {
  return () => {
    const held = new Map<string, string>();
    return new TransformStream({
      transform(part, ctl) {
        if (part.type === "text-delta") {
          const buf = (held.get(part.id) ?? "") + part.text;
          const open = buf.lastIndexOf("(");
          let cut = Math.max(buf.lastIndexOf(" "), buf.lastIndexOf("\n"));
          if (open > buf.lastIndexOf(")") && open < cut) cut = open;
          if (cut <= 0) { held.set(part.id, buf); return; }
          held.set(part.id, buf.slice(cut));
          const text = speakText(buf.slice(0, cut));
          if (text) ctl.enqueue({ ...part, text });
          return;
        }
        if (part.type === "text-end") {
          const rest = speakText(held.get(part.id) ?? "");
          held.delete(part.id);
          if (rest) ctl.enqueue({ type: "text-delta", id: part.id, text: rest });
        }
        ctl.enqueue(part);
      },
    });
  };
}

// "What's going on with my flat?" wants several files read and connected, not one best match.
const SYNTHESIS = /\b(going on|what'?s up with|everything (about|on)|all about|overview|status of|connect\w*|belong|related|was ist (los|mit)|wie steht|alles (über|zu)|überblick|zusammenhang)\b/i;

const DE_WORDS = new Set(["was", "wer", "wie", "wann", "warum", "ich", "mir", "mich", "mein", "meine", "der", "die", "das", "den", "dem", "hat",
  "habe", "ist", "sind", "und", "oder", "nicht", "zeig", "zeige", "bitte", "muss", "soll", "gesagt", "welche", "welcher", "für", "über", "dieser", "diese"]);
function detectLang(text: string): "German" | "English" {
  const w = text.toLowerCase().match(/[a-zäöüß]+/g) ?? [];
  // "was" is German only as the first word ("Was hat…"); in "Which medication was changed?" it is English
  const de = w.filter((x, i) => DE_WORDS.has(x) && (x !== "was" || i === 0)).length;
  return /[äöüß]/.test(text) || de / Math.max(w.length, 1) >= 0.2 ? "German" : "English";
}

function makeTools(ctx: Ctx) {
  const readContext = (ids: string[], q: string) =>
    brain<ContextRes>("/context", { ids: ids.join(","), q: q || ctx.userText });

  return {
    search_files: tool({
      description: "Find the user's files (letters, bills, menus, voice memos, meeting notes, photos). Use for 'bring me / " +
        "show / find / did I / who said' questions. The right pane shows the results. A single clear match comes with " +
        "its content, so you can answer from it directly.",
      inputSchema: z.object({
        query: z.string().describe("The user's key words: names, numbers, places, things (German or English)"),
        kind: z.enum(["image", "pdf", "audio", "text"]).optional().describe("Only when the user names a file type"),
        category: z.enum(CATEGORIES).optional().describe("Only when the user names a kind of file, e.g. 'my menus'. Never guess."),
        from: z.string().optional().describe("ISO date YYYY-MM-DD"),
        to: z.string().optional().describe("ISO date YYYY-MM-DD"),
      }),
      execute: async ({ query, kind, category, from, to }): Promise<SearchRes> => {
        let res = await brain<SearchRes>("/search", { q: query, kind, category, from, to, limit: 20 });
        // Small models shorten questions and guess filters ("Telefonat", category "meetings"). Search the user's own
        // words too, WITHOUT the model's filters; a clear single hit there wins (Fable review D1, QA 11 Dec).
        const raw = ctx.userText;
        if (raw && raw.toLowerCase() !== query.trim().toLowerCase()) {
          const own = await brain<SearchRes>("/search", { q: raw, limit: 20 }).catch(() => null);
          if (own && own.mode === "single" && (res.mode !== "single" || res.results[0]?.id !== own.results[0]?.id)) {
            res = { ...own, rescued: true };
          } else if (own && res.mode === "none" && own.mode !== "none") {
            res = { ...own, rescued: true };
          }
        }
        if (SYNTHESIS.test(raw) && res.results.length) {
          // read the top files plus the files linked to the best one, so the answer can connect them
          const top = res.results.slice(0, 3).map((r) => r.id);
          const c = await readContext(top, raw).catch(() => null);
          const linked = (c?.files[0]?.related ?? []).map((r) => r.id).filter((id) => !top.includes(id)).slice(0, 2);
          const c2 = linked.length ? await readContext([...top, ...linked], raw).catch(() => null) : c;
          if (c2?.files.length) res = { ...res, mode: c2.files.length > 1 ? "many" : res.mode, context: c2.files, checked: checkedItems(c2.files, raw) };
        } else if (res.mode === "single" && res.results[0]) {
          const c = await readContext([res.results[0].id], raw || query).catch(() => null);
          if (c?.files.length) res.context = c.files;
        }
        return res;
      },
      toModelOutput: ({ output }) => {
        const o = output as SearchRes;
        if (o.mode === "none" || !o.results.length) {
          return { type: "text", value: `No files found for "${o.query}". Say so and suggest 2 other searches.` };
        }
        if (o.context && o.context.length > 1) {
          return { type: "text", value: `${o.context.length} related files, shown on the right. Do not search again.\n\n` +
            `${o.context.map((f) => fmtFile(f, 900, o.context!.map((x) => x.id))).join("\n\n")}\n${o.checked ?? ""}\n${ANSWER_RULE}` +
            " Connect the files in at most 5 bullets of one sentence, one per file that matters, each starting with the file's title in bold; no headings and no extra to-do list (fewer if the note asks for less)." };
        }
        if (o.mode === "single") {
          const top = o.results[0];
          const passage = top.hit?.snippet ? `Matching passage${top.hit.start_s != null ? ` (at ${top.hit.start_s}s)` : ""}: ${unmark(top.hit.snippet)}\n` : "";
          const body = o.context?.length ? fmtFile(o.context[0]) : line(top);
          return { type: "text", value: `One clear match, already open on the right. Do not search again.\n${passage}${body}\n${ANSWER_RULE}` };
        }
        return { type: "text", value: [`${o.results.length} files, shown on the right:`, ...o.results.slice(0, 8).map(line),
          "If the user asked about their content (what they say, what to do, how much, who said what), call read_files with the relevant ids. Otherwise answer in one sentence."].join("\n") };
      },
    }),

    read_files: tool({
      description: "Read 1-5 files to understand them: their facts (sender, deadlines, money, actions, decisions, items), " +
        "their text, and the files linked to them. Use it to explain what a file says or means, what the user has to do, " +
        "to answer any question about content, or to connect several files ('what is going on with my taxes?').",
      inputSchema: z.object({
        ids: z.array(z.string()).min(1).max(5).describe("File ids from earlier results, e.g. f_ab12c"),
        question: z.string().describe("The user's question, in their words"),
      }),
      execute: async ({ ids, question }) => {
        const c = await readContext(ids, question);
        return { ok: c.files.length > 0, ...c, checked: checkedItems(c.files, `${ctx.userText} ${question}`) };
      },
      toModelOutput: ({ output }) => {
        const o = output as ContextRes & { ok: boolean; checked?: string };
        if (!o.ok) return { type: "text", value: `These ids do not exist: ${o.missing.join(", ")}. Call search_files first and use the ids it returns.` };
        const per = o.files.length > 2 ? 1200 : 2500;
        const miss = o.missing.length ? `\n(Unknown ids skipped: ${o.missing.join(", ")})` : "";
        return { type: "text", value: `${o.files.map((f) => fmtFile(f, per, o.files.length > 1 ? o.files.map((x) => x.id) : [])).join("\n\n")}${miss}\n${o.checked ?? ""}\n${ANSWER_RULE}` +
          (o.files.length > 1 ? " Connect the files in at most 5 bullets of one sentence, one per file that matters, each starting with the file's title in bold; no headings and no extra to-do list (fewer if the note asks for less)." : "") };
      },
    }),

    open_file: tool({
      description: "Show one file by id in the right pane (viewer + facts). Use when the user points at a file ('open the second one').",
      inputSchema: z.object({ id: z.string().describe("Item id like f_ab12c") }),
      execute: async ({ id }) => {
        const c = await readContext([id], ctx.userText);
        if (!c.files.length) return { ok: false as const, id };
        return { ok: true as const, id, title: c.files[0].title, start_s: c.files[0].card.hit?.start_s, context: c.files[0] };
      },
      toModelOutput: ({ output }) => {
        const o = output as { ok: boolean; id: string; context?: FileContext };
        if (!o.ok || !o.context) return { type: "text", value: `No file ${o.id}. Call search_files first.` };
        return { type: "text", value: `Opened on the right.\n${fmtFile(o.context)}\n${ANSWER_RULE}` };
      },
    }),

    browse_folder: tool({
      description: "Show a folder of the brain, e.g. 'brain/food/2026-12' or 'brain/tax'.",
      inputSchema: z.object({ path: z.string().describe("Folder path starting with brain/") }),
      execute: async ({ path }) => brain<{ path: string; folders: { name: string; count: number }[]; items: Card[] }>("/browse", { path }),
      toModelOutput: ({ output }) => {
        const o = output as { path: string; folders: { name: string; count: number }[]; items: Card[] };
        return { type: "text", value: `Folder ${o.path}: ${o.folders.map((f) => `${f.name} (${f.count})`).join(", ") || "no sub-folders"}; ${o.items.length} files.\n${o.items.slice(0, 8).map(line).join("\n")}` };
      },
    }),

    get_deadlines: tool({
      description: "Open deadlines and payments across all files: 'what's due', 'what do I have to pay', 'anything overdue', " +
        "'what do I have to do this month / before Christmas'. Dates and amounts are checked against the files; paid bills are left out.",
      inputSchema: z.object({ from: z.string().optional().describe("ISO date"), to: z.string().optional().describe("ISO date") }),
      // Reads /due-soon (Fable review §2.5): open rows only, overdue included, one row per matter, amount from the bill
      execute: async ({ from, to }) => {
        const t0 = today();
        const days = to ? Math.max(1, Math.round((Date.parse(to) - Date.parse(t0)) / 86400000)) : 30;
        const d = await brain<{ groups: Record<string, DueRow[]> }>("/due-soon", { days: Math.min(days, 365), overdue_days: 60 });
        const rows = Object.values(d.groups).flat().filter((e) => !from || from <= t0 || e.date >= from)
          .sort((a, b) => a.date.localeCompare(b.date));
        return { events: rows, today: t0 };
      },
      toModelOutput: ({ output }) => {
        const o = output as { events: DueRow[]; today?: string };
        if (!o.events.length) return { type: "text", value: "Nothing open in that time." };
        const paid = o.events.slice(0, 15).filter((e) => e.money);
        const total = paid.length > 1 ? `\nSum of the ${paid.length} amounts (added by code, copy it): ` +
          paid.reduce((s, e) => s + parseFloat(e.money!.replace(/[^\d,]/g, "").replace(",", ".")), 0)
            .toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " EUR" : "";
        return { type: "text", value: `${o.events.length} open, shown as a timeline on the right (today is ${o.today ?? ""}):\n` +
          o.events.slice(0, 15).map((e) => `- ${e.date} (${e.days_left < 0 ? `OVERDUE by ${-e.days_left} days` : `in ${e.days_left} days`}): ` +
            `${e.label}${e.money ? `, amount ${e.money}` : ", no amount"} (file "${e.item.title}", id ${e.id})`).join("\n") + total +
          "\nAnswer in the language the note names: overdue first, then by date, one short line each with date, what, amount and the file's title. " +
          "If the user asked what to pay, list only the lines with an amount. Add nothing that is not in the list." };
      },
    }),

    get_case_memory: tool({
      description: "Everything around ONE file: the files linked to it (same reference number, office, person or fact) with the " +
        "line that proves each link, the open dates of all of them, and the prepared cards. Use it for 'what's going on with X', " +
        "'is this connected to', 'what else belongs to this letter', after you have the file's id.",
      inputSchema: z.object({ id: z.string().describe("file id from search_files or the open file") }),
      execute: async ({ id }) => brain<{ item: Card; summary: string; linked: { id: string; title: string; why: string; passage: string | null }[];
        deadlines: { id: string; date: string; what: string; days_left: number }[]; cards: Draft[] }>(`/items/${encodeURIComponent(id)}/memory`),
      toModelOutput: ({ output }) => {
        const m = output as { item: Card; summary: string; linked: { id: string; title: string; why: string; passage: string | null }[];
          deadlines: { date: string; what: string; days_left: number }[]; cards: Draft[] };
        return { type: "text", value: `${m.item.title}: ${m.summary ?? ""}\n` +
          (m.linked.length ? "Linked files:\n" + m.linked.map((l) => `- ${l.id} "${l.title}" (${l.why})${l.passage ? `: "${l.passage}"` : ""}`).join("\n") : "No linked files.") +
          (m.deadlines.length ? "\nOpen dates: " + m.deadlines.map((d) => `${d.date} ${d.what} (${d.days_left < 0 ? `overdue ${-d.days_left} days` : `in ${d.days_left} days`})`).join("; ") : "") +
          (m.cards.length ? "\nPrepared cards:\n" + m.cards.map((c) => draftText(c)).join("\n") : "") +
          "\nAnswer in the language the note names; name files by title, never by id." };
      },
    }),

    manage_draft: tool({
      description: "Prepared cards (payments, appointment checklists, reply letters). list: the open cards. show: one card in full. " +
        "create: prepare the cards one file supports (item_id). revise: change a card's letter text or slots (the user's edit is kept). " +
        "You can never approve, send, pay or discard: the user does that with the card's buttons.",
      inputSchema: z.object({
        action: z.enum(["list", "show", "create", "revise"]),
        id: z.string().optional().describe("draft_id for show / revise"),
        item_id: z.string().optional().describe("file id for create"),
        body: z.string().optional().describe("new letter text for revise"),
        slots: z.record(z.string(), z.unknown()).optional().describe("changed fields for revise"),
      }),
      execute: async ({ action, id, item_id, body, slots }) => {
        if (action === "list") return { drafts: (await brain<{ drafts: Draft[] }>("/drafts")).drafts };
        if (action === "show" && id) return { drafts: [await brain<Draft>(`/drafts/${encodeURIComponent(id)}`)] };
        if (action === "create" && item_id) return await brainSend<{ drafts: Draft[] }>("POST", "/drafts", { item_id })
          .catch((e: Error) => ({ drafts: [] as Draft[], error: e.message.includes("422") ? "Nothing to prepare for this file." : e.message }));
        if (action === "revise" && id) return { drafts: [await brainSend<Draft>("PATCH", `/drafts/${encodeURIComponent(id)}`, { body, slots })] };
        return { drafts: [] as Draft[], error: `${action} needs ${action === "create" ? "item_id" : "id"}` };
      },
      toModelOutput: ({ output }) => {
        const o = output as { drafts: Draft[]; error?: string };
        if (o.error) return { type: "text", value: o.error };
        if (!o.drafts.length) return { type: "text", value: "No open cards." };
        return { type: "text", value: `${o.drafts.length} card(s), shown on the right:\n` + o.drafts.map((c) => draftText(c, o.drafts.length === 1)).join("\n") +
          "\nAnswer in the language the note names: what is ready, and for a blocked card exactly what is missing (the user gets that first). " +
          "Buttons on each card: Copy, Calendar, Print, Edit (letters), Dismiss, and Mark paid / Done. Never say anything was sent or paid." };
      },
    }),

    render_canvas: tool({
      description: "Only to compare files or draw an overview. Pass file ids from earlier results, never invented data. " +
        "Blocks: file_grid{ids}, file_list{ids}, viewer{id}, compare{ids, fields}, facts{id, keys?}, " +
        "timeline{events:[{date,label,id?}]}, stat{label,value}, markdown{text}. compare fields are stored facts such as " +
        "items, money, deadlines, sender, doc_date.",
      inputSchema: z.object({
        title: z.string(),
        layout: z.enum(["stack", "two-col"]).optional(),
        blocks: z.array(z.record(z.string(), z.unknown())).max(8),
      }),
      // Blocks are validated with zod and drawn in the browser. Here we (1) normalise what a small model gets wrong
      // (fields as a string, made-up field names), (2) refuse ids that do not exist (the model invented "f_abc123"),
      // and (3) hand the model the compared files' facts and text so its answer comes from the files.
      execute: async (spec) => {
        const blocks = spec.blocks.map((b) => {
          if (b.type !== "compare") return b;
          const raw = Array.isArray(b.fields) ? b.fields : typeof b.fields === "string" ? b.fields.split(/[,;/]| and /) : [];
          const fields = [...new Set((raw as unknown[]).map((f) => String(f).trim().toLowerCase())
            .map((f) => FIELD_ALIASES[f] ?? f).filter((f) => VERTICALS.includes(f)))].slice(0, 6);
          return { ...b, fields: fields.length ? fields : ["items"] };
        });
        const ids = new Set<string>();
        for (const b of blocks) {
          if (Array.isArray(b.ids)) (b.ids as unknown[]).forEach((x) => typeof x === "string" && ids.add(x));
          if (typeof b.id === "string") ids.add(b.id);
        }
        const c = ids.size ? await readContext([...ids].slice(0, 5), ctx.userText).catch(() => null) : null;
        if (c && c.missing.length) return { ok: false as const, title: spec.title, blocks: [], unknown: c.missing };
        return { ok: true as const, title: spec.title, layout: spec.layout, blocks, files: c?.files ?? [], checked: checkedItems(c?.files ?? [], ctx.userText) };
      },
      toModelOutput: ({ output }) => {
        const o = output as { ok: boolean; title: string; blocks: unknown[]; unknown?: string[]; files?: FileContext[]; checked?: string };
        if (!o.ok) return { type: "text", value: `Not drawn: these ids do not exist: ${o.unknown?.join(", ")}. Call search_files first and use the ids it returns.` };
        const files = (o.files ?? []).map((f) => fmtFile(f, 1500)).join("\n\n");
        return { type: "text", value: `Drew "${o.title}" on the right.${files ? `\n\n${files}` : ""}\n${o.checked ?? ""}\n${ANSWER_RULE} ` +
          "Go through every file, not only the first." };
      },
    }),
  };
}

const today = () => new Date().toISOString().slice(0, 10);
const monthEnd = () => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth() + 1, 0).toISOString().slice(0, 10); };

// One system prompt for web, bubble and voice, the same on every turn (prompt-cache prefix); the mode is in the note.
const SYSTEM = () => `You are Papierkram, a private assistant that knows the user's own files: letters, bills, menus, voice memos, meeting notes, photos. Everything runs offline on this laptop. Today is ${today()}.
Answer in the language of the user's last message (the note at its end says which), even when the files are in another language.

How to work (call a tool first, with no text before the call; never answer from your own knowledge):
1. FIND with search_files, using the user's key words (names, numbers, places, things). Pass kind or category only when the user names a type of file ("my menus", "the voice memo"); never guess a category.
2. UNDERSTAND: when the user asks what a file says or means, what they have to do, who said what, how much, by when, or wants files explained or connected, use read_files with the ids and the question. A search with "One clear match" already includes the file's content: answer from it directly, without another tool.
3. ANSWER only from what the tools returned:
   - explain in plain words what it is, what it means for the user, and what to do by when;
   - quote dates, amounts, names and reference numbers exactly, and name the file each fact comes from by its title in bold, never by an id like f_ab12c;
   - with several files, connect them (same matter, same deadline, what follows);
   - copy dates exactly from the Facts or the text; never compute or invent a date;
   - keep the parties apart: who wrote each letter, who asks for what, who refuses, who speaks in a recording (client vs. the other side);
   - if the files do not say it, say so; never invent;
   - never answer "I can't access that": anything the user owns (a note, a photo, a memo) is a file, so search_files for it first.
4. SHOW: get_deadlines for "what's due"; manage_draft for "what have you prepared" or to change a prepared letter; get_case_memory for what belongs to one file; render_canvas only to compare or for an overview, with ids from earlier results.
Length: 1-2 sentences when the user only wants files shown; up to 6 sentences or 5 bullets when they want to understand.
If the note says "Floating bubble": at most 3 short sentences, no list; lead with what to do and by when.
If the note says "Voice mode": at most 2 short spoken sentences, plain text (no lists, bold, links or ids); dates and amounts as words ("15. Januar", "168 Euro").
A word or term from the user's papers ("Was heißt Säumniszuschlag?", "what is a Beitragsnummer?"): search_files for it first, then explain it with their own case (amount, date, which letter).
"This file", "this letter", "dieser Brief", "hier" mean the file open on the right (the note says which): use read_files with its id.
Examples:
- "bring me my food menus" -> search_files {"query":"food menus","category":"food"}, then one sentence.
- "Was hat Frau Schneider am Telefon gesagt?" -> search_files {"query":"Frau Schneider Telefon"}, then answer from the match.
- "What does the Finanzamt letter want from me?" -> search_files {"query":"Finanzamt letter"}, then explain: what, by when, what happens if not.
- "What's going on with my taxes?" -> search_files {"query":"Finanzamt Steuer tax"}, then connect the files it returns.
- "what do I have to do this month?" -> get_deadlines {"from":"${today().slice(0, 8)}01","to":"${monthEnd()}"}
- "What do I have to pay before Christmas?" / "Is anything overdue?" -> get_deadlines {"to":"${today().slice(0, 4)}-12-24"} / get_deadlines {}
- "What should I do about the Krankenkasse letter?" -> search_files {"query":"Krankenkasse letter"}, then explain: what, by when, and what is already prepared.
- "What have you prepared for me?" / "Was liegt an?" -> manage_draft {"action":"list"}
- "Was heißt Säumniszuschlag?" -> search_files {"query":"Säumniszuschlag"}, then: what the word means and what it is in their letter.
- "What else belongs to this letter?" -> get_case_memory {"id":"<the file id>"}
- "Compare my menus: which has vegan dishes under 12 euros?" -> search_files {"query":"food menus","category":"food"} (or reuse the ids already found), then render_canvas {"title":"Menus compared","blocks":[{"type":"compare","ids":[the ids],"fields":["items"]}]}, then answer from the files.`;

const MAX_STEPS = 6;

// Adds the per-turn note (language, open file, mode, screen) to the user's messages; the UI keeps showing what they said.
// Earlier user messages get back the exact note they had when they were asked: the client does not keep it, and a
// message that changes between requests voids llama-server's cached prefix from that point on (agy review 11 Dec).
const noteCache = new Map<string, string>();
const msgText = (m: UIMessage) => m.parts.map((p) => (p.type === "text" ? p.text : "")).join(" ").trim();
const langNote = (lang: string) => `\n\n(Answer in ${lang}, even when the files are in another language.`;
function withNotes(messages: UIMessage[], note: string): UIMessage[] {
  const last = messages.map((m) => m.role).lastIndexOf("user");
  return messages.map((m, i) => {
    if (m.role !== "user") return m;
    const key = `${m.id}:${msgText(m).slice(0, 200)}`;
    let n = note;
    if (i === last) {
      if (noteCache.size > 500) noteCache.delete(noteCache.keys().next().value as string);
      noteCache.set(key, note);
    } else {
      n = noteCache.get(key) ?? langNote(detectLang(msgText(m))) + ")";
    }
    return n ? { ...m, parts: [...m.parts, { type: "text" as const, text: n }] } : m;
  });
}

export async function POST(req: Request) {
  const body = (await req.json()) as {
    messages: UIMessage[]; open?: { id: string; title?: string } | null; voice?: boolean;
    client?: string; screen?: { screen_id?: string } | null;
  };
  const lastUser = [...body.messages].reverse().find((m) => m.role === "user");
  const ctx: Ctx = {
    userText: (lastUser?.parts ?? []).map((p) => (p.type === "text" ? p.text : "")).join(" ").trim().slice(0, 300),
    lang: "English",
    open: body.open && typeof body.open.id === "string" ? body.open : null,
    voice: body.voice === true,
    client: body.client === "bubble" ? "bubble" : "web",
    screen: null,
  };
  ctx.lang = detectLang(ctx.userText);
  const sid = body.screen?.screen_id;
  if (typeof sid === "string" && /^s_[a-z0-9]{8}$/.test(sid)) {
    ctx.screen = await brain<Screen>(`/screen/${sid}`).catch(() => null); // expired (10 min) or unknown: answer without it
  }
  // per-turn facts go in the note on the last user message, not in the system prompt: a stable prompt prefix lets
  // llama-server reuse its cache when the user switches language or opens another file (13.3 s -> see demo_check)
  const note = langNote(ctx.lang) +
    (ctx.open ? ` The file open on the right is ${ctx.open.id}${ctx.open.title ? ` "${ctx.open.title}"` : ""}.` : "") + ")" +
    (ctx.voice ? VOICE_NOTE : ctx.client === "bubble" ? "\n\n(Floating bubble: at most 3 short sentences, no list.)" : "") +
    (ctx.screen ? screenNote(ctx.screen) : "");
  const tools = makeTools(ctx);
  const result = streamText({
    model,
    instructions: SYSTEM(),
    messages: await convertToModelMessages(withNotes(body.messages, note), { tools, ignoreIncompleteToolCalls: true }),
    tools,
    stopWhen: isStepCount(MAX_STEPS),
    // the last step must be words, never another tool call (Fable review D1: 4 tool steps left no answer)
    prepareStep: ({ stepNumber }) => (stepNumber >= MAX_STEPS - 1 ? { toolChoice: "none" as const } : undefined),
    temperature: 0.2,
    maxOutputTokens: ctx.voice ? 220 : ctx.client === "bubble" ? 300 : 900,
    ...(ctx.voice ? { experimental_transform: speakable<typeof tools>() } : {}),
  });
  return result.toUIMessageStreamResponse();
}
