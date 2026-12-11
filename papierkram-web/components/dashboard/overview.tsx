"use client";
import { AlertCircle, FolderLock, HardDrive } from "lucide-react";
import { useMemo } from "react";
import { thumbUrl, type DueEntry, type DueSoon, type ItemCard } from "@/lib/brain";
import { useCanvas } from "@/lib/canvas-store";
import { Bird } from "./bird";
import { FindBox } from "./find-box";
import { InboxDrop } from "./inbox-drop";
import { TodayCards } from "./today-cards";
import { daysUntil, useBrain, type Section, type Stats } from "./use-brain";

const open = (id: string) => useCanvas.getState().show({ type: "viewer", id });

const CAT_COLORS: Record<string, string> = {
  tax: "#0A84FF", bills: "#FF9F0A", letters: "#5E5CE6", food: "#30D158", home: "#BF5AF2", health: "#FF375F",
  contracts: "#64D2FF", work: "#AC8E68", travel: "#40C8E0", receipts: "#FFD60A", inbox: "#8E8E93",
};
const catColor = (c: string) => CAT_COLORS[c] ?? "#8E8E93";

const SHARED = process.env.NEXT_PUBLIC_SHARED_BRAIN || null;

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
function shortDate(iso: string) {
  const [, m, d] = iso.slice(0, 10).split("-").map(Number);
  return `${d} ${MONTHS[m - 1] ?? ""}`;
}

function Offline({ what }: { what: string }) {
  return (
    <div className="dk-offline">
      <HardDrive size={16} strokeWidth={1.6} />
      <div>
        <div className="dk-offline-t">Brain offline</div>
        <div className="dk-dim">{what} will show here once the brain runs. Start <code>./scripts/up.sh</code> on the demo Mac.</div>
      </div>
    </div>
  );
}

function Empty({ children }: { children: React.ReactNode }) {
  return <div className="dk-empty">{children}</div>;
}

function TrustStrip({ stats }: { stats: Section<Stats | null> }) {
  const s = stats.data;
  const up = stats.state === "ok";
  const models = [
    { name: "Chat", ok: up && !!s?.models.chat },
    { name: "Reader", ok: up && !!s?.models.extract },
    { name: "Embeddings", ok: up && !!s?.embed_ok },
  ];
  return (
    <div className="dk-trust">
      <span className="dk-trust-main"><FolderLock size={14} strokeWidth={1.8} /> {SHARED ? "Shared test brain. Demo files only." : "On this Mac. Nothing leaves it."}</span>
      <span className="dk-sep" />
      <span className="dk-mono dk-dim" title="Where your files live">{SHARED ?? "data/brain"}</span>
      <span className="dk-sep" />
      <span className="dk-models">
        {models.map((m) => (
          <span key={m.name} className="dk-model" title={m.ok ? "running locally" : "not reachable"}>
            <i className={m.ok ? "dk-dot dk-on" : "dk-dot"} />{m.name}
          </span>
        ))}
      </span>
    </div>
  );
}

function Tiles({ stats, review }: { stats: Section<Stats | null>; review: ItemCard[] }) {
  const s = stats.data;
  const st = s?.by_status ?? {};
  const processing = (st.processing ?? 0) + (st.reading ?? 0) + (st.card ?? 0);
  const needs = st.needs_review ?? 0;
  const cats = Object.entries(s?.by_category ?? {}).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...cats.map(([, n]) => n));
  if (stats.state === "offline") return <section className="dk-card"><Offline what="Your filing statistics" /></section>;
  return (
    <section className="dk-tiles">
      <div className="dk-card dk-filed">
        <div className="dk-label">Files filed</div>
        <div className="dk-big">{stats.state === "ok" ? s?.files ?? 0 : "–"}</div>
        <div className="dk-bars">
          {cats.length === 0 && stats.state === "ok" ? <span className="dk-dim">Nothing filed yet.</span> : null}
          {cats.slice(0, 6).map(([c, n]) => (
            <div key={c} className="dk-bar-row">
              <span className="dk-bar-name"><i className="dk-swatch" style={{ background: catColor(c) }} />{c}</span>
              <span className="dk-bar-track"><span style={{ width: `${(n / max) * 100}%`, background: catColor(c) }} /></span>
              <span className="dk-mono dk-bar-n">{n}</span>
            </div>
          ))}
        </div>
      </div>
      <div className="dk-side-tiles">
        <div className="dk-card dk-mini">
          <div className="dk-label">Processing</div>
          <div className="dk-big dk-big-s">{processing}</div>
          <div className="dk-dim">{processing ? "being read on this Mac" : "all caught up"}</div>
        </div>
        <div className={`dk-card dk-mini ${needs ? "dk-warn" : ""}`}>
          <div className="dk-label">Needs review</div>
          <div className="dk-big dk-big-s">{needs}</div>
          {review.length ? (
            <ul className="dk-review">
              {review.slice(0, 3).map((r) => (
                <li key={r.id}><button type="button" onClick={() => open(r.id)}><AlertCircle size={12} />{r.title || r.name || r.id}</button></li>
              ))}
            </ul>
          ) : <div className="dk-dim">{needs ? "open them from Recently filed" : "nothing stuck"}</div>}
        </div>
      </div>
    </section>
  );
}

