"""Vertragsnummern und Sammelabbuchungen (T-142). Reine Logik ohne Home-Assistant-Abhängigkeit.

Eine **Sammelabbuchung** ist ein Umsatz, hinter dem mehrere Verträge stehen. Der Verwendungszweck nennt je Vertrag ein Paar aus
Vertragsnummer, Zeitraum (MM/JJJJ) und Betrag, zum Beispiel `1.2345678.90 12/2025 319,69 3.9876543.21 12/2025 1.438,01`.
Erkannt wird nur dieses Muster (anbieterspezifisch, bewusst eng) und nur, wenn die Summe der Beträge in ganzen Cent genau den
Umsatzbetrag ergibt; alles andere bleibt unverändert. Die Erkennung liest nur den Verwendungszweck, nichts wird gespeichert.

Die **Vertragsnummer** eines Umsatzes (für Anzeige, Export und Suche) ist abgeleitet und wird nicht gespeichert: Nummern aus solchen
Paaren, Nummern hinter „Vertragsnummer“, „Versicherungsnummer“, „Policennummer“ (mit „-Nr.“ als Kurzform) und die Vertragsnummer
eines zugeordneten Fixpostens, wenn sie im Text steht. IBAN, EREF, MREF, CRED, KREF, BIC und Ähnliches zählen nie.
"""

from __future__ import annotations

import re
from typing import Any

MAX_PAIRS = 20  # wie die Obergrenze der Aufteilung (bookings.MAX_SPLITS)
MIN_DIGITS = 6  # eine Vertragsnummer hat mindestens so viele Ziffern

# Felder der Bankzeile, deren Wert nie eine Vertragsnummer ist (stehen im Verwendungszweck vor dem Wert, meist mit Doppelpunkt)
_NOT_CONTRACT = {"eref", "mref", "cred", "kref", "iban", "bic", "svwz", "orig", "abwa", "abwe", "oamt", "coam", "creditor", "mandat", "mandatsreferenz", "gläubiger-id", "glaeubiger-id"}

# <Nummer> <MM/JJJJ> <Betrag>: Nummer aus Ziffern mit Punkten, Bindestrichen oder Schrägstrichen, Betrag mit Komma (optional Tausenderpunkt, optional Minus).
# Die Bank bricht den Verwendungszweck mitten im Jahr um ("12/202" und "5"): zwischen dritter und vierter Jahresziffer ist ein Leerzeichen erlaubt.
_PAIR = re.compile(
    r"(?<![\w.,/-])(?P<nr>\d[\d./-]{3,22}\d)\s+(?P<mm>0[1-9]|1[0-2])/(?P<y1>20\d)\s?(?P<y2>\d)\s+(?P<amt>-?(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2})(?![\d,])"
)
# „Vertragsnummer: 123456“, „Vers.-Nr. 1.234.567“, „Policennummer 12345678“
_LABELED = re.compile(
    r"(?<!\w)(?:vertrags|versicherungs|policen?|vers\.?)\s*-?\s*(?:nummer|nr\.?)\s*[:.]?\s*(?P<nr>[A-Za-z0-9][A-Za-z0-9./-]{3,28})", re.IGNORECASE
)
_DATE_LIKE = re.compile(r"^\d{1,2}\.\d{1,2}\.(?:\d{2}|\d{4})$")  # 01.12.2025 ist ein Datum, keine Nummer
_IBAN_LIKE = re.compile(r"^[A-Za-z]{2}\d{2}[A-Za-z0-9]{10,}$")


def compact(nr: Any) -> str:
    """Vergleichsform einer Vertragsnummer: nur Buchstaben und Ziffern, klein."""
    return re.sub(r"[^A-Za-z0-9]", "", str(nr or "")).lower()


def _digits(text: str) -> int:
    return sum(c.isdigit() for c in text)


def _cents(amount_text: str) -> int:
    neg = amount_text.startswith("-")
    body = amount_text.lstrip("-").replace(".", "").replace(",", ".")
    whole, _, frac = body.partition(".")
    value = int(whole or 0) * 100 + int((frac + "00")[:2])
    return -value if neg else value


def _label_before(text: str, pos: int) -> str:
    """Letztes Wort vor `pos` (ohne Doppelpunkt und Satzzeichen, klein), um Feldnamen wie EREF zu erkennen."""
    head = text[:pos].rstrip()
    m = re.search(r"([^\s]+)$", head)
    return re.sub(r"[:;,.]+$", "", m.group(1)).lower() if m else ""


def find_pairs(purpose: str, iban: str | None = None) -> list[dict[str, Any]]:
    """Paare aus Vertragsnummer, Zeitraum und Betrag im Verwendungszweck, in der Reihenfolge des Textes.

    `contract` (so geschrieben wie im Text), `period` (MM/JJJJ), `cents` (Betrag in Cent, mit Vorzeichen wie im Text).
    Nummern mit weniger als 6 Ziffern, hinter einem Feldnamen wie EREF oder MREF und Teile der eigenen IBAN zählen nicht."""
    text = " ".join(str(purpose or "").split())
    own = compact(iban)
    out = []
    for m in _PAIR.finditer(text):
        nr = m.group("nr")
        if _digits(nr) < MIN_DIGITS or _DATE_LIKE.match(nr) or _label_before(text, m.start()) in _NOT_CONTRACT:
            continue
        if own and compact(nr) and compact(nr) in own:
            continue
        out.append({"contract": nr, "period": f"{m.group('mm')}/{m.group('y1')}{m.group('y2')}", "cents": _cents(m.group("amt"))})
    return out


