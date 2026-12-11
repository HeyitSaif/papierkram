"use client";
// v2 proactive cards on the overview (BRAIN_HUB row 8e, V2_PLAN §5): what the brain prepared, with the work done.
// Reads /drafts, refreshes on the named SSE event "draft". Buttons act; nothing is sent or paid from here.
import { AlertTriangle, CalendarPlus, Check, CheckCircle2, Circle, Copy, FileText, Printer, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { brainUrl, type DraftCard } from "@/lib/brain";
import { useCanvas } from "@/lib/canvas-store";

const open = (id: string) => useCanvas.getState().show({ type: "viewer", id });
const eur = (n: unknown) => (typeof n === "number" ? n.toLocaleString("de-DE", { minimumFractionDigits: 2 }) + " €" : String(n ?? ""));
const day = (iso: string | null) => (iso ? new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }) : "");
const ICON = { have: CheckCircle2, partial: Circle, bring: Circle, missing: AlertTriangle } as const;

async function post(path: string, body?: unknown, method = "POST") {
  const r = await fetch(brainUrl(path), {
    method, headers: body ? { "content-type": "application/json" } : undefined, body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}

function copy(text: string, done: (s: string) => void) {
  navigator.clipboard?.writeText(text).then(() => done("Copied"), () => done("Copy failed"));
}

function Slot({ k, v, mono }: { k: string; v: unknown; mono?: boolean }) {
  if (v == null || v === "") return null;
  return <div className="tc-slot"><span className="tc-k">{k}</span><span className={mono ? "tc-v dk-mono" : "tc-v"}>{String(v)}</span></div>;
}

function Card({ c, onChange }: { c: DraftCard; onChange: () => void }) {
  const [msg, setMsg] = useState<string | null>(null);
  const [edit, setEdit] = useState(false);
  const [body, setBody] = useState(c.body ?? "");
  const [showLetter, setShowLetter] = useState(false);
  const s = c.slots;
  const blocked = c.status === "blocked";
  const failed = c.checks.filter((k) => !k.ok);
  const act = (p: Promise<unknown>, ok: string) => p.then(() => { setMsg(ok); onChange(); }, () => setMsg("Failed"));
  const flash = (t: string) => { setMsg(t); setTimeout(() => setMsg(null), 1800); };
  const days = c.due ? Math.round((new Date(c.due + "T12:00:00").getTime() - Date.now()) / 86400000) : null;

  return (
    <article className={`tc-card ${blocked ? "tc-blocked" : ""}`}>
      <header className="tc-head">
        <span className={`tc-kind tc-${c.skill}`}>{c.skill === "pay-invoice" ? "Payment" : c.skill === "appointment-checklist" ? "Appointment" : c.skill === "reply-letter" ? "Letter" : c.skill}</span>
        {c.due ? <span className={`dk-chip ${days != null && days <= 7 ? "dk-chip-hot" : ""}`}>{days != null && days < 0 ? `${-days}d overdue` : `due ${day(c.due)}`}</span> : null}
        {blocked ? <span className="dk-chip dk-chip-hot">blocked</span> : <span className="dk-chip tc-ready">ready</span>}
      </header>
      <h3 className="tc-title">{c.title}</h3>
      <p className="tc-why">{c.why}</p>

      {c.skill === "pay-invoice" ? (
        <div className="tc-slots">
          <Slot k="To" v={s.payee} /><Slot k="IBAN" v={s.iban} mono /><Slot k="Amount" v={eur(s.amount)} />
          <Slot k="Reference" v={s.reference} mono /><Slot k="By" v={day(String(s.due ?? c.due))} />
        </div>
      ) : null}

      {c.checklist?.length ? (
        <ul className="tc-check">
          {c.checklist.map((x) => {
            const I = ICON[x.state] ?? Circle;
            return (
              <li key={x.label} className={`tc-${x.state}`}>
                <I size={14} strokeWidth={2} />
                <span className="tc-label">{x.label}</span>
                {x.note ? (x.item_id
                  ? <button type="button" className="tc-link tc-note" onClick={() => open(x.item_id!)}>{x.note}</button>
                  : <span className="tc-note">{x.note}</span>) : null}
              </li>
            );
          })}
        </ul>
      ) : null}

      {c.body ? (
        <div className="tc-letter">
          {c.gloss ? <p className="tc-gloss">{c.gloss}</p> : null}
          <button type="button" className="tc-link" onClick={() => setShowLetter((v) => !v)}>{showLetter ? "Hide the letter" : "Show the German letter"}</button>
          {showLetter ? (edit
            ? <textarea className="tc-body" value={body} onChange={(e) => setBody(e.target.value)} rows={14} />
            : <pre className="tc-body">{c.body}</pre>) : null}
        </div>
      ) : null}

      {failed.length ? (
        <ul className="tc-fails">{failed.map((k) => <li key={k.name}><AlertTriangle size={12} /> {k.note ?? k.name}</li>)}</ul>
      ) : (
        <div className="tc-ok"><Check size={12} /> {c.checks.map((k) => k.note).filter(Boolean).join(" · ") ||
          (c.checklist?.some((x) => x.state !== "have")
            ? `Dates and sources checked · ${c.checklist.filter((x) => x.state !== "have").length} still to get`
            : "All checks passed")}</div>
      )}

      <div className="tc-src">
        From {c.sources.map((x, i) => (
          <button key={x.item_id + i} type="button" className="tc-link" title={x.quote ?? x.why} onClick={() => open(x.item_id)}>{x.title}</button>
        ))}
      </div>

      <footer className="tc-actions">
        <div className="tc-row">
        {c.skill === "pay-invoice" ? (
          <button type="button" onClick={() => copy(`${s.payee}\nIBAN ${s.iban}\n${eur(s.amount)}\nVerwendungszweck: ${s.reference}`, flash)}><Copy size={13} /> Copy transfer</button>
        ) : null}
        {c.body ? (edit
          ? <button type="button" onClick={() => act(post(`/drafts/${c.draft_id}`, { body }, "PATCH"), "Saved").then(() => setEdit(false))}><Check size={13} /> Save</button>
          : <button type="button" onClick={() => { setShowLetter(true); setEdit(true); }}><FileText size={13} /> Edit</button>) : null}
        {c.body ? <button type="button" onClick={() => copy(c.body!, flash)}><Copy size={13} /> Copy</button> : null}
        {c.due ? <a href={brainUrl(`/drafts/${c.draft_id}/ics`)}><CalendarPlus size={13} /> Calendar</a> : null}
        {c.skill !== "pay-invoice" ? <a href={brainUrl(`/drafts/${c.draft_id}/print`)} target="_blank" rel="noreferrer"><Printer size={13} /> Print</a> : null}
        </div>
        <div className="tc-row">
          <button type="button" className="tc-quiet" onClick={() => act(post(`/drafts/${c.draft_id}/dismiss`), "Dismissed")}><X size={13} /> Dismiss</button>
          <span className="tc-grow" />
          {msg ? <span className="dk-dim">{msg}</span> : blocked ? <span className="dk-dim">Waiting for {failed.length === 1 ? "1 thing" : `${failed.length} things`}</span> : null}
          <button type="button" className="tc-primary" disabled={blocked} title={blocked ? "Something is missing first" : ""}
            onClick={() => act(post(`/drafts/${c.draft_id}/approve`), c.skill === "pay-invoice" ? "Marked as paid" : "Done")}>
            <Check size={13} /> {c.skill === "pay-invoice" ? "Mark paid" : "Done"}
          </button>
        </div>
      </footer>
    </article>
  );
}

export function TodayCards() {
  const [cards, setCards] = useState<DraftCard[] | null>(null);
  const load = useCallback(() => {
    fetch(brainUrl("/drafts"), { cache: "no-store" }).then((r) => r.json()).then((d) => setCards(d.drafts ?? []), () => setCards([]));
  }, []);
  useEffect(() => {
    load();
    const t = setInterval(load, 30000);
    const es = new EventSource(brainUrl("/events"));
    es.addEventListener("draft", () => load());
    return () => { clearInterval(t); es.close(); };
  }, [load]);
  if (!cards?.length) return null;
  return (
    <section className="tc-wrap">
      <h2 className="dk-h">Prepared for you</h2>
      <div className="tc-grid">{cards.map((c) => <Card key={c.draft_id + c.updated_at} c={c} onChange={load} />)}</div>
    </section>
  );
}
