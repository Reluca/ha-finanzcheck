"""Steuerjahr (T-115, T-116): steuerrelevante Ausgaben nach Steuerart markieren, je Jahr auswerten und exportieren. Reine Logik.

Ablösung des alten Feldes `tax_relevant` (T-039): ein einfaches Häkchen wird zur Steuerart "Sonstiges" (`upgrade_legacy`), es gibt nur noch dieses Konzept.

Speicher: `settings["tax"] = {"types": {id: {"name", "order"}}, "links": {"item:<id>" | "category:<id>": {"type", "share"}}}`.
Fehlt `types`, gelten die vorbelegten Steuerarten (Sprache der Installation); erst beim ersten Ändern werden sie gespeichert.

Felder am Umsatz (alle optional):
  tax_type   Steuerart von Hand gesetzt (Einzelmarkierung, hat Vorrang vor der Zuordnung)
  tax_off    True = keine Steuerart, auch wenn eine Zuordnung zutrifft
  tax_share  Anteil absetzbar in Prozent (0 bis 100) nur für diesen Umsatz, hat Vorrang vor dem Anteil der Zuordnung (T-116)
  tax_note   Beleghinweis (Freitext, keine Datei)
Vorrang der Steuerart: tax_off > tax_type > Zuordnung zum Posten > Zuordnung zur Kategorie.
Nur Ausgaben (negative Beträge, bei Aufteilung je Teil), nie Umbuchungen. Maßgeblich ist das Buchungsdatum.
Rundung: je Buchung (Teil) auf ganze Cent kaufmännisch (halbe Cent nach oben), die Summen sind die Summen der gerundeten Werte.
"""

from __future__ import annotations

import csv
import io
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from . import contracts
from .bookings import booking_shares, fold

OTHER = "other"  # Steuerart für übernommene alte Markierungen
NOTE_MAX = 200
NAME_MAX = 80

# (Kennung, Name deutsch, Name englisch, Suchbegriffe für Kandidaten-Hinweise, bereits ohne Akzente/klein)
_DEFAULTS: list[tuple[str, str, str, tuple[str, ...]]] = [
    ("health", "Kranken- und Pflegeversicherung", "Health and long-term care insurance",
     ("krankenversicherung", "krankenkasse", "pflegeversicherung", "krankenvers", "health insurance")),
    ("provision", "Sonstige Vorsorge (Haftpflicht, Berufsunfähigkeit, Risikoleben)", "Other insurance (liability, disability, term life)",
     ("haftpflicht", "berufsunfahigkeit", "risikoleben", "unfallversicherung", "liability insurance", "disability insurance")),
    ("retirement", "Altersvorsorge (Riester, Rürup/Basisrente, bAV, private Rente)", "Retirement provision (Riester, Rürup, company or private pension)",
     ("riester", "rurup", "basisrente", "altersvorsorge", "rentenversicherung", "pension plan", "pension contribution")),
    ("advice", "Steuerberatung", "Tax advice", ("steuerberat", "lohnsteuerhilfe", "tax advisor", "tax adviser")),
    ("donation", "Spenden", "Donations", ("spende", "spenden", "donation")),
    ("church", "Kirchensteuer", "Church tax", ("kirchensteuer", "kirchgeld", "church tax")),
    ("craftsman", "Handwerker und haushaltsnahe Dienstleistungen", "Tradespeople and household services",
     ("handwerk", "schornsteinfeger", "renovier", "malerbetrieb", "haushaltshilfe", "gartenpflege")),
    ("work", "Werbungskosten und Arbeitsmittel", "Work-related expenses and equipment", ("arbeitsmittel", "arbeitszimmer", "fachliteratur", "gewerkschaft", "work equipment")),
    ("training", "Fortbildung", "Further training", ("fortbildung", "weiterbildung", "lehrgang", "seminar", "training course")),
    ("support", "Unterhalt und Betreuung", "Support and childcare", ("unterhalt", "kinderbetreuung", "kindergarten", "tagesmutter", "daycare", "childcare")),
    (OTHER, "Sonstiges", "Other", ()),
]
KEYWORDS: dict[str, tuple[str, ...]] = {k: kw for k, _, _, kw in _DEFAULTS}


def default_types(language: str = "de") -> dict[str, dict[str, Any]]:
    en = str(language or "de").lower().startswith("en")
    return {k: {"name": e if en else d, "order": i} for i, (k, d, e, _) in enumerate(_DEFAULTS)}