def detect(b: dict[str, Any]) -> dict[str, Any] | None:
    """Sammelabbuchung erkennen. None: kein Kandidat (weniger als 2 Paare, schon aufgeteilt, Umbuchung oder zu viele Paare).

    Sonst `{"n", "ok", "total", "sum", "parts"}`: `ok` nur, wenn die Summe der Beträge in Cent genau den Umsatzbetrag ergibt und kein Teil 0 ist.
    `parts`: [{"contract", "period", "amount"}] mit dem Vorzeichen des Umsatzes (Ausgabe negativ), nur bei `ok`.
    Beträge im Text ohne Vorzeichen gelten als Beträge in Richtung des Umsatzes; steht im Text ein Minus (Gutschrift im Sammelbetrag),
    zählt es gegen die Richtung."""
    if b.get("kind") == "transfer" or b.get("splits"):
        return None
    pairs = find_pairs(b.get("purpose") or "", b.get("iban"))
    if len(pairs) < 2 or len(pairs) > MAX_PAIRS:
        return None
    total = int(round(float(b["amount"]) * 100))
    raw = sum(p["cents"] for p in pairs)
    info: dict[str, Any] = {"n": len(pairs), "ok": False, "total": total / 100, "sum": raw / 100, "parts": []}
    if any(p["cents"] == 0 for p in pairs):
        return info
    sign = -1 if total < 0 else 1
    if raw == abs(total):  # Beträge ohne Richtung: je Teil mit dem Vorzeichen des Umsatzes
        info["ok"] = True
        info["parts"] = [{"contract": p["contract"], "period": p["period"], "amount": sign * p["cents"] / 100} for p in pairs]
    elif raw == total:  # Beträge schon mit Vorzeichen
        info["ok"] = True
        info["parts"] = [{"contract": p["contract"], "period": p["period"], "amount": p["cents"] / 100} for p in pairs]
    return info


def numbers(b: dict[str, Any], items: dict[str, dict[str, Any]] | None = None) -> list[str]:
    """Vertragsnummern eines Umsatzes für Anzeige, Export und Suche (ohne Wiederholung, höchstens 20)."""
    seen: dict[str, str] = {}

    def add(nr: str) -> None:
        key = compact(nr)
        if key and key not in seen and len(seen) < MAX_PAIRS:
            seen[key] = str(nr).strip()

    for p in b.get("splits") or []:
        if p.get("contract"):
            add(p["contract"])
    purpose = " ".join(str(b.get("purpose") or "").split())
    for p in find_pairs(purpose, b.get("iban")):
        add(p["contract"])
    for m in _LABELED.finditer(purpose):
        nr = m.group("nr").rstrip(".,;:-/")
        if _digits(nr) >= MIN_DIGITS - 1 and not _IBAN_LIKE.match(nr) and _label_before(purpose, m.start("nr")) not in _NOT_CONTRACT:
            add(nr)
    if items:
        text = compact(purpose)
        for iid in [b.get("item")] if b.get("item") else []:
            nr = ((items.get(iid) or {}).get("extra") or {}).get("Vertragsnummer")
            if nr and len(compact(nr)) >= MIN_DIGITS and compact(nr) in text:
                add(str(nr))
    return list(seen.values())


def item_for_contract(nr: str, items: dict[str, dict[str, Any]], negative: bool) -> str | None:
    """Fixposten zu einer Vertragsnummer: Vergleich der Ziffern und Buchstaben; nur aktive Posten der passenden Richtung und nur bei
    genau einem Treffer (sonst None)."""
    key = compact(nr)
    if len(key) < MIN_DIGITS:
        return None
    hits = []
    for iid, it in items.items():
        if it.get("archived") or (it.get("direction") == "income") == negative:
            continue
        mine = compact((it.get("extra") or {}).get("Vertragsnummer"))
        if len(mine) >= MIN_DIGITS and (mine == key or mine in key or key in mine):
            hits.append(iid)
    return hits[0] if len(hits) == 1 else None


def proposal(b: dict[str, Any], items: dict[str, dict[str, Any]], categories: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Vorschlag zum Aufteilen einer Sammelabbuchung (Vorschau, nichts wird geändert); wirft ValueError mit Text, wenn keiner möglich ist.

    Je Paar ein Teil: Betrag, Vertragsnummer, Zeitraum, Fixposten (über die Vertragsnummer, sonst leer) und Kategorie (die des Postens,
    sonst die des Umsatzes, sonst leer: dann muss der Nutzer sie wählen)."""
    if b.get("splits"):
        raise ValueError("Der Umsatz ist schon aufgeteilt")
    d = detect(b)
    if d is None:
        raise ValueError("Keine Sammelabbuchung erkannt")
    if not d["ok"]:
        raise ValueError(f"Nicht aufgeteilt: Die Summe der erkannten Beträge ({d['sum']:.2f}) passt nicht zum Umsatz ({abs(d['total']):.2f})")
    parts = []
    for p in d["parts"]:
        iid = item_for_contract(p["contract"], items, p["amount"] < 0)
        cat = (items[iid].get("category") if iid else None) or b.get("category")
        if cat not in categories:
            cat = None
        parts.append({"contract": p["contract"], "period": p["period"], "amount": p["amount"], "item": iid, "item_name": (items[iid].get("name") if iid else "") or "",
                      "category": cat, "note": f"{p['contract']} {p['period']}"})
    return {"parts": parts, "total": d["total"], "n": d["n"]}
