"""Kontoumsätze: Zuordnung, Regeln, Import-Abgleich, Umbuchungen, Auswertung. Ohne Home-Assistant-Abhängigkeit.

Umsatz ("booking"):
  {"date", "valuta", "amount" (negativ = Ausgabe), "type", "counterparty", "purpose", "iban",
   "source": "bank" | "manual", "key", "category" (Kategorie-ID oder None), "item" (Posten-ID oder None),
   "kind": "normal" | "transfer", "account" (Konto-ID bei Umbuchung), "locked" (vom Nutzer gesetzt, Regeln
   überschreiben es nicht), "posted" (Umbuchung auf den Kontostand verbucht), "note", "rule"}

Annahme (mit dem Nutzer abgestimmt): Auf dem Hauptkonto laufen alle Einnahmen und alle Ausgaben. Was nicht zu einem
Fixposten oder einer Umbuchung gehört, ist eine laufende (variable) Ausgabe.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Callable

from . import rhythm

# Kategorien für Umsätze: Name -> (Richtung, Symbol). Fehlende werden beim Import angelegt (gleichnamige werden verwendet).
CATEGORIES: dict[str, tuple[str, str]] = {
    "Lebensmittel": ("expense", "mdi:cart"),
    "Drogerie": ("expense", "mdi:lotion-plus"),
    "Baumarkt und Garten": ("expense", "mdi:hammer-wrench"),
    "Online-Shopping": ("expense", "mdi:package-variant"),
    "Gesundheit": ("expense", "mdi:medical-bag"),
    "Mobilität": ("expense", "mdi:car"),
    "Restaurant und Freizeit": ("expense", "mdi:silverware-fork-knife"),
    "Post und Versand": ("expense", "mdi:mailbox"),
    "Bargeld": ("expense", "mdi:cash"),
    "Bankgebühren": ("expense", "mdi:bank"),
    "Steuern und Abgaben": ("expense", "mdi:city"),
    "Körperpflege": ("expense", "mdi:face-woman-shimmer"),
    "Kleidung und Haushalt": ("expense", "mdi:hanger"),
    "Private Überweisungen": ("expense", "mdi:account-arrow-right"),
    "Miete": ("expense", "mdi:home-city"),
    "Nebenkosten": ("expense", "mdi:home-lightning-bolt"),
    "Versicherungen": ("expense", "mdi:shield-check"),
    "Energie": ("expense", "mdi:flash"),
    "Kommunikation und Abos": ("expense", "mdi:wifi"),
    "Mitgliedschaften und Beiträge": ("expense", "mdi:card-account-details"),
    "Sparen": ("saving", "mdi:cash-multiple"),
    "Sonstige Ausgaben": ("expense", "mdi:dots-horizontal"),
    "Gehalt": ("income", "mdi:cash-plus"),
    "Kindergeld": ("income", "mdi:baby-face-outline"),
    "Erstattungen": ("income", "mdi:cash-refund"),
    "Bareinzahlung": ("income", "mdi:cash-plus"),
    "Sonstige Einnahmen": ("income", "mdi:dots-horizontal"),
}

# Englische Namen der Starter-Kategorien. Intern gelten die deutschen Namen (Regeln verweisen darauf); wer Englisch nutzt, bekommt die
# englischen Namen angelegt, und beide Schreibweisen finden dieselbe Kategorie (category_alias_keys).
CATEGORY_EN: dict[str, str] = {
    "Lebensmittel": "Groceries", "Drogerie": "Drugstore", "Baumarkt und Garten": "Home improvement and garden",
    "Online-Shopping": "Online shopping", "Gesundheit": "Health", "Mobilität": "Transport", "Restaurant und Freizeit": "Restaurants and leisure",
    "Post und Versand": "Postage and shipping", "Bargeld": "Cash withdrawals", "Bankgebühren": "Bank fees", "Steuern und Abgaben": "Taxes and fees",
    "Körperpflege": "Personal care", "Kleidung und Haushalt": "Clothing and household", "Private Überweisungen": "Private transfers",
    "Miete": "Rent", "Nebenkosten": "Utilities and service charges", "Versicherungen": "Insurance", "Energie": "Energy", "Kommunikation und Abos": "Communication and subscriptions",
    "Mitgliedschaften und Beiträge": "Memberships and dues", "Sparen": "Savings", "Sonstige Ausgaben": "Other expenses", "Gehalt": "Salary",
    "Kindergeld": "Child benefit", "Erstattungen": "Refunds", "Bareinzahlung": "Cash deposits", "Sonstige Einnahmen": "Other income",
}


def is_english(language: str | None) -> bool:
    """Alles außer Deutsch (Standard) wird englisch behandelt."""
    return bool(language) and not str(language).lower().startswith("de")


def canonical_category(name: str) -> str | None:
    """Deutscher Grundname einer Starter-Kategorie (auch bei englischer Schreibweise), sonst None."""
    key = fold(name)
    for de, en in CATEGORY_EN.items():
        if key in (fold(de), fold(en)):
            return de
    return None


def category_alias_keys(name: str) -> set[str]:
    """Gefaltete Namen, die dieselbe Kategorie meinen (deutsch und englisch bei Starter-Kategorien)."""
    de = canonical_category(name)
    return {fold(name), *( {fold(de), fold(CATEGORY_EN[de])} if de else set())}


def category_label(name: str, language: str | None) -> str:
    """Name, unter dem die Kategorie angelegt wird: englisch für englische Installationen, sonst der deutsche Grundname."""
    de = canonical_category(name)
    return CATEGORY_EN[de] if de and is_english(language) else (de or name)


# Standardregeln (erste Übereinstimmung gewinnt). Muster gelten für den "gefalteten" Text (klein, ohne Umlaute/Sonderzeichen).
# "type" prüft die Vorgangsart, "sign" nur Ausgaben ("out") oder Einnahmen ("in"). Händler stehen bei PayPal & Co. im Zweck.
DEFAULT_RULES: list[dict[str, str]] = [
    {"type": r"^auszahlung", "category": "Bargeld"},
    {"type": r"^einzahlung", "category": "Bareinzahlung"},
    {"type": r"^abschluss", "category": "Bankgebuhren"},
    {"type": r"^lohn gehalt", "category": "Gehalt"},
    {"pattern": r"\bmiete\b|kaltmiete|warmmiete|wohnungsmiete|mietzahlung|\bmietvertrag", "category": "Miete", "sign": "out"},  # T-061
    {"pattern": r"nebenkosten|betriebskosten|\bhausgeld\b|\bwohngeld\b|heizkosten", "category": "Nebenkosten", "sign": "out"},  # T-061
    {"pattern": r"familienkasse", "category": "Kindergeld", "sign": "in"},
    {"pattern": r"erstattung|krankenversicherung|krankenkasse|kirchensteueramt", "category": "Erstattungen", "sign": "in"},
    {"pattern": r"edeka|e center|aldi|lidl|rewe|norma|netto|penny|backerei|metzger|dorfladen|kaufland|tegut|biomarkt|denn s", "category": "Lebensmittel", "sign": "out"},
    {"pattern": r"rossmann|\bdm\b|drogerie|mueller drogerie", "category": "Drogerie", "sign": "out"},
    {"pattern": r"hornbach|\bobi\b|bauhaus|toom|dehner|gartenwelt|gartencenter|ikea|baumarkt", "category": "Baumarkt und Garten", "sign": "out"},
    {"pattern": r"apotheke|\barzt\b|\bdr\b|optik|krankenhaus|zahnarzt|diagnostik|physio|praxis", "category": "Gesundheit", "sign": "out"},
    {"pattern": r"tankstelle|\baral\b|\besso\b|\bshell\b|db fernverkehr|deutsche bahn|parkhaus|parkgebuhr", "category": "Mobilitat", "sign": "out"},
    {"pattern": r"restaurant|pizz|imbiss|\bcafe\b|kino|bistro|gaststatte|eiscafe|fischerei|mcdonald|burger|doner|sushi", "category": "Restaurant und Freizeit", "sign": "out"},
    {"pattern": r"deutsche post|\bdhl\b|hermes|\bdpd\b", "category": "Post und Versand", "sign": "out"},
    {"pattern": r"finanzamt|burgeramt|zweckverband|entwasserung|entwaesserung|bundeskasse|polizei|verkehrsuberwachung|bussgeld", "category": "Steuern und Abgaben", "sign": "out"},
    {"pattern": r"stadtwerke", "category": "Energie", "sign": "out"},
    {"pattern": r"telefonica|\bo2\b|m net|telekom|vodafone|netflix|spotify", "category": "Kommunikation und Abos", "sign": "out"},
    {"pattern": r"versicherung|barmer|barmenia|generali|\badac\b|gothaer|r v allgemeine|\bhuk\b|allianz", "category": "Versicherungen", "sign": "out"},
    {"pattern": r"union investment|gewinnspar", "category": "Sparen", "sign": "out"},
    {"pattern": r"friseur|kosmetik|beauty|fusspflege|haarstudio", "category": "Körperpflege", "sign": "out"},
    {"pattern": r"\bh m\b|moebel|jysk|blumen|blute|schuh|kleidung|\bmode\b|bucher|buch", "category": "Kleidung und Haushalt", "sign": "out"},
    {"pattern": r"verband|sportgemeinschaft|\bverein\b", "category": "Mitgliedschaften und Beiträge", "sign": "out"},
    {"pattern": r"amazon|ebay|zalando|\botto\b|temu", "category": "Online-Shopping", "sign": "out"},
    {"pattern": r"paypal|adyen|nexi|sumup|payone|klarna", "category": "Online-Shopping", "sign": "out"},
]

# Die eingebauten Standardregeln (deutsche Händler und Vorgangsarten) lassen sich abschalten (Einstellung "default_rules").
DEFAULT_RULES_ENABLED = True


def set_default_rules_enabled(enabled: bool) -> None:
    global DEFAULT_RULES_ENABLED
    DEFAULT_RULES_ENABLED = bool(enabled)


GENERIC_WORDS = {
    "gmbh", "versicherung", "versicherungs", "beitragsservice", "service", "aktiengesellschaft", "europe", "germany",
    "deutschland", "datensysteme", "sepa", "lastschrift", "dauerauftrag", "kranken", "telek", "investment", "bank",
    "gesellschaft", "niederlassung", "allgemeine", "privat", "girocard", "jahresbeitrag",
    "mitgliedschaft", "visa", "debit", "kartenzahlung",
}


# Zusätzliche Wörter, die keinen Posten anziehen dürfen (Vornamen der Inhaber u. Ä.); wird aus den Daten gefüllt (set_extra_generic).
EXTRA_GENERIC: set[str] = set()


def generic_from_data(depots: dict[str, Any], accounts: dict[str, Any], settings: dict[str, Any]) -> set[str]:
    """Wörter aus Inhaber-Namen von Depots/Konten und der Einstellung "ignore_words" (Liste), je ab 3 Buchstaben."""
    names: list[str] = []
    for d in depots.values():
        names += list(d.get("owners") or [])
    for a in accounts.values():
        names.append(a.get("owner") or "")
    names += list(settings.get("ignore_words") or [])
    return {w for n in names for w in fold(str(n)).split() if len(w) >= 3}


def set_extra_generic(words: set[str]) -> None:
    EXTRA_GENERIC.clear()
    EXTRA_GENERIC.update(words)


def fold(text: str) -> str:
    """Klein, ohne Akzente/Umlaute, Sonderzeichen als Leerzeichen."""
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _fold_rule_name(name: str) -> str:
    return fold(name)


def text_of(b: dict[str, Any]) -> str:
    return fold(f'{b.get("counterparty", "")} {b.get("purpose", "")}')


def norm_iban(v: str | None) -> str:
    return re.sub(r"\s+", "", v or "").upper()


def _sign_ok(rule: dict[str, Any], amount: float) -> bool:
    s = rule.get("sign")
    return not s or (s == "out" and amount < 0) or (s == "in" and amount > 0)


def _contract_numbers(item: dict[str, Any]) -> list[str]:
    nr = (item.get("extra") or {}).get("Vertragsnummer") or ""
    compact = re.sub(r"[^A-Za-z0-9]", "", str(nr)).lower()
    return [compact] if len(compact) >= 6 else []


STEM_MATCH = True  # Wortanfänge zählen mit: "solar" passt zu "solarenergie" (ab 5 Buchstaben)


def _overlap(tokens: set[str], words: set[str]) -> set[str]:
    """Namenswörter des Postens, die im Umsatztext vorkommen (auch als Wortanfang, z. B. solar / solarenergie)."""
    hits: set[str] = set()
    for t in tokens:
        for w in words:
            if w == t or (STEM_MATCH and ((len(w) >= 5 and t.startswith(w)) or (len(t) >= 5 and w.startswith(t)))):
                hits.add(t)
                break
    return hits


def match_item(b: dict[str, Any], items: dict[str, dict[str, Any]]) -> str | None:
    """Passenden Fixposten finden: Vertragsnummer im Text, sonst Namens-Wörter (mit Betrag) – nur bei eindeutigem Treffer."""
    text = text_of(b)
    compact = text.replace(" ", "")
    words = set(text.split())
    ym = b["date"][:7]
    scored: list[tuple[int, str]] = []
    for iid, it in items.items():
        if it.get("archived"):
            continue
        incoming = it.get("direction") == "income"
        if (b["amount"] > 0) != incoming:
            continue
        if any(c in compact for c in _contract_numbers(it)):
            scored.append((100, iid))
            continue
        full = fold(it["name"])
        if len(full) >= 5 and f" {full} " in f" {text} ":
            scored.append((50, iid))  # kompletter Posten-Name steht im Umsatz (z. B. "M-net", "Netflix", "Strom")
            continue
        tokens = {w for w in full.split() if len(w) >= 4 and w not in GENERIC_WORDS and w not in EXTRA_GENERIC}
        exact = tokens & words
        overlap = _overlap(tokens, words)  # inklusive Wortanfänge (solar ~ solarenergie)
        planned = rhythm.amount_for(it, ym)
        close = bool(planned) and abs(abs(b["amount"]) - planned) <= 0.15 * planned
        # Zwei ganze Wörter genügen; Wortanfänge zählen nur zusammen mit einem passenden Betrag
        if len(exact) >= 2 or (close and any(len(w) >= 5 for w in overlap)):
            scored.append((10 * len(overlap) + (5 if close else 0), iid))
    if not scored:
        return None
    scored.sort(reverse=True)
    if len(scored) > 1 and scored[0][0] == scored[1][0]:
        return None  # nicht eindeutig
    return scored[0][1]


def _rule_hits(rule: dict[str, Any], text: str) -> bool:
    """Muster einer Nutzerregel: Text oder mehrere Texte mit | (ODER); Groß-/Kleinschreibung und Umlaute egal."""
    parts = [fold(p) for p in (rule.get("pattern") or "").split("|")]
    return any(p and re.search(re.escape(p), text) for p in parts)


def _apply_user_rule(out: dict[str, Any], r: dict[str, Any]) -> dict[str, Any]:
    out["rule"] = f"Regel {r['pattern']}"
    if r.get("item"):
        out["item"] = r["item"]
    if r.get("category"):
        out["category"] = r["category"]
    return out


def classify(
    b: dict[str, Any],
    items: dict[str, dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    user_rules: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Zuordnung eines Umsatzes. Rückgabe: item, category_name (oder None bei Posten), kind, account, rule."""
    out: dict[str, Any] = {"item": None, "category_name": None, "category": None, "kind": "normal", "account": None, "rule": None}
    own = {norm_iban(a.get("number")): aid for aid, a in accounts.items() if not a.get("archived") and norm_iban(a.get("number"))}
    iban = norm_iban(b.get("iban"))
    if iban and iban in own:
        out["kind"], out["account"], out["rule"] = "transfer", own[iban], "IBAN eigenes Konto"
    # 1. Nutzerregeln (mit Posten oder Kategorie)
    text, typ = text_of(b), fold(b.get("type", ""))
    for rid, r in (user_rules or {}).items():
        if r.get("archived") or r.get("fallback") or not _sign_ok(r, b["amount"]):
            continue
        if _rule_hits(r, text):
            return _apply_user_rule(out, r)
    # 2. Fixposten
    item = match_item(b, items)
    if item:
        out["item"], out["category"], out["rule"] = item, items[item].get("category"), "Posten"
        return out
    # 3. Nutzerregeln "nur wenn kein Fixposten passt", dann Standardregeln
    for rid, r in (user_rules or {}).items():
        if not r.get("archived") and r.get("fallback") and _sign_ok(r, b["amount"]) and _rule_hits(r, text):
            return _apply_user_rule(out, r)
    for r in DEFAULT_RULES if DEFAULT_RULES_ENABLED else ():
        if not _sign_ok(r, b["amount"]):
            continue
        if r.get("type") and not re.search(r["type"], typ):
            continue
        if r.get("pattern") and not re.search(r["pattern"], text):
            continue
        if not r.get("type") and not r.get("pattern"):
            continue
        out["category_name"] = next((n for n in CATEGORIES if fold(n) == fold(r["category"])), r["category"])
        out["rule"] = f"Standard {out['category_name']}"
        return out
    out["category_name"] = "Sonstige Ausgaben" if b["amount"] < 0 else "Sonstige Einnahmen"
    out["rule"] = "keine Regel"
    return out


