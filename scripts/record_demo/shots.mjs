// Shot lists for the Papierkram demo video: one take per story (test data only), then a 2:00 master cut from the takes.
// Each shot: id (unique across stories), caption (baked into the frames), voice (SRT and pitch text), say (what macOS `say`
// reads, spelled for TTS), run(h) (what the browser does). h.wait(what, fn) marks a model wait; the editor fast-forwards it
// with a visible "fast-forward xN, real time N s" label. Every frame is the real app. PITCH_V2.md has the same lines.

// 0:00-0:15 the opening across all four brains (Papierkram/plan/OPENING_15S.md), then Tom's story.
export const MASTER = ["o_trust", "o_checklist", "o_household", "o_patient", "o_lawyer", "o_slogan",
  "hook", "title", "prepared", "drop", "card", "checklist", "letter", "ask", "local", "close"];

const Q = { lead: 0.12, tail: 0.25 }; // opening shots: hard cuts on the beat
const settle = async (h) => { await h.slide(null); await h.sleep(300); };

const sel = {
  pay: "article.tc-card:has(.tc-pay-invoice)",
  appt: "article.tc-card:has(.tc-appointment-checklist)",
  letter: "article.tc-card:has(.tc-reply-letter)",
};

export const STORIES = {
  expat: {
    brain: "data/brains/expat",
    // the reminder leaves the copy of the brain, so it can arrive on camera; the registration's old 55,08 card is dismissed
    async setup({ api, j }) {
      const items = (await j(api + "/items?limit=100")).items;
      const rem = items.find((i) => /rundfunkbeitrag_zahlungserinnerung/.test(i.name || ""));
      if (rem) await j(`${api}/items/${rem.id}`, { method: "DELETE" });
      await j(api + "/drafts/rebuild", { method: "POST" });
      for (const c of (await j(api + "/drafts")).drafts) if (c.skill === "pay-invoice") await j(`${api}/drafts/${c.draft_id}/dismiss`, { method: "POST" });
    },
    shots: [
      {
        id: "o_trust", ...Q,
        caption: "Papierkram reads your paperwork on your own laptop.",
        voice: "Papierkram reads your paperwork on your own laptop.",
        pre: async (h) => { await settle(h); await h.tag("Tom · newcomer"); await h.spot(".dk-trust", true); await h.zoom([".dk-trust", ".dk-brand"]); },
        run: async (h) => {},
      },
      {
        id: "o_checklist", ...Q,
        caption: "A newcomer's Blue Card checklist.",
        voice: "A newcomer's Blue Card checklist.",
        pre: async (h) => { await h.tag("Tom · newcomer"); await h.spot(sel.appt, true); await h.zoom([sel.appt]); },
        run: async (h) => {},
      },
      {
        id: "o_slogan", ...Q, tail: 0.6,
        caption: "Ready before you ask. Never uploaded.",
        voice: "Ready before you ask. Never uploaded.",
        pre: async (h) => { await h.spot(null); await h.slide("slogan"); await h.sleep(500); },
        run: async (h) => {},
      },
      {
        id: "hook",
        caption: "Tom, new in Berlin: a German letter every week, with his tax ID, salary and IBAN",
        voice: "Tom moved to Berlin in September. Every week, another German letter, with his tax ID, his salary and his bank details.",
        run: async (h) => { await h.slide("hook"); },
      },
      {
        id: "title",
        caption: "Your letters, their server? Papierkram reads them on this laptop.",
        voice: "He won't paste them into a cloud chatbot. Papierkram reads them right here, on this laptop: it prepares the work before he asks, and answers when he does.",
        run: async (h) => { await h.slide("title"); },
      },
      {
        id: "prepared",
        caption: "Proactive: two jobs prepared before he asked anything",
        voice: "Nobody has typed anything yet, and two jobs are already prepared: a reply to his health insurer, and a checklist for his Blue Card appointment.",
        run: async (h) => {
          await h.slide(null);
          await h.spot(".tc-wrap .dk-h");
          await h.sleep(2000);
          await h.spot(".tc-grid");
        },
      },
      {
        id: "drop",
        caption: "A new letter arrives: read on this laptop, checked by code",
        voice: "Now a new letter arrives: a payment reminder, in German. He drops it in. A local model reads it, and plain code checks every date and amount.",
        run: async (h) => {
          await h.spot(".dk-chat form");
          await h.sleep(1600);
          await h.attach(h.abs("demo-data-expat/2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf"));
          await h.sleep(1400);
          await h.spot(".dk-chat form");
          await h.wait("card", () => h.page.waitForSelector(".tc-card .tc-pay-invoice", { timeout: 120000 }));
        },
      },
      {
        id: "card",
        caption: "Card ready: 63,08 € · IBAN checked · 8,00 + 55,08 = 63,08 · no payment in November",
        voice: "Seconds later, the work is done: pay sixty-three euros eight. The IBAN is checked, the late fee adds up, and his November statement shows no payment.",
        say: "Seconds later, the work is done: pay sixty-three euros and eight cents. The IBAN is checked, the late fee adds up, and his November statement shows no payment.",
        run: async (h) => {
          await h.clearChip();
          await h.spot(sel.pay);
          await h.sleep(3000);
          await h.spot(`${sel.pay} .tc-slots`);
          await h.sleep(2400);
          await h.spot(`${sel.pay} .tc-ok, ${sel.pay} .tc-fails`);
        },
      },
      {
        id: "checklist",
        caption: "Appointment 12.01.2027: 4 of 7 documents ready · biometric photo missing",
        voice: "His Blue Card appointment: four of seven documents ready, and what is missing: a biometric photo.",
        run: async (h) => {
          await h.spot(sel.appt);
          await h.sleep(2400);
          await h.spot(`${sel.appt} li.tc-missing`);
        },
      },
      {
        id: "letter",
        caption: "Reply already written in German, summary in English · blocked until the photo exists",
        voice: "His insurer needs that photo too. The reply is already written in German, with an English summary, and waits until the photo exists.",
        run: async (h) => {
          await h.spot(`${sel.letter} .tc-gloss`);
          await h.sleep(2000);
          await h.click(`${sel.letter} button:has-text('Show the German letter')`);
          await h.sleep(500);
          await h.spot(`${sel.letter} pre.tc-body`);
          await h.sleep(2600);
          await h.spot(`${sel.letter} .tc-fails`);
        },
      },
      {
        id: "ask",
        caption: "Reactive: he asks, it answers from his own files, with sources",
        voice: "And it is reactive. He asks: did I pay the radio fee? It answers from his own files, and names them.",
        run: async (h) => { await h.ask("Did I pay the Rundfunkbeitrag?"); },
      },
      {
        id: "local",
        caption: "4 open models · OpenAI-compatible endpoints on 127.0.0.1 · no cloud, no API keys",
        voice: "All of it runs on this laptop: four small open models behind OpenAI-compatible endpoints. Qwen 3.5 reads and chats, EmbeddingGemma searches, Moonshine listens. No cloud, no API keys, and built to move to AMD's Lemonade server.",
        say: "All of it runs on this laptop: four small open models, behind OpenAI-compatible endpoints. Qwen three point five reads and chats. Embedding Gemma searches. Moonshine listens. No cloud, no API keys, and built to move to A.M.D.'s Lemonade server.",
        run: async (h) => {
          const back = h.page.locator("button.dk-back");
          if (await back.count()) { await back.first().click().catch(() => {}); await h.sleep(500); }
          await h.spot(".dk-trust");
          await h.sleep(1800);
          await h.slide("local");
        },
      },
      {
        id: "close",
        caption: "Papierkram · Your paperwork, understood. Simply yours.",
        voice: "Papierkram. Your paperwork, understood. Simply yours.",
        run: async (h) => { await h.slide("close"); },
      },
    ],
  },
  household: {
    brain: "data/brains/household",
    shots: [
      {
        id: "o_household", ...Q,
        caption: "A household's bills, checked.",
        voice: "A household's bills, checked.",
        pre: async (h) => {
          await h.tag("Erika · household");
          const netz = { sel: "article.tc-card", text: "NetzPlus" }, stadt = { sel: "article.tc-card", text: "Stadtwerke" };
          await h.spot([{ sel: "article.tc-card .tc-fails", text: "checksum" }], true);
          await h.zoom([netz, stadt]);
        },
        run: async (h) => {},
      },
      {
        id: "household",
        caption: "Household: 2 IBANs fail the checksum, caught before paying · duplicate scan caught on upload",
        voice: "Same engine, other lives. A household: two IBANs that fail the checksum, caught before anyone pays, and a duplicate scan spotted on upload.",
        say: "Same engine, other lives. A household: two IBANs that fail the checksum, caught before anyone pays. And a duplicate scan, spotted on upload.",
        run: async (h) => {
          await h.spot(".tc-grid");
          await h.sleep(2200);
          await h.spot("article.tc-card.tc-blocked .tc-fails");
          await h.sleep(2600);
          await h.attach(h.abs("demo-data-plus/scan_rechnung_netzplus_kopie.pdf"));
          await h.sleep(900);
          await h.spot(".dk-chat form");
        },
      },
    ],
  },
  patient: {
    brain: "data/brains/patient",
    shots: [
      {
        id: "o_patient", ...Q,
        caption: "A patient's next appointments.",
        voice: "A patient's next appointments.",
        pre: async (h) => { await h.tag("Dr. Krüger's practice"); await h.spot([{ sel: ".dk-dl", text: "EKG" }, { sel: ".dk-dl", text: "echo" }], true); await h.zoom([{ sel: ".dk-dl", text: "EKG" }, { sel: ".dk-dl", text: "X-ray" }]); },
        run: async (h) => {
          await h.sleep(1300);
          await h.spot(sel.letter, true);
          await h.zoom([sel.letter]);
        },
      },
      {
        id: "patient",
        caption: "GP practice: the insurer wants the discharge letter · the reply is ready",
        voice: "A doctor's office: the insurer wants the discharge letter, and the reply is already prepared.",
        run: async (h) => {
          await h.spot(sel.letter);
          await h.sleep(2400);
          await h.spot(`${sel.letter} .tc-ok, ${sel.letter} .tc-fails`);
        },
      },
    ],
  },
  lawyer: {
    brain: "data/brains/lawyer",
    shots: [
      {
        id: "o_lawyer", ...Q,
        caption: "A court deadline, worked out.",
        voice: "A court deadline, worked out.",
        pre: async (h) => { await h.tag("Kanzlei Hartmann"); await h.spot([{ sel: ".dk-dl", text: "reply to the lawsuit" }, { sel: ".dk-dl", text: "court" }], true); await h.zoom([{ sel: ".dk-dl", text: "reply to the lawsuit" }, { sel: ".dk-dl", text: "Answer to the court" }]); },
        run: async (h) => {},
      },
      {
        id: "lawyer",
        caption: "Law firm: “When must we answer the court in 12 O 345/26?”",
        voice: "A law firm asks when to answer the court. By the twenty-third of December, and the hearing is in February.",
        run: async (h) => { await h.ask("When must we answer the court in 12 O 345/26?"); },
      },
    ],
  },
};
