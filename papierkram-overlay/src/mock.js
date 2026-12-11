const path = require("node:path");

const card = (id, title, kind, category, doc_date, summary, extra = {}) => ({
  id, title, kind, category, doc_date, summary, name: `${id}.${kind === "audio" ? "m4a" : kind === "image" ? "png" : "pdf"}`,
  status: "ready", why: [], ...extra,
});

const ITEMS = {
  fa: card("fa", "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025", "image", "tax", "2026-11-28",
    "Reminder to file the 2025 income tax return by 15 Jan 2027; late fee from €25 per month.", { urgency: "high", why: ["word: Finanzamt"] }),
  memo: card("memo", "Sprachnotiz: Anruf beim Finanzamt", "audio", "tax", "2026-12-08",
    "Call with Frau Schneider: extension until end of February is possible via ELSTER.", { duration_s: 48, hit: { start_s: 19, snippet: "Frau Schneider hat gesagt, ich kann eine Fristverlängerung bis Ende Februar beantragen" }, why: ["sound: Schneider"] }),
  hv: card("hv", "Hausverwaltung Kranich & Söhne: Nebenkostenabrechnung 2025", "image", "home", "2026-12-02",
    "Service charge statement 2025: €312.40 back payment due 31 Dec 2026.", { urgency: "medium" }),
  strom: card("strom", "Stromwerk Berlin: Rechnung Dezember", "pdf", "bills", "2026-12-01", "Electricity bill €84.20, direct debit on 15 Dec.", {}),
  thai: card("thai", "Baan Siam Thai: Speisekarte", "image", "food", "2026-10-01", "Thai menu, 6 vegan dishes, curries from €11.50.", { why: ["meaning: menu"] }),
  pho: card("pho", "Pho Saigon: Speisekarte", "image", "food", "2026-10-01", "Vietnamese menu, Pho Chay €11.40.", { why: ["word: Speisekarte"] }),
  luna: card("luna", "Trattoria Luna: Speisekarte", "pdf", "food", "2026-09-15", "Italian menu, Pizza Marinara €8.50.", { why: ["meaning: menu"] }),
  abh: card("abh", "Ausländerbehörde: Termin zur Verlängerung", "image", "letters", "2026-12-05", "Appointment 14 Jan 2027, 09:30, bring passport and biometric photo.", { urgency: "high" }),
};

function search(q) {
  const s = q.toLowerCase();
  let ids = [];
  if (/men(u|ü)|speise|food|essen|restaurant/.test(s)) ids = ["thai", "pho", "luna"];
  else if (/schneider|telefon|anruf|call|talk|memo|sprach/.test(s)) ids = ["memo"];
  else if (/finanzamt|tax|steuer/.test(s)) ids = ["fa", "memo"];
  else if (/flat|wohnung|nebenkosten|hausverwaltung/.test(s)) ids = ["hv"];
  else if (/strom|electric|rechnung|bill|invoice/.test(s)) ids = ["strom", "hv"];
  else if (/termin|appointment|behörde|visa/.test(s)) ids = ["abh"];
  const results = ids.map((id) => ITEMS[id]);
  return { query: q, mode: results.length === 0 ? "none" : results.length === 1 ? "single" : "many", results, took_ms: 23 };
}

function deadlines() {
  return {
    events: [
      { date: "2026-12-15", label: "Strom direct debit €84.20", who: "Stromwerk Berlin", id: "strom", urgency: "low", item: ITEMS.strom },
      { date: "2026-12-31", label: "Nebenkosten back payment €312.40", who: "Hausverwaltung Kranich & Söhne", id: "hv", urgency: "medium", item: ITEMS.hv },
      { date: "2027-01-14", label: "Appointment Ausländerbehörde, 09:30", who: "Ausländerbehörde Berlin", id: "abh", urgency: "high", item: ITEMS.abh },
      { date: "2027-01-15", label: "File income tax return 2025", who: "Finanzamt Berlin-Mitte/Tiergarten", id: "fa", urgency: "high", item: ITEMS.fa },
    ],
  };
}

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

module.exports = {
  async get(p) {
    await wait(180);
    const u = new URL(p, "http://x");
    if (u.pathname === "/search") return search(u.searchParams.get("q") || "");
    if (u.pathname === "/deadlines") return deadlines();
    if (u.pathname === "/stats") return { files: 11 };
    return {};
  },
  ingest(file, send) {
    const id = "m" + Math.random().toString(36).slice(2, 8);
    const name = path.basename(file);
    const title = /finanzamt/i.test(name) ? "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025" : name.replace(/\.[a-z0-9]+$/i, "").replace(/[_-]+/g, " ");
    const category = /finanzamt|steuer/i.test(name) ? "tax" : /menu|karte/i.test(name) ? "food" : "letters";
    const steps = [
      [600, { id, status: "reading", title: name }],
      [2600, { id, status: "card", title, category, summary: "Reading the 20 questions…" }],
      [4600, { id, status: "ready", title, category, summary: "Reminder to file the 2025 income tax return by 15 Jan 2027; late fee from €25 per month.", path: `${category}/2026-12/2026-11-28_${category}-letter.png` }],
    ];
    for (const [ms, ev] of steps) setTimeout(() => send("brain:event", ev), ms);
    return { id, status: "processing", title: name };
  },
  async formFill(form) {
    await wait(form.fields.length === 1 ? 700 : 1600);
    if (form.fields.length === 1 && form.fields[0].name === "value") {
      const q = form.title.toLowerCase();
      const FA0 = { id: "fa", title: ITEMS.fa.title };
      if (/iban|konto|bank/.test(q)) return { values: { value: { value: "", masked: true } } };
      const hit = /steuer|tax/.test(q) ? ["27/123/45678", FA0] : /akten|reference/.test(q) ? ["ESt 2025-0815", FA0]
        : /adress|anschrift|address/.test(q) ? ["Beispielweg 12, 10115 Berlin", FA0] : /name/.test(q) ? ["Max Mustermann", FA0]
        : /frist|deadline|due/.test(q) ? ["15.01.2027", FA0] : null;
      return { values: hit ? { value: { value: hit[0], source: hit[1] } } : {}, note: hit ? "" : "Nothing in your brain for that yet." };
    }
    const FA = { id: "fa", title: ITEMS.fa.title };
    const MEMO = { id: "memo", title: ITEMS.memo.title };
    const known = {
      name: ["Max Mustermann", FA],
      anschrift: ["Beispielweg 12, 10115 Berlin", FA],
      steuernummer: ["27/123/45678", FA],
      finanzamt: ["Finanzamt Berlin-Mitte/Tiergarten", FA],
      aktenzeichen: ["ESt 2025-0815", FA],
      schreiben_vom: ["28.11.2026", FA],
      frist_bisher: ["15.01.2027", FA],
      frist_neu: ["28.02.2027", MEMO],
      begruendung: ["Unterlagen der Hausverwaltung (Nebenkostenabrechnung 2025) fehlen noch.", { id: "hv", title: ITEMS.hv.title }],
      datum: [new Date().toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" }), { id: "", title: "Today" }],
    };
    const values = {};
    for (const f of form.fields) {
      if (known[f.name]) values[f.name] = { value: known[f.name][0], source: known[f.name][1] };
      if (f.name === "iban") values[f.name] = { value: "", masked: true };
    }
    return { values, sources: [FA, MEMO] };
  },
};