def booking_sig(b: dict[str, Any]) -> str:
    """Grobe Signatur (Anfang des Verwendungszwecks): erkennt denselben Umsatz auch, wenn sich der Zweck-Text am Ende unterscheidet."""
    # Seitenkopf/-fuß des PDFs, der in älteren Importen am letzten Umsatz eines Auszugs im Zweck hängt, wird abgeschnitten
    purpose = re.split(r"erstellt am|Bitte beachten Sie|Kontonummer|Bu-Tag", b.get("purpose") or "")[0].strip()
    return f'{b["date"]}|{b["amount"]:.2f}|{b.get("type", "")}|{b.get("counterparty", "")}|{purpose[:60]}'


REF_WORDS = {"eref", "mref", "cred", "svwz", "kref", "abwa", "end2end", "noref", "nonref", "iban", "bic", "kundenreferenz", "mandatsref", "glaeubiger", "id"}
UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "ae", "Ö": "oe", "Ü": "ue", "ẞ": "ss"})
POSSIBLE_DAYS = 3  # so viele Tage dürfen Buchungs- und Wertstellungsdatum zweier Exporte auseinanderliegen (mögliche Dublette)
POSSIBLE_OVERLAP = 0.6  # so viel vom kürzeren Text muss im anderen vorkommen (mögliche Dublette)


