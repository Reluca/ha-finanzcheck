"""Amazon-Bestellungen zu Kontoumsätzen zuordnen (T-159).

Zwei Quellen mit demselben internen Format:
- Export "Meine Daten anfordern" (Order History.csv, optional Refund Details.csv): je Artikel Preis, Versanddatum und Status.
- Eingefügter Text der Seite "Ihre Bestellungen" (nur Bestelldatum, Summe, Bestellnummer, Artikelnamen; keine Einzelpreise).

Interne Bestellung: {"date", "total", "src", "items": [{"title", "asin", "amount", "ship", "status"}], "refunds": [{"date", "amount"}]}.
`amount` ist der Betrag der Position in Euro (positiv, inklusive Steuer und Versandanteil) oder None, wenn er unbekannt ist.

Die Zuordnung läuft über die Bestellnummer im Buchungstext (Format 123-1234567-1234567). Reine Logik ohne Home Assistant, damit sie sich testen lässt.
"""

from __future__ import annotations

import csv
import io
import re
from collections import defaultdict
from itertools import combinations
from typing import Any

from . import bookings as bk

ORDER_RE = re.compile(r"(?<!\d)(\d{3}-\d{7}-\d{7})(?!\d)")
AMAZON_RE = re.compile(r"amazon|amzn", re.I)
MAX_SUBSET_ITEMS = 14  # darüber wird nicht mehr durchprobiert (2^14 Teilmengen reichen)

MONTHS = {
    "januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8, "september": 9,
    "oktober": 10, "november": 11, "dezember": 12,
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6, "july": 7, "october": 10, "december": 12,
}


def cents(x: Any) -> int:
    return int(round(float(x) * 100))


def _num(text: Any) -> float | None:
    """Zahl aus "11.24", "11,24" oder "1.234,56 €"; None, wenn keine Zahl dasteht."""
    s = str(text or "").strip().replace("€", "").replace("EUR", "").replace("\xa0", "").replace(" ", "")
    if not s or s.lower() in ("notavailable", "n/a"):
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def order_id_of(b: dict[str, Any]) -> str | None:
    """Amazon-Bestellnummer im Text eines Umsatzes (nur bei Gegenseite/Verwendungszweck mit Amazon), sonst None."""
    text = f"{b.get('counterparty') or ''} {b.get('purpose') or ''}"
    if not AMAZON_RE.search(text):
        return None
    m = ORDER_RE.search(text)
    return m.group(1) if m else None


# ---------- Quelle 1: Export (CSV) ----------
def _rows(text: str) -> list[dict[str, str]]:
    text = text.lstrip("﻿")
    first = text.split("\n", 1)[0]
    delim = ";" if first.count(";") > first.count(",") else ","
    return [{(k or "").strip(): (v or "") for k, v in row.items()} for row in csv.DictReader(io.StringIO(text, newline=""), delimiter=delim)]


def parse_orders_csv(text: str) -> dict[str, dict[str, Any]]:
    """Order History.csv -> Bestellungen. Wirft ValueError, wenn die erwarteten Spalten fehlen."""
    rows = _rows(text)
    if not rows:
        return {}
    need = {"Order ID", "Order Date", "Product Name", "Total Amount"}
    if not need <= set(rows[0]):
        raise ValueError("Das ist nicht die Datei „Order History.csv“ aus dem Amazon-Export (Spalten Order ID, Order Date, Product Name, Total Amount fehlen)")
    orders: dict[str, dict[str, Any]] = {}
    for r in rows:
        oid = r["Order ID"].strip()
        if not ORDER_RE.fullmatch(oid):
            continue
        o = orders.setdefault(oid, {"date": r["Order Date"][:10], "total": None, "src": "export", "items": [], "refunds": []})
        group = r.get("Department", "").strip()
        o["items"].append({"title": " ".join(r["Product Name"].split()), "asin": r.get("ASIN", "").strip(), "amount": _num(r["Total Amount"]),
                           "group": "" if group.lower() in ("", "not available") else group,
                           "ship": r.get("Ship Date", "")[:10] if re.match(r"\d{4}-", r.get("Ship Date", "")) else "",
                           "status": r.get("Order Status", "").strip()})
    for o in orders.values():
        amounts = [i["amount"] for i in o["items"] if i["status"].lower() != "cancelled"]
        o["total"] = round(sum(a for a in amounts if a is not None), 2) if amounts and all(a is not None for a in amounts) else None
    return orders


