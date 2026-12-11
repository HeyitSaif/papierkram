"""Rules pass (V2_PLAN.md §3 step 1): code checks the 2B's dates and amounts against the text. No model, ~10 ms.

Why: on the 37 demo files the 2B got 15 of 50 deadlines wrong (court 17.12 instead of 23.12, "by Monday" on the wrong
week, invented "today" deadlines) and the main amount right in 1 of 15 bills. Fable's prototype of these rules:
wrong deadlines 15 -> 1, amounts 13 of 15, no correct row lost (notes/fable-index-search-2026-12-11/REPORT.md §1.3).

    apply(verticals, text, name) -> verticals with
        doc_date   the date in the file name wins over the model's
        deadlines  each one kept (its date is written in the text, or computed from it), fixed (moved to the date the
                   text computes, e.g. "binnen zwei Wochen ab Zustellung"), or dropped; kept rows get source + basis
        money      the amount due first (largest amount on a "total / zu zahlen / offen" line), marked source "rule"
    payment(text) -> {iban, payee, purpose} of a payment request (for the payment card)
    paid_marker(text) -> the words that say it is already paid, or None
"""
from __future__ import annotations

import calendar
import datetime as dt
import re

MON = {"januar": 1, "jänner": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7,
       "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12, "january": 1, "february": 2,
       "march": 3, "may": 5, "june": 6, "july": 7, "october": 10, "december": 12,
       "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9, "okt": 10, "oct": 10,
       "nov": 11, "dez": 12, "dec": 12}
NUM = {"einer": 1, "eine": 1, "einem": 1, "one": 1, "a": 1, "zwei": 2, "two": 2, "drei": 3, "three": 3, "vier": 4,
       "four": 4, "fünf": 5, "five": 5, "sechs": 6, "six": 6, "sieben": 7, "seven": 7, "acht": 8, "eight": 8, "zehn": 10,
       "ten": 10, "vierzehn": 14, "fourteen": 14}
WD = {"monday": 0, "montag": 0, "tuesday": 1, "dienstag": 1, "wednesday": 2, "mittwoch": 2, "thursday": 3,
      "donnerstag": 3, "friday": 4, "freitag": 4, "saturday": 5, "samstag": 5, "sunday": 6, "sonntag": 6}
NOT_A_DEADLINE = re.compile(r"(?i)\b(start|starts|begin|begins|effective|commence|beginn|vertragsbeginn|gültig ab)\b")


def _mk(y: int, m: int, d: int) -> dt.date | None:
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def _fill(y: int | None, m: int, d: int, ref: dt.date) -> dt.date | None:
    """A date without a year is the next such date, at most 60 days back."""
    if y:
        return _mk(y, m, d)
    cand = _mk(ref.year, m, d)
    if cand and (cand - ref).days < -60:
        cand = _mk(ref.year + 1, m, d)
    return cand