def text_tokens(b: dict[str, Any]) -> frozenset[str]:
    """Gegenseite und Verwendungszweck als Wortmenge: ohne Groß-/Kleinschreibung, Umlaute, Satzzeichen, Referenzen und lange Nummern (T-059).
    So wird derselbe Umsatz aus zwei Exportvarianten (andere Schreibweise, Referenz nur in einer Datei, Gegenseite im Zweck) gleich."""
    purpose = re.split(r"erstellt am|Bitte beachten Sie|Kontonummer|Bu-Tag", b.get("purpose") or "")[0]
    text = f'{b.get("counterparty") or ""} {purpose}'.translate(UMLAUTS)  # ä/ae, ü/ue usw. gelten als gleich (Exportvarianten schreiben beides)
    words = fold(text).split()
    return frozenset(w for w in words if len(w) >= 2 and w not in REF_WORDS and not (sum(c.isdigit() for c in w) >= 6))


def norm_sig(b: dict[str, Any]) -> str:
    """Signatur aus Datum, Betrag und normalisiertem Text (T-059): gleich = sicher derselbe Umsatz."""
    return f'{b["date"]}|{b["amount"]:.2f}|{" ".join(sorted(text_tokens(b)))}'


def text_overlap(a: frozenset[str], b: frozenset[str]) -> float:
    """Anteil des kürzeren Textes, der im anderen vorkommt (0 bis 1); ohne Text auf einer Seite 0."""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def suggest_rule(bookings: dict[str, dict[str, Any]], rules: dict[str, dict[str, Any]], bid: str) -> dict[str, Any] | None:
    """Regelvorschlag nach einer manuellen Zuordnung (T-005): "Wenn der Text <Gegenseite> enthält, dann <Kategorie/Posten>".
    Kein Vorschlag (None), wenn der Umsatz keine Zuordnung oder keine brauchbare Gegenseite hat, eine Umbuchung ist, es keine weiteren
    Umsätze mit dieser Gegenseite gibt oder eine gleiche Regel schon besteht. `aenderbar`: so viele weitere Umsätze hätten eine andere
    Zuordnung (von Hand gesetzte zählen nie mit); `beispiele`: bis zu drei davon."""
    b = bookings.get(bid)
    if not b or b.get("kind") == "transfer":
        return None
    cat, item = b.get("category"), b.get("item")
    pattern = fold(b.get("counterparty") or "")[:30].strip()
    if not (cat or item) or len(pattern) < 3:
        return None
    for r in rules.values():
        same_pattern = pattern in {fold(p) for p in (r.get("pattern") or "").split("|")}
        if not r.get("archived") and same_pattern and (r.get("category") or None) == (cat or None) and (r.get("item") or None) == (item or None):
            return None
    neg = b["amount"] < 0
    similar = [(i, x) for i, x in bookings.items() if i != bid and (x["amount"] < 0) == neg and x.get("kind") != "transfer" and pattern in text_of(x)]
    if not similar:
        return None
    change = [x for _, x in similar if not x.get("locked") and ((x.get("category") or None, x.get("item") or None) != (cat or None, item or None))]
    change.sort(key=lambda x: x["date"], reverse=True)
    return {"pattern": pattern, "category": cat, "item": item, "sign": "out" if neg else "in", "aehnliche": len(similar), "aenderbar": len(change),
            "beispiele": [{"date": x["date"], "amount": x["amount"], "text": (x.get("counterparty") or x.get("purpose") or "")[:40]} for x in change[:3]]}