def parse_refunds_csv(text: str) -> dict[str, list[dict[str, Any]]]:
    """Refund Details.csv -> {Bestellnummer: [{"date", "amount"}]} (nur Zeilen mit Betrag)."""
    out: dict[str, list[dict[str, Any]]] = defaultdict(list)
    rows = _rows(text)
    if rows and not {"Order ID", "Refund Amount"} <= set(rows[0]):
        raise ValueError("Das ist nicht die Datei „Refund Details.csv“ aus dem Amazon-Export (Spalten Order ID und Refund Amount fehlen)")
    for r in rows:
        oid, amount = r.get("Order ID", "").strip(), _num(r.get("Refund Amount"))
        if ORDER_RE.fullmatch(oid) and amount:
            out[oid].append({"date": (r.get("Refund Date") or r.get("Creation Date") or "")[:10], "amount": round(amount, 2)})
    return dict(out)


# ---------- Quelle 2: eingefügter Text der Bestellseite ----------
def _de_date(text: str) -> str:
    m = re.search(r"(\d{1,2})\.?\s+([A-Za-zäöüÄÖÜ]+)\s+(\d{4})", text)
    if m and m.group(2).lower() in MONTHS:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", text)  # englisch: December 14, 2026
    if m and m.group(1).lower() in MONTHS:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    return ""


def parse_page_text(text: str) -> dict[str, dict[str, Any]]:
    """Text der Seite "Ihre Bestellungen" (Strg+A, Strg+C) -> Bestellungen ohne Einzelpreise. Artikel erkennt man daran, dass der Name
    zweimal direkt hintereinander steht (Bild und Link)."""
    lines = [ln.strip() for ln in text.replace("\r", "").split("\n")]
    starts = [i for i, ln in enumerate(lines) if re.fullmatch(r"(Bestellung aufgegeben|Order placed)", ln)]
    orders: dict[str, dict[str, Any]] = {}
    for n, s in enumerate(starts):
        block = lines[s: starts[n + 1] if n + 1 < len(starts) else len(lines)]
        oid = next((m.group(1) for ln in block if (m := re.search(r"(?:Bestellnr\.?|Order\s*#)\s*(\d{3}-\d{7}-\d{7})", ln))), None)
        if not oid:
            continue
        date = _de_date(block[1]) if len(block) > 1 else ""
        total = None
        for k, ln in enumerate(block):
            if ln in ("Summe", "Total") and k + 1 < len(block):
                total = _num(block[k + 1])
                break
        start = next((k for k, ln in enumerate(block) if re.match(r"Bestelldetails anzeigen|View order details", ln)), 0)
        titles: list[str] = []
        for k in range(start + 1, len(block) - 1):
            if block[k] and block[k] == block[k + 1] and len(block[k]) >= 6 and block[k] not in titles:
                titles.append(block[k])
        if titles:
            orders[oid] = {"date": date, "total": total, "src": "page", "refunds": [],
                           "items": [{"title": t, "asin": "", "amount": None, "ship": "", "status": ""} for t in titles]}
    return orders