function DeadlineRow({ e, today }: { e: DueEntry; today: Date }) {
  const days = daysUntil(e.date, today);
  const hot = days <= 3 || ["high", "urgent", "overdue"].includes((e.urgency ?? "").toLowerCase());
  return (
    <li>
      <button type="button" className="dk-dl" onClick={() => open(e.id)}>
        <span className={`dk-cal ${hot ? "dk-cal-hot" : ""}`}><span className="dk-cal-m">{shortDate(e.date).split(" ")[1]}</span><span className="dk-cal-d">{shortDate(e.date).split(" ")[0]}</span></span>
        <span className="dk-dl-main">
          <span className="dk-dl-label">{e.label}</span>
          <span className="dk-dim">{[e.who, e.item?.title].filter(Boolean).join(" · ")}</span>
        </span>
        {e.money ? <span className="dk-mono dk-dl-money">{e.money.replace(/^\d+/, (n) => n.replace(/\B(?=(\d{3})+(?!\d))/g, ".")).replace(/ EUR$/, " €")}</span> : null}
        <span className={`dk-chip ${hot ? "dk-chip-hot" : ""}`}>{days <= 0 ? (days === 0 ? "today" : `${-days}d overdue`) : `${days}d`}</span>
      </button>
    </li>
  );
}

// Grouped by the API (/due-soon): overdue, today, next 7 days, later. Done deadlines are already hidden there.
function Deadlines({ section }: { section: Section<DueSoon | null> }) {
  const today = useMemo(() => new Date(), []);
  const g = section.data?.groups;
  const blocks: [string, DueEntry[]][] = g
    ? [["Overdue", g.overdue], ["This week", [...g.today, ...g.next_7_days]], ["Later this month", g.later]]
    : [];
  const total = blocks.reduce((n, [, l]) => n + l.length, 0);
  return (
    <section className="dk-card dk-col">
      <h2 className="dk-h">Due soon</h2>
      {section.state === "offline" ? <Offline what="Deadlines" /> : null}
      {section.state === "ok" && total === 0 ? <Empty>Nothing due in the next 31 days.</Empty> : null}
      {blocks.filter(([, l]) => l.length).map(([name, list]) => (
        <div key={name}>
          <h3 className={`dk-h2 ${name === "Overdue" ? "dk-h2-hot" : ""}`}>{name}</h3>
          <ul className="dk-list">{list.map((e) => <DeadlineRow key={e.id + e.date + e.label} e={e} today={today} />)}</ul>
        </div>
      ))}
    </section>
  );
}

function Recent({ section }: { section: Section<ItemCard[]> }) {
  const items = section.data.slice(0, 12);
  return (
    <section className="dk-card dk-col">
      <h2 className="dk-h">Recently filed</h2>
      {section.state === "offline" ? <Offline what="Your files" /> : null}
      {section.state === "ok" && items.length === 0 ? <Empty>The brain is empty. Drop a letter above.</Empty> : null}
      <ul className="dk-list">
        {items.map((it) => (
          <li key={it.id}>
            <button type="button" className="dk-rec" onClick={() => open(it.id)}>
              <span className="dk-thumb">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={thumbUrl(it.id)} alt="" loading="lazy" onError={(e) => { e.currentTarget.style.visibility = "hidden"; }} />
              </span>
              <span className="dk-rec-main">
                <span className="dk-rec-t">{it.title || it.name}</span>
                <span className="dk-dim dk-rec-s"><i className="dk-swatch" style={{ background: catColor(it.category) }} />{it.category}{it.doc_date ? <> · <span className="dk-mono">{it.doc_date.slice(0, 10)}</span></> : null}</span>
              </span>
              {it.status === "needs_review" ? <span className="dk-chip dk-chip-hot">review</span> : it.status === "processing" || it.status === "reading" ? <span className="dk-chip">reading</span> : null}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Overview() {
  const { stats, recent, due } = useBrain();
  const review = recent.data.filter((i) => i.status === "needs_review");
  return (
    <div className="dk-overview">
      <header className="dk-head">
        <div className="dk-brand"><Bird size={30} /><span>Papierkram</span></div>
        <TrustStrip stats={stats} />
      </header>
      <FindBox />
      <InboxDrop />
      <TodayCards />
      <Tiles stats={stats} review={review} />
      <div className="dk-grid">
        <Deadlines section={due} />
        <Recent section={recent} />
      </div>
    </div>
  );
}
