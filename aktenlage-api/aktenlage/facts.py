"""Facts from text, decided by code (rules), not by a model: court references, dates, the type of document,
sender, people, organisations, amounts, IBANs, and deadlines with the rule that produced them."""
from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

NAME = r"[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜ][a-zäöüß]+)?"
PERSON = rf"(?:Dr\. |Dipl\.-Ing\. )?{NAME} {NAME}"
REF_RE = re.compile(r"\b(\d{1,3} ?(?:[A-Z][a-z]{0,2}|VI|IV|II|III) ?\d{1,5}/\d{2})\b|\b(B-\d{4}-\d{3})\b|\b(P-\d{4})\b")
DATE_RE = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
IBAN_RE = re.compile(r"\b(DE\d{2}(?: ?\d{4}){4} ?\d{2})\b")
AMOUNT_RE = re.compile(r"(\d{1,3}(?:\.\d{3})*,\d{2}) ?(?:€|EUR)|EUR ?(\d{1,3}(?:[.,]\d{3})*)")
ORG_RE = re.compile(r"((?:[A-ZÄÖÜ][\wäöüßÄÖÜ&\-]*\.? ){0,3}[A-ZÄÖÜ][\wäöüßÄÖÜ&\-]*\.? (?:GmbH|AG|e\.V\.|B\.V\.|KG|eG|SE)(?!\w))")
COURT_RE = re.compile(r"\b((?:Landgericht|Amtsgericht|Arbeitsgericht|Oberlandesgericht|Sozialgericht) [A-ZÄÖÜ][a-zäöüß]+)")
ROLE_PERSON = [
    (re.compile(rf"\bZeugin? ({PERSON})"), "witness"),
    (re.compile(rf"Zeugnis (?:der|des) ({PERSON})"), "witness"),
    (re.compile(rf"Geschäftsführer(?:in)?:? (?:Herr |Frau )?({PERSON})"), "officer"),
    (re.compile(rf"\b(?:Frau|Herrn?) ({PERSON})"), "person"),
    (re.compile(rf"\b(?:RAin|RA|Rechtsanwältin|Rechtsanwalt) ((?:Dr\. )?{NAME} {NAME})"), "counsel"),
    (re.compile(rf"\b(Dipl\.-Ing\. {NAME} {NAME})"), "expert"),
    (re.compile(rf"(?:Patient|Versicherter|Versicherte):? ({NAME} {NAME})"), "patient"),
    (re.compile(rf"\bdirector ({NAME} {NAME})"), "officer"),
]
STOP_NAMES = {"Damen Und", "Sehr Geehrte", "Mit Freundlichen", "Viele Grüße", "Unser Zeichen", "Ihr Zeichen"}
MONTHS = {"JAN": 1, "FEB": 2, "MÄR": 3, "MAR": 3, "APR": 4, "MAI": 5, "JUN": 6, "JUL": 7, "AUG": 8, "SEP": 9,
          "OKT": 10, "NOV": 11, "DEZ": 12}
NUM = {"einer": 1, "eine": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6}

DOC_TYPES = [  # first match wins; (pattern, type, German label)
    (r"\bLadung zu[mr]? ", "summons", "Ladung"),
    (r"\bVerf(?:ü|ii|u|ti)gung\b", "court_order", "Verfügung"),
    (r"\bKlageerwiderung\b", "pleading", "Klageerwiderung"),
    (r"^\s*Klage\s*$|\bwir beantragen, die Beklagte\b", "complaint", "Klage"),
    (r"^\s*Rechnung\b|\bRechnung(?:s)?[- ]?(?:Nr|nummer)", "invoice", "Rechnung"),
    (r"\bGutachten\b", "expert_report", "Gutachten"),
    (r"\bKündigung\b", "termination", "Kündigung"),
    (r"\bMandatsvereinbarung\b", "engagement", "Mandatsvereinbarung"),
    (r"\bProtokoll\b", "site_report", "Protokoll"),
    (r"\bFramework Agreement\b|\bRahmenvertrag\b", "contract", "Vertrag"),
    (r"\bLaborbefund\b", "lab_report", "Laborbefund"),
    (r"\bÜberweisungsschein\b", "referral", "Überweisung"),
    (r"\bEntlassbrief\b", "discharge_letter", "Entlassbrief"),
    (r"\bFacharztbrief\b", "specialist_letter", "Facharztbrief"),
    (r"\bMedikationsplan\b", "medication_plan", "Medikationsplan"),
    (r"\bBefund MRT\b|\bRadiologie\b", "imaging_report", "Radiologiebefund"),
    (r"\bEinwilligung\b", "consent", "Einwilligung"),
    (r"\bAnforderung von Unterlagen\b", "insurer_letter", "Schreiben Krankenkasse"),
    (r"\bTerminnotiz\b", "appointment", "Terminnotiz"),
    (r"\bAktennotiz\b", "file_note", "Aktennotiz"),
    (r"\bRechnung\b", "invoice", "Rechnung"),
    (r"\bBeleg\b", "receipt", "Beleg"),
    (r"^Position;Betrag|Hauptforderung", "cost_table", "Kostenaufstellung"),
    (r"^Wert;Messung", "lab_table", "Laborwerte"),
]