def merge_orders(stored: dict[str, dict[str, Any]], new: dict[str, dict[str, Any]], refunds: dict[str, list[dict[str, Any]]] | None = None) -> dict[str, int]:
    """Neue Bestellungen in den Bestand übernehmen. Der Export (mit Preisen) ersetzt eine Bestellung, die nur aus eingefügtem Text stammt;
    eine eingefügte Bestellung ersetzt nie eine aus dem Export. Rückerstattungen kommen zu den Bestellungen dazu. Gibt Zähler zurück."""
    stats = {"neu": 0, "ersetzt": 0, "unveraendert": 0, "rueckerstattungen": 0}
    for oid, o in new.items():
        old = stored.get(oid)
        if old is None:
            stored[oid] = {**o, "refunds": list(o.get("refunds") or [])}
            stats["neu"] += 1
        elif o["src"] == "export" and (old["src"] != "export" or old["items"] != o["items"]):
            stored[oid] = {**o, "refunds": old.get("refunds", [])}
            stats["ersetzt"] += 1
        else:
            stats["unveraendert"] += 1
    for oid, lst in (refunds or {}).items():
        if oid in stored:
            if stored[oid].get("refunds") != lst:
                stored[oid]["refunds"] = lst
                stats["rueckerstattungen"] += len(lst)
    return stats


# ---------- Zuordnung ----------
def _subset(avail: list[int], values: dict[int, int | None], target: int, groups: list[list[int]]) -> list[int] | None:
    """Positionen, deren Beträge genau `target` Cent ergeben: zuerst ganze Lieferungen (gleiches Versanddatum), dann beliebige Teilmengen."""
    for g in groups:
        if all(i in avail for i in g) and all(values[i] is not None for i in g) and sum(values[i] for i in g) == target:  # type: ignore[misc]
            return list(g)
    priced = [i for i in avail if values[i] is not None]
    if not priced or len(priced) > MAX_SUBSET_ITEMS:
        return None
    for size in range(1, len(priced) + 1):
        hits = [c for c in combinations(priced, size) if sum(values[i] for i in c) == target]  # type: ignore[misc]
        if hits:
            return list(hits[0])
    return None


def _scale(idx: list[int], values: dict[int, int | None], target: int) -> list[int | None]:
    """Beträge der Positionen `idx` im Verhältnis ihrer Preise auf `target` Cent verteilen (Summe stimmt auf den Cent). Ohne Preise None."""
    vals = [values[i] for i in idx]
    if len(idx) == 1:
        return [target]
    if any(v is None or v <= 0 for v in vals):
        return [None] * len(idx)
    total = sum(vals)  # type: ignore[arg-type]
    parts = [int(round(target * v / total)) for v in vals]  # type: ignore[operator]
    parts[-1] += target - sum(parts)
    return parts


def _parts(order: dict[str, Any], idx: list[int], amounts: list[int | None], sign: int) -> list[dict[str, Any]]:
    out = []
    for i, a in zip(idx, amounts):
        it = order["items"][i]
        out.append({"title": it["title"], "asin": it.get("asin", ""), "group": it.get("group", ""), "amount": None if a is None else sign * a / 100})
    return out


