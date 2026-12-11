const fs = require("node:fs");
const path = require("node:path");
const { PDFDocument, PDFName, PDFTextField, PDFCheckBox, PDFDropdown, StandardFonts } = require("pdf-lib");

async function load(file) {
  return PDFDocument.load(fs.readFileSync(file), { ignoreEncryption: true, updateMetadata: false });
}

async function isForm(file) {
  if (!/\.pdf$/i.test(file)) return false;
  try {
    return (await load(file)).getForm().getFields().length > 0;
  } catch {
    return false;
  }
}

function tooltip(field) {
  try {
    const tu = field.acroField.dict.lookup(PDFName.of("TU"));
    return tu ? tu.decodeText() : "";
  } catch {
    return "";
  }
}

const human = (name) => name.replace(/[_.\-]+/g, " ").replace(/([a-zäöü])([A-ZÄÖÜ])/g, "$1 $2").trim();

async function read(file) {
  const doc = await load(file);
  const fields = doc
    .getForm()
    .getFields()
    .map((f) => ({
      name: f.getName(),
      label: tooltip(f) || human(f.getName()),
      type: f instanceof PDFCheckBox ? "check" : f instanceof PDFDropdown ? "choice" : f instanceof PDFTextField ? "text" : "other",
      options: f instanceof PDFDropdown ? f.getOptions() : undefined,
    }))
    .filter((f) => f.type !== "other");
  return { file, name: path.basename(file), title: doc.getTitle() || path.basename(file, ".pdf").replace(/[_-]+/g, " "), fields };
}

const norm = (s) => String(s).toLowerCase().replace(/[^0-9a-zäöüß]/g, "");

function today() {
  const d = new Date();
  return `${String(d.getDate()).padStart(2, "0")}.${String(d.getMonth() + 1).padStart(2, "0")}.${d.getFullYear()}`;
}

async function fill(form, { mock, apiGet, chatUrl }) {
  if (mock) return require("./mock").formFill(form);

  const labels = form.fields.map((f) => f.label).join(" ");
  const q = `${form.title} ${labels}`.slice(0, 300);
  const ids = new Set();
  try {
    const s = await apiGet(`/search?q=${encodeURIComponent(q)}&limit=8`);
    (s.results || []).forEach((r) => ids.add(r.id));
  } catch {}
  try {
    const s2 = await apiGet(`/search?q=${encodeURIComponent(form.title)}&limit=4`);
    (s2.results || []).forEach((r) => ids.add(r.id));
  } catch {}
  const pick = [...ids].slice(0, 5);
  if (!pick.length) return { values: {}, sources: [], note: "No matching files in your brain yet." };

  const ctx = await apiGet(`/context?ids=${pick.join(",")}&q=${encodeURIComponent(q)}`);
  const files = (ctx.files || []).map((f) => ({
    id: f.id,
    title: f.title,
    date: f.doc_date,
    facts: f.facts,
    text: String(f.text || "").slice(0, 900),
  }));
  const corpus = norm(JSON.stringify(files));

  const schema = {
    type: "object",
    properties: {
      fields: {
        type: "array",
        items: {
          type: "object",
          properties: { name: { type: "string" }, value: { type: "string" }, source_id: { type: "string" } },
          required: ["name", "value", "source_id"],
        },
      },
    },
    required: ["fields"],
  };
  const body = {
    model: "qwen3.5-4b",
    temperature: 0,
    max_tokens: 900,
    chat_template_kwargs: { enable_thinking: false },
    response_format: { type: "json_schema", json_schema: { name: "form", schema, strict: true } },
    messages: [
      {
        role: "system",
        content:
          "You fill a PDF form for the user from their own files. Use only values that appear in the files. " +
          "Never invent. If a value is not in the files, return an empty string for it. " +
          `Today is ${today()}; use it only for a 'date' or 'Datum' field about today. ` +
          "source_id is the id of the file the value comes from (empty if none). Keep the language and format of the source.",
      },
      {
        role: "user",
        content:
          `Form: ${form.title}\nFields:\n${form.fields.map((f) => `- ${f.name}: ${f.label}${f.options ? ` (one of: ${f.options.join(", ")})` : ""}${f.type === "check" ? " (yes/no)" : ""}`).join("\n")}\n\n` +
          `Files:\n${JSON.stringify(files)}`,
      },
    ],
  };
  const r = await fetch(`${chatUrl}/v1/chat/completions`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(`chat model ${r.status}`);
  const j = await r.json();
  let parsed = { fields: [] };
  try {
    parsed = JSON.parse(j.choices[0].message.content.replace(/^```json|```$/g, ""));
  } catch {}

  const byId = Object.fromEntries(files.map((f) => [f.id, f]));
  const values = {};
  for (const row of parsed.fields || []) {
    const f = form.fields.find((x) => x.name === row.name);
    const v = String(row.value || "").trim();
    if (!f || !v) continue;
    if (/[…*]{1,}|x{4,}/i.test(v)) {
      values[f.name] = { value: "", masked: true };
      continue;
    }
    const isToday = v === today();
    if (/\d/.test(v) && !isToday && !corpus.includes(norm(v))) continue;
    const src = byId[row.source_id];
    values[f.name] = { value: v, source: src ? { id: src.id, title: src.title } : isToday ? { id: "", title: "Today" } : null };
  }
  return { values, sources: files.map((f) => ({ id: f.id, title: f.title })) };
}

async function save(file, values) {
  const doc = await load(file);
  const form = doc.getForm();
  const font = await doc.embedFont(StandardFonts.Helvetica);
  for (const [name, value] of Object.entries(values)) {
    let f;
    try { f = form.getField(name); } catch { continue; }
    if (f instanceof PDFTextField) f.setText(String(value || ""));
    else if (f instanceof PDFCheckBox) /^(ja|yes|true|x|1)$/i.test(String(value).trim()) ? f.check() : f.uncheck();
    else if (f instanceof PDFDropdown && value) { try { f.select(String(value)); } catch {} }
  }
  form.updateFieldAppearances(font);
  const out = file.replace(/\.pdf$/i, "") + "_filled.pdf";
  fs.writeFileSync(out, await doc.save());
  return out;
}

module.exports = { isForm, read, fill, save };
