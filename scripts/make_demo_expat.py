"""Write the expat story into demo-data-expat/: Tom Mathew, a software engineer from Bengaluru, moves to Berlin on a Blue Card.

The demo for v2's proactive brain (Papierkram/plan/DEMO_EXPAT.md): 16 files that arrive over Sept-Dec 2026, in German
he can't read well. Files refer to each other (Beitragsnummer, Versichertennummer, appointment checklist, bank
statement), so the brain can connect them, notice what's missing and have drafts ready. Everything is invented:
people, firms, numbers (IBANs pass the checksum but use bank codes starting with 0, which no German bank has; IDs with a fake check digit). Every file says "Demo – fiktiv".
Dates are fixed around the hackathon day, Fri 11 Dec 2026.

Run: cd papierkram-api && uv run python ../scripts/make_demo_expat.py
Needs: Pillow (API venv), macOS `say` (voices Rishi, Anna), ffmpeg. Reuses the helpers of make_demo_plus.py.
"""
from __future__ import annotations

import ast
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "demo-data-expat"
OUT.mkdir(exist_ok=True)

# Load only the imports, constants and helper functions of make_demo_plus.py (not its file-writing code).
_src = (HERE / "make_demo_plus.py").read_text(encoding="utf-8")
_tree = ast.parse(_src)
_keep = [n for n in _tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))
         or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in ("SUP", "FOOT") for t in n.targets))]
_ns: dict = {"__name__": "demo_helpers"}
exec(compile(ast.Module(body=_keep, type_ignores=[]), "make_demo_plus_helpers", "exec"), _ns)
_ns["OUT"] = OUT  # helpers write into this folder
page_image, photo, fax, save_png, pdf, voice, T = (_ns[k] for k in ("page_image", "photo", "fax", "save_png", "pdf", "voice", "T"))

NAME, ADDR, PLZ = "Tom Mathew", "Gärtnerstraße 18, 2. OG links", "10245 Berlin"
STEUER_ID = "81 234 567 890"      # invented
KV_NR = "N184402917"              # invented
BEITRAG_NR = "492 718 305"        # invented
IBAN = "DE07 0909 0014 2620 4471 08"  # checksum-valid, but bank code 09090014 cannot exist (no German BLZ starts with 0)
EMPLOYER = "Nordlicht Software GmbH"
KASSE = "Krankenkasse Spree (fiktiv)"
HV = "Hausverwaltung Spreeblick GmbH"

# ------------------------------------------------------------------ September: arrival
pdf("2026-09-01_arbeitsvertrag_auszug.pdf", [[
    (16, "Arbeitsvertrag (Auszug)"), (10, ""),
    (11, f"zwischen {EMPLOYER}, Holzmarktstraße 9, 10243 Berlin (Arbeitgeber)"),
    (11, f"und {NAME}, derzeit wohnhaft in Bengaluru, Indien (Arbeitnehmer)"), (10, ""),
    (11, "§ 1 Beginn: Das Arbeitsverhältnis beginnt am 01.09.2026. Position: Senior Software Engineer."),
    (11, "§ 2 Probezeit: Die ersten sechs Monate gelten als Probezeit (bis 28.02.2027)."),
    (11, "§ 3 Vergütung: Bruttojahresgehalt 72.000 EUR, zahlbar in 12 Monatsraten zum Monatsende."),
    (11, "§ 4 Arbeitszeit: 40 Stunden pro Woche, Gleitzeit. Urlaub: 28 Arbeitstage pro Jahr."),
    (11, "§ 5 Umzugskosten: Der Arbeitgeber erstattet keine Umzugskosten."),
    (11, "§ 9 Kündigungsfrist: in der Probezeit zwei Wochen, danach drei Monate zum Monatsende."), (10, ""),
    (11, "Berlin, 15.06.2026"),
    (11, f"{EMPLOYER}, vertreten durch Jonas Weber (People Team)        {NAME}"),
]])

save_png("2026-09-08_wohnungsgeberbestaetigung_foto.jpg", photo(page_image(T(
    "# Wohnungsgeberbestätigung nach § 19 Bundesmeldegesetz",
    "",
    f"Wohnungsgeber: {HV}, Warschauer Platz 3, 10245 Berlin",
    f"Anschrift der Wohnung: {ADDR}, {PLZ}",
    "Einzugsdatum: 01.09.2026",
    f"Meldepflichtige Person: {NAME}, geb. 14.03.1993",
    "",
    "Hinweis: Die Anmeldung bei der Meldebehörde muss innerhalb",
    "von zwei Wochen nach dem Einzug erfolgen.",
    "",
    "Berlin, 03.09.2026       i.A. K. Lindner, Hausverwaltung",
)), rotate=1.2, blur=0.8, dark=0.93).convert("RGB"))