def _add_months(d: dt.date, n: int) -> dt.date | None:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return _mk(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def explicit_dates(text: str, ref: dt.date) -> set[dt.date]:
    out: set[dt.date | None] = set()
    for d, m, y in re.findall(r"(?<![\d.,])(\d{1,2})\.\s?(\d{1,2})\.(?:\s?(\d{4}|\d{2})(?!\d))?", text):
        yy = int(y) if y else None
        if yy and yy < 100:
            yy += 2000
        if 1 <= int(m) <= 12:
            out.add(_fill(yy, int(m), int(d), ref))
    for y, m, d in re.findall(r"\b(20\d\d)-(\d\d)-(\d\d)\b", text):
        out.add(_mk(int(y), int(m), int(d)))
    for d, mon, y in re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\.?\s+(?:of\s+)?([A-Za-zäÄ]+)\.?\s*(20\d\d)?", text):
        if mon.lower() in MON:
            out.add(_fill(int(y) if y else None, MON[mon.lower()], int(d), ref))
    for mon, d, y in re.findall(r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d\d)?", text):
        if mon.lower() in MON:
            out.add(_fill(int(y) if y else None, MON[mon.lower()], int(d), ref))
    for d in re.findall(r"(?i)\b(?:the|am|zum|bis zum|on the|by the)\s+(\d{1,2})(?:st|nd|rd|th|\.)(?!\s?\d)", text):
        cand = _mk(ref.year, ref.month, int(d))  # "by the 18th": this month, or next month if already past
        if cand and cand < ref:
            cand = _mk(ref.year + (ref.month == 12), ref.month % 12 + 1, int(d))
        out.add(cand)
    for mon in re.findall(r"(?i)\b(?:ende|end of)\s+([A-Za-zä]+)", text):
        if mon.lower() in MON:
            m = MON[mon.lower()]
            y = ref.year + (m < ref.month - 2)
            out.add(_mk(y, m, calendar.monthrange(y, m)[1]))
    out.discard(None)
    return out  # type: ignore[return-value]


def relative_dates(text: str, ref: dt.date) -> dict[dt.date, str]:
    """Dates the text computes: "binnen zwei Wochen ab Zustellung (09.12.2026)", "by Monday". -> {date: basis}"""
    out: dict[dt.date, str] = {}
    anchor, anchor_txt = ref, f"the document date {ref:%d.%m.%Y}"
    m = re.search(r"(?i)(zugestellt am|zustellung am|einzug(?:sdatum)?(?: am)?:?|eingezogen am|ausgestellt am|"
                  r"zugang am|erhalten am)\s*(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
    if m and (a := _mk(int(m.group(4)), int(m.group(3)), int(m.group(2)))):
        anchor, anchor_txt = a, f"{m.group(1).strip(' :')} {a:%d.%m.%Y}"
    for phrase, n, unit in re.findall(r"(?i)(\b(?:binnen|innerhalb|within|in)\b(?:\s+einer\s+frist)?(?:\s+von)?\s+"
                                      r"(\d{1,2}|[a-zäöü]+)\s+(tag|day|woche|week|monat|month)[a-z]*)", text):
        k = int(n) if n.isdigit() else NUM.get(n.lower())
        if not k:
            continue
        u = unit.lower()
        d = anchor + dt.timedelta(days=k) if u in ("tag", "day") else \
            anchor + dt.timedelta(weeks=k) if u in ("woche", "week") else _add_months(anchor, k)
        if d:
            out[d] = f"{' '.join(phrase.split())} from {anchor_txt}"
    for phrase, w in re.findall(r"(?i)(\b(?:by|bis|until|on|am|next|nächsten|kommenden)\s+(monday|tuesday|wednesday|"
                                r"thursday|friday|saturday|sunday|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag))\b", text):
        delta = (WD[w.lower()] - ref.weekday()) % 7 or 7
        out.setdefault(ref + dt.timedelta(days=delta), f'"{phrase.strip()}" counted from {ref:%a %d.%m.%Y}')
    return out


def ref_date(v: dict, name: str) -> dt.date:
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)", name or "")
    if m and (d := _mk(int(m[1]), int(m[2]), int(m[3]))):
        return d
    try:
        return dt.date.fromisoformat(v.get("doc_date") or "")
    except ValueError:
        return dt.date.today()


def check_deadlines(deadlines: list[dict], text: str, ref: dt.date) -> list[dict]:
    ex, rel = explicit_dates(text, ref), relative_dates(text, ref)
    used: set[dt.date] = set()
    out = []
    for d in deadlines:
        try:
            dd = dt.date.fromisoformat(d.get("date") or "")
        except ValueError:
            continue
        what = d.get("what") or ""
        if NOT_A_DEADLINE.search(what) and dd <= ref:
            continue  # a contract start, not something to do
        if dd in rel:
            new, src, basis = dd, "rule", rel[dd]
        elif dd in ex and dd != ref:
            new, src, basis = dd, "text", None
        elif free := (set(rel) - used - ex):
            new = min(free, key=lambda x: abs((x - dd).days))
            src, basis = "rule", rel[new] + f" (the model said {dd:%d.%m.%Y})"
        else:
            continue  # the date is the document's own date, or written nowhere: invented
        used.add(new)
        out.append({**d, "date": new.isoformat(), "source": src, **({"basis": basis} if basis else {})})
    seen, uniq = set(), []
    for d in out:  # the same date for the same thing once
        k = (d["date"], (d.get("what") or "")[:40].lower())
        if k not in seen:
            seen.add(k)
            uniq.append(d)
    return uniq


# ---------------------------------------------------------------- amounts
_AMT = r"(\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,3}(?:,\d{3})+\.\d{2}|\d+[.,]\d{2})"
_CUR = re.compile(_AMT + r"\s?(?:€|EUR|Euro)\b|(?:€|EUR)\s?" + _AMT)
_TOTAL = re.compile(r"(?i)(gesamtbetrag|rechnungsbetrag|zu zahlen|zahlbetrag|offener betrag|offenen betrag|"
                    r"gesamtforderung|gesamt|summe|total|amount due|\bauszahlung|\bauszahlungsbetrag|jahresbeitrag|"
                    r"zu überweisen|insgesamt|noch offen|bitte überweisen|nachzahlung|restbetrag|fällig bis|zahlbar bis|balance due)")


def _val(s: str) -> float:
    s = s.replace(" ", "")
    s = s.replace(".", "").replace(",", ".") if re.search(r",\d{2}$", s) else s.replace(",", "")
    return float(s)


def main_amount(text: str) -> tuple[float | None, str | None]:
    """(amount, the line it stands on): the largest amount on a 'total / zu zahlen / offen' line, else the largest."""
    best, best_line, allv = None, None, []
    for line in text.splitlines():
        vals = [_val(a or b) for a, b in _CUR.findall(line)]
        if not vals and _TOTAL.search(line):
            vals = [_val(x) for x in re.findall(r"(?<![\d.,/])" + _AMT + r"(?![\d.,/]|\s?%)", line)]
        allv += [(x, line) for x in vals]
        if vals and _TOTAL.search(line) and (best is None or max(vals) > best):
            best, best_line = max(vals), line.strip()
    if best is None and allv:
        best, best_line = max(allv)
        best_line = best_line.strip()
    return best, best_line


# ---------------------------------------------------------------- payment slots, paid state
_IBAN = re.compile(r"\b([A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?)\b")
_PAID = re.compile(r"(?i)(dankend erhalten|betrag erhalten|bereits bezahlt|bereits beglichen|wurde bezahlt|ist bezahlt|"
                   r"per karte (?:bezahlt|erhalten)|bar bezahlt|wird (?:von ihrem konto )?abgebucht|wird per lastschrift|"
                   r"paid in full|already paid|has been paid)")


def payment(text: str) -> dict:
    out: dict = {}
    m = _IBAN.search(text)
    if m:
        out["iban"] = re.sub(r"\s+", "", m.group(1))
        lines = text.splitlines()
        i = next((n for n, ln in enumerate(lines) if m.group(1) in ln), None)
        for ln in (lines[max(0, i - 3): i + 4] if i is not None else []):
            if mm := re.search(r"(?i)(?:empfänger|zahlungsempfänger|kontoinhaber|payee|recipient)\s*:?\s*(.+)", ln):
                out["payee"] = mm.group(1).strip()[:80]
                break
    if mm := re.search(r"(?i)(?:verwendungszweck|zahlungsreferenz|reference|referenz)\s*:?\s*(.+)", text):
        out["purpose"] = mm.group(1).strip()[:80]
    return out


def money_label(line: str | None, model_money: list, amt: float) -> str:
    """The label of the amount due: its line without markdown and without the amount ("Gesamtbetrag"). A scan's text can
    be one long image description ("IMAGE: This is a German debt collection notice…"): then the model's own label, or
    "amount due"."""
    s = re.sub(r"\s+", " ", re.sub(r"[*_#|`>]+", " ", line or "")).strip()
    s = re.sub(r"[:\s]*(?:EUR|€)?\s*-?\d[\d.]*,\d{2}\s*(?:EUR|€)?\s*$", "", s).strip(" :")
    if not s or s.upper().startswith("IMAGE") or len(s) > 60:
        s = next((str(m.get("what")) for m in model_money if _same(m.get("amount"), amt) and m.get("what")), "") or "amount due"
    return s[:80]


def paid_marker(text: str) -> str | None:
    m = _PAID.search(text)
    return m.group(1) if m else None


# ---------------------------------------------------------------- the pass
def apply(v: dict, text: str, name: str = "") -> dict:
    v = dict(v)
    ref = ref_date(v, name)
    if re.search(r"20\d\d-\d\d-\d\d", name or ""):
        v["doc_date"] = ref.isoformat()  # the date in the file name wins over the model's
    v["deadlines"] = check_deadlines(v.get("deadlines") or [], text, ref)
    amt, line = main_amount(text)
    if amt is not None:
        money = [m for m in (v.get("money") or []) if not _same(m.get("amount"), amt)]
        v["money"] = [{"amount": amt, "currency": "EUR", "what": money_label(line, v.get("money") or [], amt), "source": "rule"}] + money
    if marker := paid_marker(text):
        v["paid"] = marker
    head = "\n".join([ln for ln in (text or "").splitlines() if ln.strip()][:6])
    if re.search(r"(?i)\b\w*vertrag\b(?!s?nummer)|\bagreement\b|\bcontract\b|vertragsparteien", head) and \
            not re.search(r"(?i)einladung|invitation|bitte bringen", text or ""):
        v["category"] = "contracts"
    elif re.search(r"(?i)\b(rechnung|mahnung|zahlungserinnerung|invoice|kontoauszug|account statement|beitragsbescheid|"
                   r"nebenkostenabrechnung|betriebskostenabrechnung)\b", head) and (amt is not None):
        v["category"] = "bills"
    v["_rules"] = 1  # rules pass applied (proactive.backfill_rules skips these)
    return v


def _same(a, b: float) -> bool:
    try:
        return abs(float(a) - b) < 0.005
    except (TypeError, ValueError):
        return False