def norm_id(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def to_date(dd: str, mm: str, yyyy: str) -> date | None:
    try:
        return date(int(yyyy), int(mm), int(dd))
    except ValueError:
        return None


def workday(d: date) -> date:
    """End of a period that falls on a weekend moves to Monday (§ 222 Abs. 2 ZPO). Holidays: 25./26.12. and 1.1."""
    while d.weekday() >= 5 or (d.month, d.day) in ((12, 25), (12, 26), (1, 1)):
        d += timedelta(days=1)
    return d


def _dates(text: str) -> list[date]:
    return [x for x in (to_date(*m.groups()) for m in DATE_RE.finditer(text)) if x]


def doc_date(text: str, name: str) -> date | None:
    m = re.search(r"(?:den|Datum:?|vom|Eingang:?) (\d{1,2})\.(\d{1,2})\.(\d{4})", text)
    if m and (d := to_date(*m.groups())):
        return d
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", name)
    if m:
        return to_date(m.group(3), m.group(2), m.group(1))
    ds = _dates(text[:600])
    return ds[0] if ds else None


def doc_type(text: str, name: str, kind: str) -> tuple[str, str]:
    if kind == "email" or name.endswith(".eml"):
        return "email", "E-Mail"
    head = text[:900]
    for pat, t, label in DOC_TYPES:
        if re.search(pat, head, re.M):
            return t, label
    if kind == "image":
        return "photo", "Foto"
    return "letter", "Schreiben"


def stamp_date(text: str) -> date | None:
    """A received stamp, as OCR reads it: 'EINGEGANGEN 09. DEZ. 2026'."""
    m = re.search(r"GEGANGEN\W{0,6}(\d{1,2})\W{0,3}([A-ZÄ]{3})\W{0,3}(\d{4})", text.upper())
    if m and m.group(2) in MONTHS:
        return to_date(m.group(1), str(MONTHS[m.group(2)]), m.group(3))
    return None


def deadlines(text: str, dated: date | None, dtype: str) -> list[dict]:
    out: list[dict] = []
    flat = " ".join(text.split())
    m = re.search(r"binnen (?:einer Frist von )?(\w+) Wochen? nach (Zustellung|Zugang)", flat)
    if m:
        n = NUM.get(m.group(1).lower()) or (int(m.group(1)) if m.group(1).isdigit() else None)
        served, basis = stamp_date(text), "received stamp"
        if not served:
            z = re.search(r"(?:Zugegangen|zugestellt) am (\d{1,2})\.(\d{1,2})\.(\d{4})", flat)
            served, basis = (to_date(*z.groups()), "stated date of receipt") if z else (None, "")
        if not served and dated:
            served, basis = dated, "letter date (no stamp found: please check)"
        if n and served:
            raw = served + timedelta(weeks=n)
            due = workday(raw)
            what = "Stellungnahme" if "Stellung" in flat else ("Kündigungsschutzklage" if "Kündigungsschutz" in flat else "Frist")
            q = re.search(r"[^.]*binnen[^.]*\.", flat)
            out.append({"due": due.isoformat(), "what": what, "kind": "period", "done": False,
                        "basis": f"{basis} {served.strftime('%d.%m.%Y')} + {n} {'Woche' if n == 1 else 'Wochen'}"
                                 + (f", moved from {raw.strftime('%d.%m.')} (weekend/holiday)" if due != raw else ""),
                        "served": served.isoformat(), "quote": q.group(0).strip() if q else ""})
    for m in re.finditer(r"bis zum (\d{1,2})\.(\d{1,2})\.(\d{4})", flat):
        if d := to_date(*m.groups()):
            out.append({"due": d.isoformat(), "what": "Unterlagen einreichen" if dtype == "insurer_letter" else "Frist",
                        "kind": "date", "done": False, "basis": "date stated in the letter", "quote": m.group(0)})
    m = re.search(r"Termin[^.]{0,120}?(\d{1,2})\.(\d{1,2})\.(\d{4}),? (\d{1,2}:\d{2}) Uhr", flat)
    if m and (d := to_date(*m.groups()[:3])):
        out.append({"due": d.isoformat(), "what": f"Mündliche Verhandlung {m.group(4)} Uhr" if dtype == "summons" else f"Termin {m.group(4)} Uhr",
                    "kind": "hearing", "done": False, "basis": "date stated in the summons", "quote": m.group(0)[-80:]})
    m = re.search(r"Gültig bis:? (\d{1,2})\.(\d{1,2})\.(\d{4})", flat)
    if m and (d := to_date(*m.groups())):
        out.append({"due": d.isoformat(), "what": "Überweisung gültig bis", "kind": "validity", "done": False,
                    "basis": "date on the referral", "quote": m.group(0)})
    if dtype == "invoice" and dated and (m := re.search(r"[Zz]ahlbar binnen (\d+) Tagen", flat)):
        out.append({"due": (dated + timedelta(days=int(m.group(1)))).isoformat(), "what": "Zahlung", "kind": "payment",
                    "done": False, "basis": f"invoice date + {m.group(1)} days", "quote": m.group(0)})
    return out


def people(text: str) -> list[dict]:
    text = " ".join(text.split())
    seen: dict[str, dict] = {}
    for rx, role in ROLE_PERSON:
        for m in rx.finditer(text):
            n = " ".join(m.group(1).split())
            if n in STOP_NAMES or any(w in n for w in ("GmbH", "Gericht", "Kanzlei")):
                continue
            if n not in seen or (seen[n]["role"] == "person" and role != "person"):
                seen[n] = {"name": n, "role": role}
    return list(seen.values())


def orgs(text: str) -> list[str]:
    text = " ".join(text.split())
    out = []
    for m in list(ORG_RE.finditer(text)) + list(COURT_RE.finditer(text)):
        o = " ".join(m.group(1).split())
        lead = r"^(?:Die|Der|Das|Den|An|Von|Gegen|Durch|Unser|Unseren|Nachunternehmer|Firma|Mit|Bei|Für|Und|In|Wir|Ihre?|Grüßen|Grüße|Gruß|freundlichen|Sachen|Namens|Auftrag|Mandantin|Beklagte|Klägerin) "
        while re.match(lead, o, flags=re.I):  # "Mit freundlichen Grüßen Baufix GmbH" -> "Baufix GmbH"
            o = re.sub(lead, "", o, count=1, flags=re.I)
        if o and o not in out and len(o) < 60 and not o.startswith(("Ihr", "Unser")) and not re.search(r"gericht (?:Dr|Am|Den)$", o):
            out.append(o)
    return out


def officers(text: str) -> list[tuple[str, str, str]]:
    """(organisation, person, proof line): 'Baufix GmbH ... vertreten durch den Geschäftsführer Jens Kramer'."""
    out = []
    flat = " ".join(text.split())
    for m in re.finditer(rf"Geschäftsführer(?:in)?:? (?:Herr |Frau )?({PERSON})", flat):
        before = flat[max(0, m.start() - 260):m.start()]
        cands = list(ORG_RE.finditer(before))
        if cands:
            org = cands[-1].group(1)
        else:
            after = list(ORG_RE.finditer(flat[m.end():m.end() + 90]))
            if not after:
                continue
            org = after[0].group(1)
        org = re.sub(r"^(?:die|der|den|gegen|Ansprechpartner dort ist der|unseren Nachunternehmer|Nachunternehmer) ", "", " ".join(org.split()))
        s = max(flat.rfind(".", 0, m.start()) + 1, m.start() - 200)
        out.append((org.strip(), m.group(1), flat[s:m.end() + 2].strip()))
    for m in re.finditer(rf"({ORG_RE.pattern})[^.]{{0,80}}?represented by its director ({NAME} {NAME})", flat):
        out.append((m.group(1).strip(), m.group(m.lastindex), m.group(0)))
    return out


def amounts(text: str) -> list[float]:
    out = []
    for m in AMOUNT_RE.finditer(text):
        s = m.group(1) or m.group(2)
        try:
            v = float(s.replace(".", "").replace(",", ".")) if m.group(1) else float(s.replace(",", "").replace(".", ""))
        except ValueError:
            continue
        if v not in out:
            out.append(v)
    return out


def refs(text: str) -> list[str]:
    out = []
    for m in REF_RE.finditer(text):
        r = next(g for g in m.groups() if g)
        r = " ".join(r.split())
        if r not in out:
            out.append(r)
    return out


def sender(text: str, email: dict | None) -> str:
    if email and email.get("from"):
        return re.sub(r"\s*<.*?>", "", email["from"]).strip().strip('"')
    for line in text.splitlines()[:4]:
        line = line.strip()
        if len(line) > 3:
            return line.split(" · ")[0][:80]
    return ""


def title_of(text: str, label: str, email: dict | None, name: str) -> str:
    if email and email.get("subject"):
        return email["subject"].split(" · ")[0]
    for line in text.splitlines()[:30]:
        l = line.strip()
        if label and l.lower()[:4] == label.lower()[:4] and len(l) < 90:
            return label if len(l) <= len(label) + 3 else l
    for line in text.splitlines()[:30]:
        l = line.strip("# ").strip()
        if re.match(r"^(Ladung|Verfügung|Klage|Gutachten|Rechnung|Ordentliche|Protokoll|Mandats|Laborbefund|Überweisung|Entlass|Facharzt|Bundes|Befund|Einwilligung|Anforderung|Mitteilung|Ihr Schreiben|Nachunternehmer|Framework|Beleg|Anfrage)", l) and len(l) < 90:
            return l
    return Path(name).stem[11:].replace("_", " ").strip().capitalize() or Path(name).stem


def summary_of(text: str, limit: int = 260) -> str:
    flat = " ".join(text.split())
    for marker in ("Begründung", "Sehr geehrte", "hiermit", "Wir berichten", "Ergebnis:", "Anwesend:", "In dem", "In der Sache", "In dem Verfahren"):
        i = flat.find(marker)
        if i >= 0:
            flat = flat[i:]
            break
    s = re.split(r"(?<=[.!?])\s", flat)
    out = ""
    for x in s:
        if len(out) + len(x) > limit:
            break
        out += x + " "
    return (out or flat[:limit]).strip()


def sensitive(text: str) -> dict:
    out = {}
    if m := IBAN_RE.search(text):
        out["iban"] = m.group(1)
    if m := re.search(r"geb\.(?: am)? (\d{1,2}\.\d{1,2}\.\d{4})", text):
        out["dob"] = m.group(1)
    if m := re.search(r"Versichertennr\.:? ([A-Z]\d{9})", text):
        out["insurance_no"] = m.group(1)
    return out


def mask(field: str, v: str) -> str:
    if field == "iban":
        return v[:2] + "** **** **** " + v.replace(" ", "")[-4:]
    if field == "dob":
        return "**.**." + v[-4:]
    return v[:3] + "******" + v[-1:]


def analyse(text: str, name: str, kind: str, email: dict | None = None) -> dict:
    dated = doc_date(text, name)
    dtype, label = doc_type(text, name, kind)
    ppl = people(text)
    return {
        "doc_type": dtype, "doc_label": label, "doc_date": dated.isoformat() if dated else None,
        "year_month": dated.strftime("%Y-%m") if dated else None,
        "title": title_of(text, label, email, name), "summary": summary_of(text),
        "sender": sender(text, email), "refs": refs(text), "people": ppl, "orgs": orgs(text),
        "officers": officers(text), "money": amounts(text), "deadlines": deadlines(text, dated, dtype),
        "sensitive": sensitive(text),
    }