pdf("2026-09-14_anmeldebestaetigung_buergeramt.pdf", [[
    (15, "Bürgeramt Friedrichshain-Kreuzberg (fiktiv)"), (14, "Bestätigung der Anmeldung"), (10, ""),
    (11, f"Name: {NAME}    Geburtsdatum: 14.03.1993    Staatsangehörigkeit: indisch"),
    (11, f"Neue Wohnung (alleinige Wohnung): {ADDR}, {PLZ}"),
    (11, "Einzugsdatum: 01.09.2026      Anmeldedatum: 14.09.2026"),
    (11, "Familienstand: ledig      Religion: römisch-katholisch (rk)"),
    (10, ""),
    (11, "Ihre steuerliche Identifikationsnummer wird Ihnen vom Bundeszentralamt für Steuern"),
    (11, "in den nächsten Wochen per Post mitgeteilt."),
    (10, ""), (11, "Bitte bewahren Sie diese Bestätigung auf. Sie wird u. a. bei der Ausländerbehörde benötigt."),
]])

save_png("2026-09-22_brief_steuer_id_foto.jpg", photo(page_image(T(
    "# Mitteilung Ihrer steuerlichen Identifikationsnummer",
    "",
    "Bundeszentralamt für Steuern (fiktive Demo)",
    f"Herr {NAME}, {ADDR}, {PLZ}",
    "",
    f"Ihre Identifikationsnummer lautet: {STEUER_ID}",
    "",
    "Die Nummer gilt lebenslang. Bitte geben Sie sie Ihrem Arbeitgeber",
    "für den Lohnsteuerabzug an. Bewahren Sie dieses Schreiben gut auf.",
    "",
    "Datum: 18.09.2026",
)), rotate=-0.9, blur=0.7).convert("RGB"))

pdf("2026-09-25_krankenkasse_mitgliedsbescheinigung.pdf", [[
    (15, KASSE), (14, "Mitgliedsbescheinigung zur Vorlage beim Arbeitgeber"), (10, ""),
    (11, f"Versicherter: {NAME}, geb. 14.03.1993"), (11, f"Versichertennummer: {KV_NR}"),
    (11, "Mitglied seit: 01.09.2026      Versicherungsart: versicherungspflichtig beschäftigt"),
    (11, "Beitragssatz: allgemeiner Beitragssatz 14,6 % + Zusatzbeitrag 1,9 %"), (10, ""),
    (11, "Ihre elektronische Gesundheitskarte (eGK) senden wir Ihnen nach Eingang Ihres Passfotos zu."),
    (11, "Bitte laden Sie Ihr Foto in der App hoch oder senden Sie es per Post."), (10, ""),
    (11, "Berlin, 25.09.2026"),
]])

# ------------------------------------------------------------------ October
save_png("2026-10-05_rundfunkbeitrag_anmeldung.png", page_image(T(
    "# Rundfunkbeitrag: Anmeldung Ihrer Wohnung",
    "Beitragsservice (fiktive Demo), 50656 Köln",
    "",
    f"Herr {NAME}, {ADDR}, {PLZ}",
    f"Beitragsnummer: {BEITRAG_NR}",
    "",
    "Sie sind ab 01.09.2026 als Beitragszahler für Ihre Wohnung angemeldet.",
    "Der Rundfunkbeitrag beträgt 18,36 Euro im Monat.",
    "Zahlungsweise: vierteljährlich, 55,08 Euro, fällig zur Mitte des Quartals.",
    "Erste Zahlung: 55,08 Euro für September bis November, fällig am 15.10.2026.",
    "",
    "Tipp: Erteilen Sie uns ein SEPA-Lastschriftmandat, dann müssen Sie",
    "an nichts mehr denken.",
    "",
    "Köln, 01.10.2026",
)))

save_png("2026-10-20_auslaenderbehoerde_einladung_foto.jpg", photo(page_image(T(
    "# Landesamt für Einwanderung Berlin (fiktive Demo)",
    "Einladung zur Vorsprache – Blaue Karte EU (§ 18g AufenthG)",
    "",
    f"Herr {NAME}, {ADDR}, {PLZ}",
    "Vorgangsnummer: LEA-2026-0471-BK",
    "",
    "Termin: Dienstag, 12.01.2027, 09:30 Uhr, Raum 214",
    "Friedrich-Krause-Ufer 24, 13353 Berlin",
    "",
    "Bitte bringen Sie folgende Unterlagen im Original mit:",
    "1. gültiger Reisepass",
    "2. ein aktuelles biometrisches Passfoto",
    "3. Arbeitsvertrag",
    "4. Mietvertrag oder Wohnungsgeberbestätigung",
    "5. Anmeldebestätigung",
    "6. Nachweis der Krankenversicherung",
    "7. die letzten drei Gehaltsabrechnungen",
    "",
    "Gebühr: 100,00 Euro (EC-Karte). Bei Verhinderung bitte absagen.",
    "Ohne vollständige Unterlagen kann der Titel nicht erteilt werden.",
    size=24)), rotate=0.6, blur=0.9, dark=0.9).convert("RGB"))