def types_of(tax: dict[str, Any] | None, language: str = "de") -> dict[str, dict[str, Any]]:
    """Wirksame Steuerarten {id: {"name", "order"}}: gespeicherte, sonst die vorbelegten."""
    stored = (tax or {}).get("types")
    return stored if isinstance(stored, dict) and stored else default_types(language)


def links_of(tax: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    links = (tax or {}).get("links")
    return links if isinstance(links, dict) else {}


def ordered_types(tax: dict[str, Any] | None, language: str = "de") -> list[dict[str, Any]]:
    ts = types_of(tax, language)
    return [{"id": k, "name": v["name"], "order": v.get("order", 0)} for k, v in sorted(ts.items(), key=lambda kv: (kv[1].get("order", 0), kv[1]["name"].lower()))]


def clean_share(value: Any) -> float:
    """Anteil in Prozent: Zahl von 0 bis 100 (auf 2 Stellen), sonst ValueError."""
    if isinstance(value, bool):
        raise ValueError("Der Anteil muss eine Zahl von 0 bis 100 sein")
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError("Der Anteil muss eine Zahl von 0 bis 100 sein") from None
    if not 0.0 <= x <= 100.0 or x != x:
        raise ValueError("Der Anteil muss zwischen 0 und 100 Prozent liegen")
    return round(x, 2)


# ---------- Pflege der Steuerarten und Zuordnungen (verändern das übergebene `tax`) ----------
def _materialize(tax: dict[str, Any], language: str) -> dict[str, dict[str, Any]]:
    ts = tax.get("types")
    if not isinstance(ts, dict) or not ts:
        ts = tax["types"] = default_types(language)
    tax.setdefault("links", {})
    return ts


def save_type(tax: dict[str, Any], language: str, tid: str | None, name: str) -> str:
    """Legt eine Steuerart an (tid leer) oder benennt sie um. Der Name muss eindeutig sein."""
    name = " ".join(str(name or "").split())[:NAME_MAX]
    if not name:
        raise ValueError("Bitte einen Namen eingeben")
    ts = _materialize(tax, language)
    for k, v in ts.items():
        if k != tid and fold(v["name"]) == fold(name):
            raise ValueError(f"Die Steuerart „{v['name']}“ gibt es schon")
    if tid:
        if tid not in ts:
            raise KeyError(f"Steuerart {tid} unbekannt")
        ts[tid]["name"] = name
        return tid
    n = 1
    while f"t{n}" in ts:
        n += 1
    tid = f"t{n}"
    ts[tid] = {"name": name, "order": max([v.get("order", 0) for v in ts.values()] + [0]) + 1}
    return tid


def type_usage(tax: dict[str, Any] | None, bookings: dict[str, dict[str, Any]], tid: str) -> dict[str, int]:
    return {"links": sum(1 for v in links_of(tax).values() if v.get("type") == tid), "bookings": sum(1 for b in bookings.values() if b.get("tax_type") == tid)}


def delete_type(tax: dict[str, Any], language: str, tid: str, bookings: dict[str, dict[str, Any]]) -> None:
    ts = _materialize(tax, language)
    if tid not in ts:
        raise KeyError(f"Steuerart {tid} unbekannt")
    use = type_usage(tax, bookings, tid)
    if use["links"] or use["bookings"]:
        raise ValueError(f"Die Steuerart wird noch verwendet ({use['links']} Zuordnungen, {use['bookings']} markierte Umsätze). Zuerst die Zuordnungen und Markierungen lösen.")
    del ts[tid]


def set_link(tax: dict[str, Any], language: str, kind: str, target: str, tid: str | None, share: Any = 100.0) -> None:
    """Ordnet einen Posten (kind "item") oder eine Kategorie (kind "category") einer Steuerart zu; tid leer = Zuordnung entfernen."""
    if kind not in ("item", "category") or not target:
        raise ValueError("Zuordnung braucht einen Posten oder eine Kategorie")
    ts = _materialize(tax, language)
    key = f"{kind}:{target}"
    if not tid:
        tax["links"].pop(key, None)
        return
    if tid not in ts:
        raise KeyError(f"Steuerart {tid} unbekannt")
    tax["links"][key] = {"type": tid, "share": clean_share(100.0 if share is None else share)}


def move_category_link(tax: dict[str, Any] | None, source: str, target: str) -> None:
    """Beim Zusammenführen von Kategorien: die Zuordnung der Quelle geht auf das Ziel über, wenn das Ziel keine hat."""
    links = links_of(tax)
    moved = links.pop(f"category:{source}", None)
    if moved is not None and f"category:{target}" not in links:
        links[f"category:{target}"] = moved


def upgrade_legacy(bookings: dict[str, dict[str, Any]], tax: dict[str, Any], language: str) -> int:
    """Alte Markierung `tax_relevant` (T-039) wird zur Steuerart "Sonstiges" (Feld tax_type), das alte Feld verschwindet. Gibt die Zahl der übernommenen Umsätze zurück."""
    n = 0
    for b in bookings.values():
        if "tax_relevant" in b:
            if b.pop("tax_relevant"):
                if not b.get("tax_type") and not b.get("tax_off"):
                    ts = _materialize(tax, language)
                    ts.setdefault(OTHER, {"name": default_types(language)[OTHER]["name"], "order": max([v.get("order", 0) for v in ts.values()] + [0]) + 1})
                    b["tax_type"] = OTHER
                n += 1
    return n


# ---------- Wirksame Steuerart ----------
def effective(b: dict[str, Any], category: str | None, types: dict[str, Any], links: dict[str, Any], item: str | None = None) -> tuple[str, float, str] | None:
    """(Steuerart, Anteil in %, Herkunft "manual" | "item" | "category") für einen Umsatz bzw. Teil mit Kategorie `category`, sonst None.
    `item`: Fixposten des Teils einer Aufteilung (T-142); ohne Angabe gilt der Posten des Umsatzes."""
    item = item or b.get("item")
    if b.get("tax_off"):
        return None
    link_share = None
    tid, src = b.get("tax_type"), "manual"
    if tid not in types:
        tid = None
        for src, key in (("item", f"item:{item}" if item else None), ("category", f"category:{category}" if category else None)):
            lk = links.get(key) if key else None
            if lk and lk.get("type") in types:
                tid, link_share = lk["type"], lk.get("share", 100.0)
                break
    if tid is None:
        return None
    own = b.get("tax_share")
    share = float(own) if own is not None else float(link_share if link_share is not None else 100.0)
    return tid, share, src


def booking_effective(b: dict[str, Any], tax: dict[str, Any] | None, language: str = "de") -> dict[str, Any] | None:
    """Für die Anzeige am Umsatz: erste wirksame Steuerart über alle Teile (nur Ausgaben, keine Umbuchung)."""
    if b.get("kind") == "transfer":
        return None
    types, links = types_of(tax, language), links_of(tax)
    for sh in booking_shares(b):
        if sh["amount"] < 0:
            e = effective(b, sh.get("category"), types, links, sh.get("item"))
            if e:
                return {"type": e[0], "share": e[1], "source": e[2]}
    return None


def _cents(x: float) -> int:
    return int((Decimal(str(x)) * 100).quantize(Decimal(1), ROUND_HALF_UP))


def deductible_cents(gross_cents: int, share: float) -> int:
    """Absetzbarer Betrag in Cent: Brutto mal Anteil, kaufmännisch auf ganze Cent gerundet."""
    return int((Decimal(gross_cents) * Decimal(str(share)) / 100).quantize(Decimal(1), ROUND_HALF_UP))


def _entries(bookings: dict[str, dict[str, Any]], categories: dict[str, Any], items: dict[str, Any], accounts: dict[str, Any], tax: dict[str, Any] | None,
             year: int, language: str) -> list[dict[str, Any]]:
    types, links = types_of(tax, language), links_of(tax)
    out = []
    for bid, b in bookings.items():
        if b.get("kind") == "transfer" or str(b.get("date") or "")[:4] != str(year):
            continue
        for n, sh in enumerate(booking_shares(b)):
            if sh["amount"] >= 0:
                continue
            e = effective(b, sh.get("category"), types, links, sh.get("item"))
            if not e:
                continue
            gross = _cents(-sh["amount"])
            ded = deductible_cents(gross, e[1])
            out.append({"booking": bid, "part": n if b.get("splits") else None, "date": b["date"][:10], "type": e[0], "source": e[2], "share": e[1],
                        "share_own": b.get("tax_share") is not None, "gross_cents": gross, "deductible_cents": ded,
                        "counterparty": b.get("counterparty") or "", "purpose": b.get("purpose") or "", "note": b.get("tax_note") or "",
                        "category": (categories.get(sh.get("category") or "") or {}).get("name", ""), "category_id": sh.get("category") or "",
                        "item": (items.get(sh.get("item") or "") or {}).get("name", ""), "item_id": sh.get("item") or "",
                        "contract": (sh.get("contract") or "") if b.get("splits") else "; ".join(contracts.numbers(b, items)),
                        "account": (accounts.get(b.get("own_account") or "") or {}).get("name", "")})
    out.sort(key=lambda x: (x["date"], x["booking"], x["part"] or 0))
    return out


def _group_key(e: dict[str, Any]) -> tuple[str, str, str]:
    """Gruppe für den Vorjahresvergleich: Posten, sonst Kategorie bei Zuordnung über die Kategorie, sonst Gegenseite."""
    if e["item_id"]:
        return e["type"], "item", e["item_id"]
    if e["source"] == "category" and e["category_id"]:
        return e["type"], "category", e["category_id"]
    return e["type"], "name", fold(e["counterparty"])


def _group_label(e: dict[str, Any]) -> str:
    return e["item"] or (e["category"] if e["source"] == "category" else "") or e["counterparty"]


def _candidates(bookings: dict[str, dict[str, Any]], categories: dict[str, Any], items: dict[str, Any], tax: dict[str, Any] | None, year: int, language: str, limit: int = 100
                ) -> tuple[list[dict[str, Any]], int]:
    """Ausgaben des Jahres ohne Steuerart, deren Text nach einer Steuerart aussieht (Hinweis, keine Markierung). Von Hand entfernte (tax_off) werden nicht vorgeschlagen."""
    types, links = types_of(tax, language), links_of(tax)
    found = []
    for bid, b in bookings.items():
        if b.get("kind") == "transfer" or str(b.get("date") or "")[:4] != str(year) or b.get("tax_off"):
            continue
        for sh in booking_shares(b):
            if sh["amount"] >= 0 or effective(b, sh.get("category"), types, links, sh.get("item")):
                continue
            text = " " + fold(" ".join([b.get("counterparty") or "", b.get("purpose") or "", (categories.get(sh.get("category") or "") or {}).get("name", ""),
                                        (items.get(sh.get("item") or "") or {}).get("name", "")])) + " "
            hit = next((tid for tid in types if any(k in text for k in KEYWORDS.get(tid, ()))), None)
            if hit:
                found.append({"booking": bid, "date": b["date"][:10], "counterparty": b.get("counterparty") or "", "purpose": b.get("purpose") or "", "gross": -sh["amount"], "suggest": hit})
                break
    found.sort(key=lambda x: (x["date"], x["booking"]))
    return found[:limit], len(found)


def report(bookings: dict[str, dict[str, Any]], categories: dict[str, Any], items: dict[str, Any], accounts: dict[str, Any], tax: dict[str, Any] | None,
           year: int, language: str = "de") -> dict[str, Any]:
    """Auswertung eines Jahres: je Steuerart Einzelbuchungen und Summen (Brutto, absetzbar), Gesamtsumme, Hinweise (Kandidaten, Posten ohne Zahlung im Jahr)."""
    types = types_of(tax, language)
    entries = _entries(bookings, categories, items, accounts, tax, year, language)
    groups: dict[str, dict[str, Any]] = {}
    for e in entries:
        g = groups.setdefault(e["type"], {"id": e["type"], "name": types[e["type"]]["name"], "order": types[e["type"]].get("order", 0), "gross_cents": 0, "deductible_cents": 0, "entries": []})
        g["gross_cents"] += e["gross_cents"]
        g["deductible_cents"] += e["deductible_cents"]
        g["entries"].append(e)
    glist = sorted(groups.values(), key=lambda g: (g["order"], g["name"].lower()))
    for g in glist:
        g["count"] = len(g["entries"])
        g["gross"], g["deductible"] = g["gross_cents"] / 100, g["deductible_cents"] / 100
        g["share"] = round(g["deductible_cents"] / g["gross_cents"] * 100, 2) if g["gross_cents"] else None
        for e in g["entries"]:
            e["gross"], e["deductible"] = e["gross_cents"] / 100, e["deductible_cents"] / 100
    gross_c, ded_c = sum(g["gross_cents"] for g in glist), sum(g["deductible_cents"] for g in glist)
    # Hinweis: Posten/Quellen, die im Vorjahr gezahlt wurden und im gewählten Jahr keine Buchung haben
    now = {_group_key(e) for e in entries}
    prev: dict[tuple[str, str, str], dict[str, Any]] = {}
    for e in _entries(bookings, categories, items, accounts, tax, year - 1, language):
        k = _group_key(e)
        if k not in now:
            p = prev.setdefault(k, {"type": e["type"], "type_name": types[e["type"]]["name"], "name": _group_label(e), "last_date": e["date"], "gross_cents": 0})
            p["last_date"] = max(p["last_date"], e["date"])
            p["gross_cents"] += e["gross_cents"]
    missing = sorted(({**p, "gross": p["gross_cents"] / 100} for p in prev.values()), key=lambda p: (p["type_name"].lower(), p["name"].lower()))
    cands, cand_n = _candidates(bookings, categories, items, tax, year, language)
    return {"year": year, "types": glist, "count": len(entries), "gross": gross_c / 100, "deductible": ded_c / 100, "gross_cents": gross_c, "deductible_cents": ded_c,
            "candidates": cands, "candidates_total": cand_n, "missing": missing}


def summary(bookings: dict[str, dict[str, Any]], tax: dict[str, Any] | None, year: int, language: str = "de") -> dict[str, Any]:
    """Kurzfassung für die Jahresanalyse: Anzahl markierter Ausgaben, Brutto und absetzbar."""
    es = _entries(bookings, {}, {}, {}, tax, year, language)
    return {"count": len(es), "gross": sum(e["gross_cents"] for e in es) / 100, "deductible": sum(e["deductible_cents"] for e in es) / 100}


def setup(tax: dict[str, Any] | None, categories: dict[str, Any], items: dict[str, Any], language: str = "de") -> dict[str, Any]:
    """Steuerarten und Zuordnungen für das Panel (Zuordnungen zu gelöschten Posten oder Kategorien werden nicht gezeigt)."""
    types = types_of(tax, language)
    links = []
    for key, lk in links_of(tax).items():
        kind, _, target = key.partition(":")
        src = items if kind == "item" else categories
        if target in src and lk.get("type") in types:
            links.append({"kind": kind, "target": target, "name": src[target].get("name", ""), "type": lk["type"], "share": lk.get("share", 100.0)})
    links.sort(key=lambda x: (x["kind"], x["name"].lower()))
    return {"types": ordered_types(tax, language), "links": links}


# ---------- CSV ----------
CSV_HEADERS = {
    "de": ["Steuerart", "Jahr", "Datum", "Konto", "Gegenseite", "Verwendungszweck", "Kategorie", "Posten", "Brutto", "Anteil_Prozent", "Absetzbar", "Beleghinweis", "Herkunft", "Vertragsnummer"],
    "en": ["tax_type", "year", "date", "account", "counterparty", "purpose", "category", "item", "gross", "share_percent", "deductible", "receipt_note", "source", "contract_number"],
}
SOURCES = {"de": {"manual": "Einzelmarkierung", "item": "Posten", "category": "Kategorie"}, "en": {"manual": "single mark", "item": "item", "category": "category"}}


def _safe(text: str) -> str:
    """Schutz vor Formeln in Tabellenprogrammen: Text, der mit = + @ beginnt, bekommt ein Hochkomma davor."""
    return "'" + text if text[:1] in ("=", "+", "@", chr(9), chr(13)) else text


def _fmt(cents: int) -> str:
    return f"{cents / 100:.2f}"


def tax_csv(rep: dict[str, Any], language: str = "de") -> str:
    """CSV (Semikolon, Dezimalpunkt, Datum JJJJ-MM-TT): eine Zeile je Buchung (bei Aufteilung je Teil), gleiche Zahlen wie die Auswertung. Nur Ausgaben."""
    lang = "en" if str(language).lower().startswith("en") else "de"
    out = io.StringIO(newline="")
    w = csv.writer(out, delimiter=";", lineterminator="\r\n")
    w.writerow(CSV_HEADERS[lang])
    for g in rep["types"]:
        for e in g["entries"]:
            w.writerow([_safe(g["name"]), rep["year"], e["date"], _safe(e["account"]), _safe(e["counterparty"]), _safe(e["purpose"]), _safe(e["category"]), _safe(e["item"]),
                        _fmt(e["gross_cents"]), f"{e['share']:g}", _fmt(e["deductible_cents"]), _safe(e["note"]), SOURCES[lang][e["source"]], _safe(e.get("contract") or "")])
    return out.getvalue()