def import_files(statements: Any) -> list[dict[str, Any]]:
    """Quelldateien eines Imports für das Importprotokoll (T-055): nur Dateiname (ohne Pfad), Format, Layout, Zeitraum, Anzahl.
    Eingabe ist die Liste `statements` der Importdatei; unbrauchbare Einträge werden übergangen (höchstens 20 Dateien)."""
    out: list[dict[str, Any]] = []
    for s in statements if isinstance(statements, list) else []:
        if not isinstance(s, dict) or not str(s.get("datei") or "").strip():
            continue
        name = str(s["datei"]).replace("\\", "/").rsplit("/", 1)[-1].strip()[:120]
        fmt = str(s.get("format") or ("pdf" if s.get("layout") else ""))[:10]
        out.append({"name": name, "format": fmt, "layout": str(s.get("layout") or "")[:20], "von": s.get("von"), "bis": s.get("bis"),
                    "anzahl": s.get("anzahl") if isinstance(s.get("anzahl"), int) else None})
    return out[:20]


def plan_import(
    existing: dict[str, dict[str, Any]],
    new: list[dict[str, Any]],
    items: dict[str, dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    user_rules: dict[str, dict[str, Any]],
    get_category: Callable[[str], str | None],
    deleted: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Import vorbereiten: Duplikate überspringen, manuelle Einträge zuordnen, klassifizieren. Schreibt nichts.

    `deleted`: gemerkte gelöschte Bank-Umsätze ({"key", "sig"}); sie werden nicht wieder angelegt (T-036).
    Rückgabe: add, remove, stats, `skipped` (übersprungene Umsätze mit Grund, für das Importprotokoll, T-003) und `possible` (importierte Umsätze, die einem vorhandenen sehr ähnlich sind: mögliche Dubletten, T-059).
    """
    known = {b.get("key") for b in existing.values() if b.get("source") == "bank"}
    gone_keys = {d.get("key") for d in (deleted or []) if d.get("key")}
    gone_sigs: dict[str, int] = defaultdict(int)  # nur für diesen Lauf heruntergezählt, der gemerkte Bestand bleibt unverändert
    for d in deleted or []:
        if d.get("sig"):
            gone_sigs[d["sig"]] += 1
    skipped: list[dict[str, Any]] = []

    def skip(nb: dict[str, Any], reason: str) -> None:
        skipped.append({"date": nb["date"], "amount": nb["amount"], "text": (nb.get("counterparty") or nb.get("purpose") or "")[:40], "reason": reason})

    sigs: dict[str, int] = defaultdict(int)
    for b in existing.values():
        if b.get("source") == "bank":
            sigs[booking_sig(b)] += 1
    manual = {i: b for i, b in existing.items() if b.get("source") == "manual" and not b.get("merged")}
    # vorhandene Bank-Umsätze mit normalisiertem Text (T-059); `used`: schon einem neuen Umsatz zugeordnet
    pool = [{"b": b, "tok": text_tokens(b), "nsig": norm_sig(b), "used": False} for b in existing.values() if b.get("source") == "bank"]
    possible: list[dict[str, Any]] = []

    def take(nb: dict[str, Any], nsig: str) -> None:
        """Merkt, dass ein vorhandener Umsatz zu `nb` gehört (bevorzugt mit gleichem Text), damit er nicht noch einmal als mögliche Dublette zählt."""
        same = [p for p in pool if not p["used"] and p["b"]["date"] == nb["date"] and abs(p["b"]["amount"] - nb["amount"]) < 0.005]
        hit = next((p for p in same if p["nsig"] == nsig), same[0] if same else None)
        if hit:
            hit["used"] = True

    add: list[dict[str, Any]] = []
    remove: list[str] = []
    stats = defaultdict(int)
    for nb in new:
        sig = booking_sig(nb)
        nsig = norm_sig(nb)
        if nb["key"] in known:
            sigs[sig] = max(0, sigs[sig] - 1)
            take(nb, nsig)
            stats["duplikate"] += 1
            stats["duplikate_kennung"] += 1
            skip(nb, "bereits vorhanden (gleiche Kennung)")
            continue
        if sigs[sig] > 0:  # gleicher Umsatz, nur der Zweck-Text weicht am Ende ab (z. B. Seitenkopf im PDF)
            sigs[sig] -= 1
            take(nb, nsig)
            stats["duplikate"] += 1
            stats["duplikate_umsatz"] += 1
            skip(nb, "bereits vorhanden (gleicher Umsatz)")
            continue
        same_text = next((p for p in pool if not p["used"] and p["nsig"] == nsig), None)
        if same_text:  # gleicher Tag, Betrag und Text, nur anders geschrieben oder mit anderer Referenz (T-059)
            same_text["used"] = True
            stats["duplikate"] += 1
            stats["duplikate_text"] += 1
            skip(nb, "bereits vorhanden (gleicher Umsatz, Text anders geschrieben)")
            continue
        if nb["key"] in gone_keys or gone_sigs[sig] > 0:  # von dir gelöscht: nicht wieder anlegen
            if gone_sigs[sig] > 0:
                gone_sigs[sig] -= 1
            stats["geloescht_uebersprungen"] += 1
            skip(nb, "von dir gelöscht")
            continue
        rec = {**nb, "source": "bank", "locked": False, "posted": False, "note": ""}
        d0 = date.fromisoformat(nb["date"])
        # mögliche Dublette: gleicher Betrag, Datum höchstens POSSIBLE_DAYS auseinander, ähnlicher Text. Wird importiert, aber ausgewiesen (T-059).
        ntok = text_tokens(nb)
        near = [
            (text_overlap(ntok, p["tok"]), p) for p in pool
            if not p["used"] and abs(p["b"]["amount"] - nb["amount"]) < 0.005 and abs((date.fromisoformat(p["b"]["date"]) - d0).days) <= POSSIBLE_DAYS
        ]
        near = [x for x in near if x[0] >= POSSIBLE_OVERLAP]
        if near:
            _, hit = max(near, key=lambda x: x[0])
            hit["used"] = True
            stats["moegliche_dubletten"] += 1
            possible.append({"date": nb["date"], "amount": nb["amount"], "text": (nb.get("counterparty") or nb.get("purpose") or "")[:40],
                             "existing_date": hit["b"]["date"], "existing_text": (hit["b"].get("counterparty") or hit["b"].get("purpose") or "")[:40]})
        # manuell erfassten Eintrag finden (gleicher Betrag, Datum +-7 Tage)
        mid = next(
            (
                i for i, m in manual.items()
                if abs(m["amount"] - nb["amount"]) < 0.005 and abs((date.fromisoformat(m["date"]) - d0).days) <= 7
            ),
            None,
        )
        c = classify(rec, items, accounts, user_rules)
        rec["kind"], rec["account"], rec["item"], rec["rule"] = c["kind"], c["account"], c["item"], c["rule"]
        rec["category"] = c["category"] or (get_category(c["category_name"]) if c["category_name"] else None)
        if mid:
            m = manual.pop(mid)
            rec["note"] = m.get("note") or m.get("counterparty", "")
            if m.get("category"):
                rec["category"], rec["locked"] = m["category"], True
            if m.get("item"):
                rec["item"], rec["locked"] = m["item"], True
            remove.append(mid)
            stats["manuell_zugeordnet"] += 1
        stats["neu"] += 1
        stats["umbuchungen"] += rec["kind"] == "transfer"
        stats["posten"] += bool(rec["item"])
        add.append(rec)
    return {"add": add, "remove": remove, "stats": dict(stats), "skipped": skipped, "possible": possible}


def in_range(b: dict[str, Any], date_from: str | None, date_to: str | None) -> bool:
    """Liegt der Umsatz im Zeitraum (ISO-Datum, Grenzen inklusive; fehlende Grenze = offen)?"""
    d = (b.get("date") or "")[:10]
    return not ((date_from and d < date_from) or (date_to and d > date_to))


def reclassify(
    bookings: dict[str, dict[str, Any]],
    items: dict[str, dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    user_rules: dict[str, dict[str, Any]],
    get_category: Callable[[str], str | None],
    only_ids: set[str] | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, int]:
    """Regeln erneut anwenden. Vom Nutzer gesetzte (locked) Einträge bleiben unverändert; manuelle Einträge ohne gewählte Kategorie werden wie Bank-Umsätze behandelt.
    only_ids: nur diese Umsätze ändern (None = alle). date_from/date_to (ISO, beide inklusive): nur Umsätze in diesem Zeitraum."""
    changed = 0
    for bid, b in bookings.items():
        if b.get("locked") or (only_ids is not None and bid not in only_ids) or not in_range(b, date_from, date_to):
            continue
        c = classify(b, items, accounts, user_rules)
        cat = c["category"] or (get_category(c["category_name"]) if c["category_name"] else None)
        new = (cat, c["item"], c["kind"], c["account"])
        if new != (b.get("category"), b.get("item"), b.get("kind"), b.get("account")):
            b["category"], b["item"], b["kind"], b["account"], b["rule"] = cat, c["item"], c["kind"], c["account"], c["rule"]
            changed += 1
    return {"geprueft": len(bookings), "geaendert": changed}


def reclassify_plan(
    bookings: dict[str, dict[str, Any]],
    items: dict[str, dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    user_rules: dict[str, dict[str, Any]],
    find_category: Callable[[str], str | None],
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict[str, Any]]:
    """Probelauf zu reclassify: Liste der Umsätze, die sich ändern würden (von -> nach). Ändert nichts und legt keine Kategorie an
    (find_category sucht nur; gibt es die Kategorie noch nicht, steht ihr Name in nach.category_name)."""
    out: list[dict[str, Any]] = []
    for bid, b in bookings.items():
        if b.get("locked") or not in_range(b, date_from, date_to):
            continue
        c = classify(b, items, accounts, user_rules)
        name = None if c["category"] else c["category_name"]
        cat = c["category"] or (find_category(name) if name else None)
        pending = name if (name and cat is None) else None
        old = {"category": b.get("category"), "item": b.get("item"), "kind": b.get("kind"), "account": b.get("account")}
        new = {"category": cat, "item": c["item"], "kind": c["kind"], "account": c["account"]}
        if old == new and not pending:
            continue
        out.append({"id": bid, "date": b.get("date"), "counterparty": b.get("counterparty", ""), "purpose": b.get("purpose", ""), "amount": b.get("amount"),
                    "von": old, "nach": {**new, "category_name": pending}, "rule": c["rule"]})
    out.sort(key=lambda x: (x["date"] or "", x["id"]), reverse=True)
    return out


def bank_actuals(bookings: dict[str, dict[str, Any]], items: dict[str, dict[str, Any]]) -> dict[str, float]:
    """Ist je Posten und Monat aus zugeordneten Umsätzen: Ausgabe-Posten positiv als Aufwand, Einnahme-Posten als Eingang."""
    out: dict[str, float] = defaultdict(float)
    for b in bookings.values():
        iid = b.get("item")
        if not iid or iid not in items:
            continue
        amount = b["amount"] if items[iid].get("direction") == "income" else -b["amount"]
        out[f'{iid}|{b["date"][:7]}'] += amount
    return {k: round(v, 2) for k, v in out.items()}


def month_overview(bookings: dict[str, dict[str, Any]], ym: str) -> dict[str, Any]:
    """Laufende Ausgaben und weitere Summen des Monats (ohne Fixposten und ohne Umbuchungen)."""
    by_cat: dict[str, dict[str, float]] = defaultdict(lambda: {"sum": 0.0, "count": 0})
    v = {"variable_expense": 0.0, "other_income": 0.0, "fixed_expense": 0.0, "transfers_out": 0.0, "transfers_in": 0.0,
         "unassigned": 0, "count": 0}
    for b in bookings.values():
        if b["date"][:7] != ym:
            continue
        v["count"] += 1
        if b.get("kind") == "transfer":
            v["transfers_out" if b["amount"] < 0 else "transfers_in"] += abs(b["amount"])
            continue
        if b.get("item"):
            if b["amount"] < 0:
                v["fixed_expense"] -= b["amount"]
            continue
        if b["amount"] < 0:
            v["variable_expense"] -= b["amount"]
        else:
            v["other_income"] += b["amount"]
        c = by_cat[b.get("category") or "-"]
        c["sum"] += -b["amount"] if b["amount"] < 0 else b["amount"]
        c["count"] += 1
        if not b.get("category") or not b.get("locked") and b.get("rule") == "keine Regel":
            v["unassigned"] += 1
    out = {k: round(x, 2) if isinstance(x, float) else x for k, x in v.items()}
    out["by_category"] = {k: {"sum": round(x["sum"], 2), "count": int(x["count"])} for k, x in by_cat.items()}
    return out


def category_slug(name: str) -> str:
    """Kategoriename -> Teil der Statistik-ID (nur a-z, 0-9, _)."""
    return re.sub(r"[^a-z0-9]+", "_", fold(name)).strip("_") or "ohne"


def spending_by_category_month(
    bookings: dict[str, dict[str, Any]], categories: dict[str, dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Ausgaben je Kategorie und Monat (alle Abgänge außer Umbuchungen, Erstattungen mindern; Einnahme-Kategorien zählen nicht).

    Rückgabe: {slug: {"name": Kategoriename, "months": {"YYYY-MM": Betrag (positiv = ausgegeben)}}}
    """
    out: dict[str, dict[str, Any]] = {}
    for b in bookings.values():
        if b.get("kind") == "transfer":
            continue
        cat = categories.get(b.get("category") or "")
        name = cat["name"] if cat else "Ohne Kategorie"
        direction = cat.get("direction") if cat else ("expense" if b["amount"] < 0 else "income")
        if direction == "income":
            continue
        entry = out.setdefault(category_slug(name), {"name": name, "months": {}})
        ym = b["date"][:7]
        entry["months"][ym] = round(entry["months"].get(ym, 0.0) - b["amount"], 2)
    return out


def category_month_names(cm: dict[str, dict[str, Any]]) -> dict[str, str]:
    # Nur der Kategoriename: Legenden in Home Assistant und Grafana zeigen dann "Lebensmittel" statt "FinanzCheck Ausgaben: Lebensmittel"
    return {f"cat_{slug}_month": e["name"] for slug, e in cm.items()}


def category_values_for_month(cm: dict[str, dict[str, Any]], ym: str) -> list[dict[str, Any]]:
    """Ausgaben je Kategorie in einem Monat (für die Monatskarte), größte zuerst; Kategorien ohne Betrag fehlen."""
    rows = [{"name": e["name"], "value": e["months"][ym]} for e in cm.values() if e["months"].get(ym)]
    return sorted(rows, key=lambda r: -r["value"])


def months_with_spending(cm: dict[str, dict[str, Any]]) -> list[str]:
    return sorted({ym for e in cm.values() for ym in e["months"]})


def variable_expense_by_month(bookings: dict[str, dict[str, Any]]) -> dict[str, float]:
    out: dict[str, float] = defaultdict(float)
    for b in bookings.values():
        if b.get("kind") != "transfer" and not b.get("item") and b["amount"] < 0:
            out[b["date"][:7]] += -b["amount"]
    return {k: round(v, 2) for k, v in sorted(out.items())}


def plan_transfer_posting(
    bookings: dict[str, dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    balances: dict[str, dict[str, float]],
) -> list[dict[str, Any]]:
    """Umbuchungen auf eigene Konten auf den Kontostand verbuchen.

    Nur Umbuchungen, die NEUER sind als der zuletzt eingetragene Stand des Kontos (sonst steckt sie schon im Stand).
    Reihenfolge nach Datum; Umbuchung = Zufluss auf das Zielkonto (Ausgabe vom Hauptkonto, positiver Zufluss).
    """
    todo: list[dict[str, Any]] = []
    running: dict[str, tuple[str, float]] = {}
    for aid, hist in balances.items():
        if hist:
            last = max(hist)
            running[aid] = (last, hist[last])
    for bid, b in sorted(bookings.items(), key=lambda kv: kv[1]["date"]):
        aid = b.get("account")
        if b.get("kind") != "transfer" or not aid or b.get("posted") or aid not in accounts:
            continue
        if aid not in running:
            todo.append({"booking": bid, "account": aid, "action": "uebersprungen", "reason": "kein Stand vorhanden", "date": b["date"], "amount": b["amount"]})
            continue
        last_date, balance = running[aid]
        if b["date"] <= last_date:
            todo.append({"booking": bid, "account": aid, "action": "enthalten", "reason": "Stand ist neuer", "date": b["date"], "amount": b["amount"]})
            continue
        balance = round(balance - b["amount"], 2)  # Ausgabe (negativ) erhöht das Zielkonto
        running[aid] = (b["date"], balance)
        todo.append({"booking": bid, "account": aid, "action": "verbuchen", "date": b["date"], "amount": b["amount"], "balance": balance})
    return todo