voice("2026-10-28_voice_memo_call_with_landlord.m4a", [
    ("Rishi", "Voice memo, October twenty eighth. I just called the Hausverwaltung, Spreeblick, about the heating "
              "in the bedroom. A Mr Lindner said they will send someone, but he spoke very fast in German. "
              "I understood that the Nebenkosten advance is one hundred ninety euros a month, on top of the "
              "nine hundred sixty cold rent, so one thousand one hundred fifty in total. He also said I need to "
              "be home when the plumber comes and they will send a letter with the date. I have no idea what "
              "Nebenkostenabrechnung means, need to look that up."),
])

# ------------------------------------------------------------------ November
pdf("2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf", [[
    (15, "Beitragsservice (fiktive Demo)"), (14, "Zahlungserinnerung"), (10, ""),
    (11, f"Beitragsnummer: {BEITRAG_NR}"), (11, f"Herr {NAME}, {ADDR}, {PLZ}"), (10, ""),
    (11, "Leider haben wir Ihre Zahlung für den Zeitraum 09.2026 bis 11.2026 noch nicht erhalten."),
    (11, "Offener Betrag: 55,08 Euro"), (11, "Säumniszuschlag: 8,00 Euro"),
    (12, "Bitte überweisen Sie 63,08 Euro bis spätestens 15.12.2026."), (10, ""),
    (11, "Empfänger: Beitragsservice (Demo)   IBAN: DE72 0909 0027 0049 2718 30"),
    (11, f"Verwendungszweck: {BEITRAG_NR.replace(' ', '')}"), (10, ""),
    (11, "Geht die Zahlung nicht fristgerecht ein, müssen wir einen Festsetzungsbescheid erlassen;"),
    (11, "danach kann der Betrag im Wege der Zwangsvollstreckung eingezogen werden."),
    (10, ""), (11, "Köln, 10.11.2026"),
]])

pdf("2026-11-30_gehaltsabrechnung_november.pdf", [[
    (15, f"{EMPLOYER}"), (14, "Entgeltabrechnung November 2026"), (10, ""),
    (11, f"Mitarbeiter: {NAME}    Personalnummer: 1047    Eintritt: 01.09.2026"),
    (11, f"Steuer-ID: {STEUER_ID}    Steuerklasse: 1    Konfession: rk"),
    (11, f"Krankenkasse: {KASSE}    SV-Nummer: 65 140393 N 004 (Demo)"), (10, ""),
    (11, "Bruttogehalt                                   6.000,00 EUR"),
    (11, "Lohnsteuer                                    - 1.271,58 EUR"),
    (11, "Solidaritätszuschlag                               - 0,00 EUR"),
    (11, "Kirchensteuer (9 %)                             - 114,44 EUR"),
    (11, "Krankenversicherung inkl. Zusatzbeitrag            - 495,00 EUR"),
    (11, "Pflegeversicherung                               - 136,50 EUR"),
    (11, "Rentenversicherung                               - 558,00 EUR"),
    (11, "Arbeitslosenversicherung                          - 78,00 EUR"),
    (12, "Auszahlungsbetrag                               3.346,48 EUR"), (10, ""),
    (11, f"Überweisung auf IBAN {IBAN}"),
]])

save_png("2026-11-26_hausverwaltung_handwerkertermin.png", page_image(T(
    f"# {HV}",
    "Warschauer Platz 3, 10245 Berlin",
    "",
    f"Herr {NAME}, {ADDR}, {PLZ}",
    "Berlin, 26.11.2026",
    "",
    "# Ankündigung: Reparatur der Heizung und Prüfung der Wasserleitung",
    "",
    "Sehr geehrter Herr Mathew,",
    "die Firma Wärmetechnik Ost (Demo) kommt am",
    "Mittwoch, 16.12.2026, zwischen 08:00 und 12:00 Uhr in Ihre Wohnung.",
    "Bitte ermöglichen Sie den Zugang oder geben Sie den Schlüssel",
    "bis 15.12.2026 bei der Hausverwaltung ab.",
    "",
    "Ihre Nebenkostenabrechnung für 2026 erhalten Sie bis Ende 2027.",
    "",
    "Mit freundlichen Grüßen, K. Lindner",
)))