def plan_match(bookings: dict[str, dict[str, Any]], orders: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Ordnet Bank-Umsätze mit Amazon-Bestellnummer den Artikeln zu. Schreibt nichts.

    Rückgabe: `assign` {Umsatz-ID: {"order", "date", "sure", "parts": [{"title","asin","amount"}]}}, `unknown` (Umsätze, deren Bestellung fehlt),
    `stats`. Abbuchungen (Betrag < 0) verbrauchen Positionen der Bestellung (Lieferung für Lieferung, sonst Teilmenge, sonst anteilig, "unsicher");
    Erstattungen (Betrag > 0) suchen die erstatteten Positionen unter allen der Bestellung."""
    by_order: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for bid, b in bookings.items():
        if b.get("source") == "manual" or not b.get("amount"):
            continue
        if (oid := order_id_of(b)):
            by_order[oid].append((bid, b))
    assign: dict[str, dict[str, Any]] = {}
    unknown: list[str] = []
    stats = {"umsaetze": 0, "sicher": 0, "unsicher": 0, "ohne_bestellung": 0, "ohne_preise": 0}
    for oid, bks in by_order.items():
        stats["umsaetze"] += len(bks)
        order = orders.get(oid)
        if not order:
            unknown += [bid for bid, _ in bks]
            stats["ohne_bestellung"] += len(bks)
            continue
        live = [i for i, it in enumerate(order["items"]) if (it.get("status") or "").lower() != "cancelled"]
        values = {i: (None if order["items"][i].get("amount") is None else cents(order["items"][i]["amount"])) for i in range(len(order["items"]))}
        ships: dict[str, list[int]] = defaultdict(list)
        for i in live:
            ships[order["items"][i].get("ship") or ""].append(i)
        groups = [g for k, g in sorted(ships.items()) if k]
        avail = list(live)
        for bid, b in sorted((x for x in bks if x[1]["amount"] < 0), key=lambda x: x[1].get("date") or ""):
            target = cents(-b["amount"])
            pick = _subset(avail, values, target, groups)
            sure = pick is not None
            if pick is None:  # Betrag passt zu keiner Teilmenge (Gutschein, Rabatt, Versand): restliche Positionen anteilig
                pick = list(avail) if avail else list(live)
            if sure and all(values[i] is not None for i in pick):
                amounts: list[int | None] = [values[i] for i in pick]
            else:
                amounts = _scale(pick, values, target)
            if not sure and order.get("total") is not None and cents(order["total"]) == target:
                sure = True  # Summe der Bestellung gleich dem Umsatz (z. B. eingefügte Seite ohne Einzelpreise)
            avail = [i for i in avail if i not in pick]
            assign[bid] = {"order": oid, "date": order.get("date", ""), "sure": sure, "parts": _parts(order, pick, amounts, -1)}
            stats["sicher" if sure else "unsicher"] += 1
            if any(a is None for a in amounts):
                stats["ohne_preise"] += 1
        for bid, b in (x for x in bks if x[1]["amount"] > 0):
            target = cents(b["amount"])
            pick = _subset(live, values, target, groups)
            sure = pick is not None
            if pick is None:
                pick = list(live)
            amounts = [values[i] for i in pick] if sure and all(values[i] is not None for i in pick) else _scale(pick, values, target)
            assign[bid] = {"order": oid, "date": order.get("date", ""), "sure": sure, "parts": _parts(order, pick, amounts, 1)}
            stats["sicher" if sure else "unsicher"] += 1
    return {"assign": assign, "unknown": unknown, "stats": stats}


def apply_match(
    bookings: dict[str, dict[str, Any]],
    assign: dict[str, dict[str, Any]],
    items: dict[str, dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    user_rules: dict[str, dict[str, Any]],
    get_category: Any,
) -> dict[str, int]:
    """Ergebnis von plan_match in die Umsätze schreiben: Feld `amazon` (Bestellung, Artikel), danach Kategorie nach den Regeln mit
    "Suchen in" Amazon-Artikel. Mischen sich Kategorien und sind alle Beträge bekannt, wird der Umsatz aufgeteilt (Teile mit `auto: amazon`).
    Vom Nutzer gesperrte Umsätze (locked) und eigene Aufteilungen bleiben unverändert (nur das Feld `amazon` wird ergänzt)."""
    stats = {"zugeordnet": 0, "kategorie_geaendert": 0, "aufgeteilt": 0, "gesperrt": 0}
    for bid, a in assign.items():
        b = bookings[bid]
        was_auto = bool(b.get("splits")) and all(p.get("auto") == "amazon" for p in b["splits"])
        b["amazon"] = {"order": a["order"], "date": a["date"], "sure": a["sure"], "parts": a["parts"]}
        stats["zugeordnet"] += 1
        if (b.get("splits") or b.get("locked")) and not was_auto:
            stats["gesperrt"] += 1
            continue
        if b.get("kind") == "transfer":
            continue
        parts = a["parts"]
        cats = [bk.amazon_part_category(user_rules, p["title"], p["amount"] if p["amount"] is not None else b["amount"], p.get("group", "")) for p in parts]
        if len(parts) > 1 and all(p["amount"] is not None for p in parts) and all(cats) and len(set(cats)) > 1 and not b.get("item"):
            grouped: dict[str, dict[str, Any]] = {}
            for p, c in zip(parts, cats):
                g = grouped.setdefault(c, {"cents": 0, "titles": []})
                g["cents"] += cents(p["amount"])
                g["titles"].append(p["title"])
            if sum(g["cents"] for g in grouped.values()) == cents(b["amount"]) and all(g["cents"] != 0 for g in grouped.values()) and len(grouped) <= bk.MAX_SPLITS:
                b["splits"] = [{"id": f"s{n}", "amount": g["cents"] / 100, "category": c, "note": "; ".join(g["titles"])[:120], "auto": "amazon"}
                               for n, (c, g) in enumerate(grouped.items(), 1)]
                b.update(category=None, item=None, locked=True, rule="Amazon aufgeteilt")
                stats["aufgeteilt"] += 1
                continue
        if was_auto:
            b.pop("splits", None)
            b.update(category=None, locked=False, rule=None)
        before = b.get("category")
        bk.reclassify({bid: b}, items, accounts, user_rules, get_category)
        if b.get("category") != before:
            stats["kategorie_geaendert"] += 1
    return stats


# ---------- T-162: Warengruppen und gelernte Regeln ----------
GROUP_HINTS = {  # Amazon-Warengruppe -> Namensteile möglicher Kategorien (deutsch und englisch), nur als Vorschlag
    "Electronics": ("elektronik", "technik", "electronics", "smart"), "Personal Computers": ("elektronik", "technik", "computer", "electronics"),
    "Wireless Phone Accessory": ("elektronik", "technik", "electronics"), "Camera": ("elektronik", "technik", "foto", "electronics"),
    "Kitchen": ("küche", "kueche", "haushalt", "kitchen", "household"), "Home": ("haushalt", "wohnen", "household", "home"),
    "Health and Beauty": ("gesundheit", "drogerie", "pflege", "health", "beauty"), "Grocery": ("lebensmittel", "grocer", "food"),
    "Tools & Home Improvement": ("haus", "bau", "werkzeug", "garten", "home", "tools"), "Tools & Hardware": ("werkzeug", "haus", "bau", "tools"),
    "Werkzeug": ("werkzeug", "haus", "bau", "tools"), "Lawn & Patio": ("garten", "garden"),
    "Apparel": ("kleidung", "bekleidung", "clothing"), "Sports Apparel": ("kleidung", "sport", "clothing"), "Shoes": ("kleidung", "schuh", "clothing"),
    "Sports": ("sport",), "Toy": ("spielzeug", "kinder", "toy"), "Game": ("spiel", "freizeit", "game"), "Video Game": ("spiel", "freizeit", "game"),
    "Office Product": ("büro", "buero", "office"), "Automotive": ("auto", "kfz", "car"),
    "Taschenbuch": ("buch", "bücher", "medien", "book"), "Gebundene Ausgabe": ("buch", "bücher", "medien", "book"), "Perfect Paperback": ("buch", "bücher", "medien", "book"),
    "Hardcover": ("buch", "bücher", "medien", "book"), "Unbekannter Einband": ("buch", "bücher", "medien", "book"),
}


def suggest_group_category(group: str, categories: dict[str, dict[str, Any]]) -> str:
    """Kennung der Kategorie, die zu einer Amazon-Warengruppe am besten passt (Namensteil, nur Ausgabekategorien), sonst ""."""
    for hint in GROUP_HINTS.get(group, ()):
        for cid, c in categories.items():
            if not c.get("archived") and c.get("direction", "expense") == "expense" and hint in bk.fold(c.get("name", "")):
                return cid
    return ""


def group_overview(orders: dict[str, dict[str, Any]], bookings: dict[str, dict[str, Any]], mapping: dict[str, str], categories: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Warengruppen der gespeicherten Bestellungen: Anzahl Artikel, Umsätze mit Artikeln der Gruppe, gewählte Kategorie und Vorschlag."""
    items: dict[str, int] = defaultdict(int)
    titles: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for o in orders.values():
        for it in o.get("items", []):
            if it.get("group") and (it.get("status") or "").lower() != "cancelled":
                items[it["group"]] += 1
                if it.get("title"):
                    titles[it["group"]][it["title"]] += 1
    umsaetze: dict[str, int] = defaultdict(int)
    for b in bookings.values():
        for g in {p.get("group") for p in (b.get("amazon") or {}).get("parts", []) if p.get("group")}:
            umsaetze[g] += 1
    out = [{"gruppe": g, "artikel": n, "umsaetze": umsaetze.get(g, 0), "kategorie": mapping.get(g, ""), "vorschlag": suggest_group_category(g, categories),
            "beispiele": [t[:90] for t, _ in sorted(titles[g].items(), key=lambda kv: (-kv[1], kv[0]))[:12]], "weitere": max(0, len(titles[g]) - 12)}
           for g, n in items.items()]
    out.sort(key=lambda x: (-x["umsaetze"], -x["artikel"], x["gruppe"]))
    return out


STOP_WORDS = frozenset(
    "schwarz weiss weiß black white blau rot grün gruen grau silber gold gelb orange rosa lila braun beige transparent stück stueck set pack packung kompatibel premium original "
    "größe groesse passend geeignet ideal neue neuen neues herren damen kinder erwachsene mit ohne für fuer und oder von aus der die das den dem ein eine einen extra super "
    "wasserdicht edelstahl smart wireless bluetooth universal professional hochwertig robust leicht lange kurze mini maxi plus pro compatible with and for the pcs piece pieces".split())


def _words(title: str) -> set[str]:
    return {w for w in bk.fold(title).split() if len(w) >= 4 and w.isalpha() and w not in STOP_WORDS}


def learn_suggestions(bookings: dict[str, dict[str, Any]], rules: dict[str, dict[str, Any]], threshold: int = 3, min_share: float = 0.8,
                      limit: int = 40) -> list[dict[str, Any]]:
    """Regelvorschläge für Amazon-Artikel aus den bisherigen Zuordnungen des Nutzers (T-162, lokal gezählt, ohne KI).

    Lernen aus Umsätzen mit genau einem Artikel, die der Nutzer von Hand oder mit einer eigenen Regel einer Kategorie zugeordnet hat. Ein Wort
    (Teil des Artikelnamens) wird vorgeschlagen, wenn es in mindestens `threshold` solchen Umsätzen vorkommt und `min_share` davon dieselbe Kategorie
    haben, und es noch andere Umsätze mit diesem Wort gibt, die anders zugeordnet sind (`offen`). Eine gleiche aktive Amazon-Regel unterdrückt den Vorschlag."""
    train = []
    for b in bookings.values():
        parts = (b.get("amazon") or {}).get("parts") or []
        if len(parts) != 1 or b.get("splits") or b.get("kind") == "transfer" or not b.get("category"):
            continue
        if b.get("locked") or str(b.get("rule") or "").startswith("Regel "):
            train.append((bk.fold(parts[0].get("title", "")), b["category"]))
    candidates: set[str] = set()
    for title, _ in train:
        candidates |= _words(title)
    existing = {(w, r.get("category")) for r in rules.values() if not r.get("archived") and r.get("pattern_in") == "amazon" for w in (bk.fold(x) for x in (r.get("pattern") or "").split("|"))}
    out = []
    for w in sorted(candidates):
        hit: dict[str, int] = defaultdict(int)
        for title, cat in train:
            if w in title:
                hit[cat] += 1
        if not hit:
            continue
        cat, n = max(hit.items(), key=lambda kv: kv[1])
        total = sum(hit.values())
        if n < threshold or n / total < min_share or (w, cat) in existing:
            continue
        others = [b for b in bookings.values() if (b.get("amazon") or {}).get("parts") and not b.get("locked") and b.get("category") != cat and not b.get("splits")
                  and w in bk.fold(" ".join(p.get("title", "") for p in b["amazon"]["parts"]))]
        if not others:
            continue
        out.append({"pattern": w, "category": cat, "treffer": n, "gesamt": total, "offen": len(others),
                    "beispiele": [(b["amazon"]["parts"][0].get("title") or "")[:60] for b in others[:3]]})
    out.sort(key=lambda x: (-x["offen"], -x["treffer"], x["pattern"]))
    return out[:limit]
