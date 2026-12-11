import { writeFileSync } from "node:fs";
import { PDFDocument, StandardFonts, rgb } from "pdf-lib";

const doc = await PDFDocument.create();
doc.setTitle("Antrag auf Fristverlängerung Einkommensteuer 2025");
const page = doc.addPage([595, 842]);
const sans = await doc.embedFont(StandardFonts.Helvetica);
const bold = await doc.embedFont(StandardFonts.HelveticaBold);
const ink = rgb(0.1, 0.09, 0.08);
const form = doc.getForm();

page.drawText("Antrag auf Fristverlängerung", { x: 56, y: 770, size: 20, font: bold, color: ink });
page.drawText("Einkommensteuererklärung 2025 · an das Finanzamt (Testformular, erfundene Daten)", { x: 56, y: 750, size: 10, font: sans, color: ink });

const rows = [
  ["name", "Name, Vorname"],
  ["anschrift", "Anschrift"],
  ["steuernummer", "Steuernummer"],
  ["finanzamt", "Finanzamt"],
  ["aktenzeichen", "Aktenzeichen"],
  ["schreiben_vom", "Ihr Schreiben vom"],
  ["frist_bisher", "Bisherige Frist"],
  ["frist_neu", "Beantragte Frist bis"],
  ["begruendung", "Begründung"],
  ["iban", "IBAN (für Erstattungen)"],
  ["datum", "Datum"],
];

let y = 700;
for (const [name, label] of rows) {
  page.drawText(label, { x: 56, y: y + 6, size: 10, font: sans, color: ink });
  const f = form.createTextField(name);
  f.acroField.dict.set(doc.context.obj("TU"), doc.context.obj(label));
  f.addToPage(page, { x: 200, y, width: 340, height: 22, font: sans, borderColor: rgb(0.74, 0.7, 0.64), borderWidth: 0.8 });
  y -= 40;
}
const cb = form.createCheckBox("belege_folgen");
cb.acroField.dict.set(doc.context.obj("TU"), doc.context.obj("Belege werden nachgereicht"));
page.drawText("Belege werden nachgereicht", { x: 222, y: y + 6, size: 10, font: sans, color: ink });
cb.addToPage(page, { x: 200, y: y + 2, width: 14, height: 14 });

page.drawText("Unterschrift ______________________________", { x: 56, y: y - 60, size: 10, font: sans, color: ink });
writeFileSync(new URL("../fixtures/2026-12-11_antrag_fristverlaengerung_formular.pdf", import.meta.url), await doc.save());
console.log("written fixtures/2026-12-11_antrag_fristverlaengerung_formular.pdf");