# ------------------------------------------------------------------ December
save_png("2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg", photo(page_image(T(
    f"# {KASSE}",
    "Postfach 10 20 30, 10115 Berlin",
    "",
    f"Herr {NAME}, {ADDR}, {PLZ}",
    f"Versichertennummer: {KV_NR}",
    "",
    "# Bitte um Unterlagen",
    "",
    "Für die Prüfung Ihres Versicherungsverhältnisses benötigen wir",
    "einen Nachweis Ihres aktuellen Arbeitsentgelts,",
    "z. B. eine aktuelle Gehaltsabrechnung,",
    "sowie ein Passfoto für Ihre Gesundheitskarte.",
    "",
    "Bitte senden Sie die Unterlagen bis zum 18.12.2026",
    "per Post oder über unsere App.",
    "",
    "Berlin, 01.12.2026",
)), rotate=-1.1, blur=0.8, dark=0.95).convert("RGB"))

(OUT / "2026-12-05_chat_export_colleague_tips.txt").write_text("""WhatsApp chat export (demo, invented) - Tom Mathew & Lukas (colleague)

[05.12.26, 18:02] Lukas: did you do your Anmeldung already? you need it for everything
[05.12.26, 18:03] Tom: yes in September! but the letters keep coming, all in German :(
[05.12.26, 18:04] Lukas: haha welcome. tip: keep the invoice from your moving company. you can deduct moving costs in your Steuererklärung 2026 because you moved for the job
[05.12.26, 18:05] Lukas: deadline for a voluntary tax return is 31.07.2027, but if you do it you usually get money back
[05.12.26, 18:06] Tom: ok. also why is there Kirchensteuer on my payslip?? I'm not religious
[05.12.26, 18:08] Lukas: did you write a religion at the Bürgeramt? then you pay 9% church tax. you can leave the church at the Amtsgericht, it costs about 30 euros
[05.12.26, 18:09] Tom: I think I wrote catholic because my family is... ok will check
[05.12.26, 18:10] Lukas: and the Rundfunkbeitrag, everybody has to pay that, even without a TV. don't ignore the letters
Demo – fiktiv. Alle Namen sind erfunden.
""", encoding="utf-8")

pdf("2026-12-07_rechnung_umzug.pdf", [[
    (15, "Blitz Umzüge & Transporte (Demo)"), (11, "Revaler Straße 2, 10245 Berlin"), (10, ""),
    (14, "Rechnung Nr. U-2026-0913"), (11, "Rechnungsdatum: 07.12.2026"), (11, f"Kunde: {NAME}, {ADDR}, {PLZ}"),
    (10, ""),
    (11, "Leistung: Umzug Flughafen BER / Lager -> Gärtnerstraße 18 am 02.09.2026"),
    (11, "2 Möbelpacker, 5 Stunden à 78,00 EUR                 780,00 EUR"),
    (11, "Transporter 7,5 t inkl. Kilometer                      260,00 EUR"),
    (11, "Verpackungsmaterial                                      200,00 EUR"),
    (12, "Gesamtbetrag (inkl. 19 % MwSt.)                     1.240,00 EUR"), (10, ""),
    (11, "Betrag dankend per Karte erhalten am 02.09.2026. Diese Rechnung dient als Beleg."),
]])

pdf("2026-12-09_kontoauszug_november.pdf", [[
    (15, "Spreebank (Demo) – Kontoauszug 11/2026"), (11, f"Kontoinhaber: {NAME}    IBAN: {IBAN}"), (10, ""),
    (11, "Datum       Buchung                                         Betrag"),
    (11, "01.11.2026  Miete Spreeblick GmbH Gärtnerstr. 18            -1.150,00"),
    (11, "03.11.2026  BVG Deutschlandticket                              -63,00"),
    (11, "07.11.2026  REWE Markt                                          -58,41"),
    (11, "12.11.2026  Mobilfunk Demo GmbH                                 -19,99"),
    (11, "18.11.2026  Überweisung an Familie (Indien)                    -400,00"),
    (11, "21.11.2026  Volkshochschule Deutschkurs A2                     -180,00"),
    (11, "30.11.2026  Gehalt Nordlicht Software GmbH                  +3.346,48"), (10, ""),
    (11, "Kontostand 30.11.2026                                        4.912,30"),
    (10, ""), (11, "Hinweis: Keine Lastschrift des Beitragsservice im November."),
]])

voice("2026-12-10_voice_memo_todo_before_christmas.m4a", [
    ("Rishi", "Note to self, December tenth. Before Christmas I need to sort out the German letters. "
              "The health insurance wants something by the eighteenth, I think my salary slip and a photo. "
              "The radio fee people sent a reminder, I never paid that. And the Blue Card appointment is in "
              "January, I still need a biometric photo. Also find out how to stop the church tax. "
              "And the plumber comes on the sixteenth in the morning, I have the team offsite that day."),
])

print("wrote", len(list(OUT.iterdir())), "files to", OUT)
