"""Kontoumsätze: Zuordnung, Regeln, Import-Abgleich, Umbuchungen, Auswertung. Ohne Home-Assistant-Abhängigkeit.

Umsatz ("booking"):
  {"date", "valuta", "amount" (negativ = Ausgabe), "type", "counterparty", "purpose", "iban",
   "source": "bank" | "manual", "key", "category" (Kategorie-ID oder None), "item" (Posten-ID oder None),
   "kind": "normal" | "transfer", "account" (Konto-ID bei Umbuchung), "locked" (vom Nutzer gesetzt, Regeln
   überschreiben es nicht), "posted" (Umbuchung auf den Kontostand verbucht), "note", "rule",
   optional "splits" (Aufteilung auf mehrere Kategorien, T-065): [{"id", "amount" (mit Vorzeichen wie der Umsatz), "category", "note",
   optional "item" (Fixposten, z. B. über die Vertragsnummer einer Sammelabbuchung, T-142), "contract" (Vertragsnummer)}];
   mit Aufteilung ist "category" des Umsatzes leer, Datum/Betrag/Konto bleiben die des Ursprungsumsatzes}

Annahme (mit dem Nutzer abgestimmt): Auf dem Hauptkonto laufen alle Einnahmen und alle Ausgaben. Was nicht zu einem
Fixposten oder einer Umbuchung gehört, ist eine laufende (variable) Ausgabe.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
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
    {"pattern": r"edeka|e center|\baldi|lidl|\brewe|\bnorma\b|\bnetto\b|\bpenny\b|backerei|metzger|dorfladen|kaufland|tegut|biomarkt|\bdenns?\b", "category": "Lebensmittel", "sign": "out"},
    {"pattern": r"rossmann|\bdm\b|drogerie|mueller drogerie", "category": "Drogerie", "sign": "out"},
    {"pattern": r"hornbach|\bobi\b|bauhaus|\btoom|dehner|gartenwelt|gartencenter|\bikea|baumarkt", "category": "Baumarkt und Garten", "sign": "out"},
    {"pattern": r"apotheke|\barzt\b|\bdr\b|optik|krankenhaus|zahnarzt|diagnostik|physio|praxis", "category": "Gesundheit", "sign": "out"},
    {"pattern": r"tankstelle|\baral\b|\besso\b|\bshell\b|db fernverkehr|deutsche bahn|parkhaus|parkgebuhr", "category": "Mobilitat", "sign": "out"},
    {"pattern": r"restaurant|\bpizz|imbiss|\bcafe\b|\bkino|bistro|gaststatte|eiscafe|fischerei|mcdonald|\bburgers?\b|\bdo(?:e)?ner|sushi", "category": "Restaurant und Freizeit", "sign": "out"},
    {"pattern": r"deutsche post|\bdhl\b|hermes|\bdpd\b", "category": "Post und Versand", "sign": "out"},
    {"pattern": r"finanzamt|burgeramt|zweckverband|entwasserung|entwaesserung|bundeskasse|polizei|verkehrsuberwachung|bussgeld", "category": "Steuern und Abgaben", "sign": "out"},
    {"pattern": r"stadtwerke", "category": "Energie", "sign": "out"},
    {"pattern": r"telefonica|\bo2\b|\bm net\b|telekom|vodafone|netflix|spotify", "category": "Kommunikation und Abos", "sign": "out"},
    {"pattern": r"versicherung|barmer|barmenia|generali|\badac\b|gothaer|r v allgemeine|\bhuk\b|allianz", "category": "Versicherungen", "sign": "out"},
    {"pattern": r"union investment|gewinnspar", "category": "Sparen", "sign": "out"},
    {"pattern": r"friseur|kosmetik|beauty|fusspflege|haarstudio", "category": "Körperpflege", "sign": "out"},
    {"pattern": r"\bh m\b|moebel|mobel|jysk|\bblumen|\bblute|\bschuh|kleidung|\bmode\b|\bbu(?:e)?cher\b|\bbuch\b|buchhandlung|\bbuchladen", "category": "Kleidung und Haushalt", "sign": "out"},
    {"pattern": r"\bverband|sportgemeinschaft|\bverein\b", "category": "Mitgliedschaften und Beiträge", "sign": "out"},
    {"pattern": r"amazon|ebay|zalando|\botto\b|\btemu\b", "category": "Online-Shopping", "sign": "out"},
    {"pattern": r"paypal|adyen|\bnexi|sumup|payone|klarna", "category": "Online-Shopping", "sign": "out"},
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


AMOUNT_TOLERANCE = 0.15  # so weit darf der Betrag eines Umsatzes vom Plan-Betrag des Postens abweichen, damit Namenswörter genügen (T-118)


def _amount_fits_plan(item: dict[str, Any], amount: float) -> bool:
    """Passt der Betrag zu irgendeinem Plan-Betrag des Postens (aus der Betragshistorie, Toleranz 15 %)?"""
    for a in item.get("amounts", []):
        try:
            plan = abs(float(a.get("amount")))
        except (TypeError, ValueError):
            continue
        if plan and abs(amount - plan) <= AMOUNT_TOLERANCE * plan:
            return True
    return False


def _item_scores(b: dict[str, Any], items: dict[str, dict[str, Any]]) -> list[tuple[int, str, dict[str, Any]]]:
    """Alle Posten, die zum Umsatz passen, mit Punktzahl und Grund (T-125: der Grund erklärt die Zuordnung)."""
    text = text_of(b)
    compact = text.replace(" ", "")
    words = set(text.split())
    ym = b["date"][:7]
    scored: list[tuple[int, str, dict[str, Any]]] = []
    for iid, it in items.items():
        if it.get("archived"):
            continue
        incoming = it.get("direction") == "income"
        if (b["amount"] > 0) != incoming:
            continue
        hit_nr = next((c for c in _contract_numbers(it) if c in compact), None)
        if hit_nr is not None:
            scored.append((100, iid, {"how": "contract", "value": hit_nr}))
            continue
        full = fold(it["name"])
        if len(full) >= 5 and f" {full} " in f" {text} ":
            scored.append((50, iid, {"how": "name", "value": full}))  # kompletter Posten-Name steht im Umsatz (z. B. "M-net", "Netflix", "Strom")
            continue
        tokens = {w for w in full.split() if len(w) >= 4 and w not in GENERIC_WORDS and w not in EXTRA_GENERIC}
        exact = tokens & words
        overlap = _overlap(tokens, words)  # inklusive Wortanfänge (solar ~ solarenergie)
        planned = rhythm.amount_for(it, ym)
        close = bool(planned) and abs(abs(b["amount"]) - planned) <= 0.15 * planned
        # Namenswörter allein sind ein schwaches Merkmal (Namen stehen auch in Zahlungen Dritter, T-118): ein Treffer über Wörter zählt nur
        # zusammen mit einem zum Plan passenden Betrag. Als Plan gilt der Betrag des Monats oder ein früherer/späterer Plan-Betrag des Postens
        # (Beitragsänderungen); Vertragsnummer und kompletter Postenname (oben) brauchen keinen Betrag.
        fits = close or _amount_fits_plan(it, abs(b["amount"]))
        if fits and (len(exact) >= 2 or any(len(w) >= 5 for w in overlap)):
            scored.append((10 * len(overlap) + (5 if close else 0), iid,
                           {"how": "words", "words": sorted(overlap), "amount": abs(b["amount"]), "plan": planned or None, "close": close}))
    return scored


def match_item(b: dict[str, Any], items: dict[str, dict[str, Any]]) -> str | None:
    """Passenden Fixposten finden: Vertragsnummer im Text, sonst Namens-Wörter (mit Betrag) – nur bei eindeutigem Treffer."""
    scored = _item_scores(b, items)
    if not scored:
        return None
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if len(scored) > 1 and scored[0][0] == scored[1][0]:
        return None  # nicht eindeutig
    return scored[0][1]


RULE_SCOPES = ("both", "counterparty", "purpose", "amazon")  # "Suchen in": Gegenseite und Verwendungszweck (Standard), nur Gegenseite, nur Verwendungszweck, Amazon-Artikel (T-159)
RULE_TEXT_FIELDS = (("and_pattern", "and_in"), ("not_pattern", "not_in"))  # zusätzlicher UND-Text und Ausschluss, je mit eigenem "Suchen in"


def rule_scope(value: Any) -> str:
    """Gültiger Suchbereich einer Regel; fehlt er oder ist unbekannt, gilt "both" (bisheriges Verhalten, T-124)."""
    return value if value in RULE_SCOPES else "both"


class Texts:
    """Gefaltete Suchtexte eines Umsatzes, je Bereich ("Suchen in") höchstens einmal berechnet. Ein einfacher Text (str) gilt für jeden Bereich.
    So wird bei vielen Regeln und vielen Umsätzen (Neuanwendung, Trefferliste) nicht für jede Regel neu gefaltet (T-125)."""

    __slots__ = ("b", "cache")

    def __init__(self, b: Any) -> None:
        self.b, self.cache = b, {}

    def get(self, scope: str) -> str:
        t = self.cache.get(scope)
        if t is None:
            self.cache[scope] = t = _scope_text(self.b, scope)
        return t


def _scope_text(b: Any, scope: str) -> str:
    """Der gefaltete Text, in dem gesucht wird. Ein einfacher Text (str) gilt für jeden Bereich."""
    if not isinstance(b, dict):
        return str(b)
    if scope == "counterparty":
        return fold(b.get("counterparty") or "")
    if scope == "purpose":
        return fold(b.get("purpose") or "")
    if scope == "amazon":  # Artikelnamen der zugeordneten Amazon-Bestellung (T-159); Umsätze ohne Zuordnung haben keinen Text
        return fold(" ".join(p.get("title", "") for p in (b.get("amazon") or {}).get("parts", [])))
    return text_of(b)


@lru_cache(maxsize=4096)
def _parts_cached(pattern: str) -> tuple[str, ...]:
    return tuple(p for p in (fold(x) for x in pattern.split("|")) if p)


def _parts(pattern: Any) -> tuple[str, ...]:
    """Die nicht leeren, gefalteten Alternativen eines Suchtexts (| = ODER); Ergebnis wird je Text gemerkt."""
    return _parts_cached(str(pattern or ""))


def _any_part_in(parts: Any, text: str) -> bool:
    return any(p in text for p in parts)  # gleich wie re.search(re.escape(p), text): reiner Textvergleich


def _rule_hits(rule: dict[str, Any], b: Any) -> bool:
    """Trifft die Nutzerregel den Umsatz `b` (T-124)? Der Suchtext (| = ODER) muss im gewählten Bereich ("Suchen in") vorkommen,
    ein Zusatztext (UND) ebenfalls (mit eigenem Bereich), und ein Ausschlusstext (| = mehrere) darf nicht vorkommen. Groß-/Kleinschreibung
    und Umlaute egal. Regeln ohne die neuen Felder verhalten sich wie früher (Suchen in Gegenseite und Verwendungszweck, kein UND, kein Ausschluss).
    `b` darf auch ein einfacher Text oder ein `Texts` sein (dann gilt er für alle Bereiche bzw. ist schon gefaltet)."""
    tx = b if isinstance(b, Texts) else Texts(b)
    main = _parts(rule.get("pattern"))
    if not main or not _any_part_in(main, tx.get(rule_scope(rule.get("pattern_in")))):
        return False
    also = _parts(rule.get("and_pattern"))
    if also and not _any_part_in(also, tx.get(rule_scope(rule.get("and_in")))):
        return False
    excl = _parts(rule.get("not_pattern"))
    return not (excl and _any_part_in(excl, tx.get(rule_scope(rule.get("not_in")))))


def _first_rule(user_rules: dict[str, dict[str, Any]] | None, b: dict[str, Any], tx: Texts, fallback: bool) -> tuple[str | None, dict[str, Any] | None]:
    """Erste Nutzerregel in der Reihenfolge, die den Umsatz trifft (Richtung und Text); `fallback` wählt die Regeln "erst nach Fixposten".
    Gemeinsame Grundlage von classify, Trefferliste und Regelerklärung (T-125), damit alle dasselbe Ergebnis liefern."""
    for rid, r in (user_rules or {}).items():
        if r.get("archived") or bool(r.get("fallback")) != fallback or not _sign_ok(r, b["amount"]):
            continue
        if _rule_hits(r, tx):
            return rid, r
    return None, None


def _apply_user_rule(out: dict[str, Any], r: dict[str, Any]) -> dict[str, Any]:
    out["rule"] = f"Regel {r['pattern']}"
    if r.get("item"):
        out["item"] = r["item"]
    if r.get("category"):
        out["category"] = r["category"]
    return out


AMAZON_GROUPS: dict[str, str] = {}  # Amazon-Warengruppe -> Kategorie-Kennung (Einstellung des Nutzers, T-162); wird beim Laden aus den Einstellungen gesetzt


def set_amazon_groups(mapping: dict[str, str] | None) -> None:
    AMAZON_GROUPS.clear()
    AMAZON_GROUPS.update({g: c for g, c in (mapping or {}).items() if g and c})


def amazon_part_category(user_rules: dict[str, dict[str, Any]] | None, title: str, amount: float, group: str = "") -> str | None:
    """Kategorie (Kennung) für einen Amazon-Artikel (T-159, T-162): erste Nutzerregel mit Kategorie, die auf den Artikelnamen passt
    (Regeln mit "Suchen in" Amazon-Artikel; andere Bereiche finden im Artikelnamen nichts), sonst die Kategorie der Warengruppe. None, wenn nichts passt."""
    pseudo = {"amount": amount, "amazon": {"parts": [{"title": title}]}}
    tx = Texts(pseudo)
    for fallback in (False, True):
        _, hit = _first_rule(user_rules, pseudo, tx, fallback)
        if hit and hit.get("category"):
            return hit["category"]
    return AMAZON_GROUPS.get(group) if group else None


def _amazon_booking_category(b: dict[str, Any], user_rules: dict[str, dict[str, Any]] | None) -> tuple[str, str] | None:
    """Kategorie eines Amazon-Umsatzes, wenn alle Artikel zur selben Kategorie führen (Artikelregel oder Warengruppe); sonst None (T-162)."""
    parts = (b.get("amazon") or {}).get("parts") or []
    if not parts:
        return None
    cats = [amazon_part_category(user_rules, p.get("title", ""), p["amount"] if p.get("amount") is not None else b["amount"], p.get("group", "")) for p in parts]
    if not all(cats) or len(set(cats)) != 1:
        return None
    groups = {p.get("group") for p in parts if p.get("group")}
    return cats[0], ("Amazon-Warengruppe " + ", ".join(sorted(groups))) if groups else "Amazon-Artikel"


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
    tx = Texts(b)
    _, hit = _first_rule(user_rules, b, tx, False)
    if hit:
        return _apply_user_rule(out, hit)
    # 2. Fixposten
    item = match_item(b, items)
    if item:
        out["item"], out["category"], out["rule"] = item, items[item].get("category"), "Posten"
        return out
    # 3. Nutzerregeln "nur wenn kein Fixposten passt", dann Standardregeln
    _, hit = _first_rule(user_rules, b, tx, True)
    if hit:
        return _apply_user_rule(out, hit)
    am = _amazon_booking_category(b, user_rules) if out["kind"] != "transfer" else None
    if am:
        out["category"], out["rule"] = am
        return out
    if out["kind"] == "transfer":
        # Umbuchung zwischen eigenen Konten: keine Standardregel-Kategorie (T-126), sondern "Private Überweisungen" (zählt in den Analysen
        # ohnehin nicht, weil Umbuchungen ausgeschlossen werden). Nutzerregeln und Posten greifen weiterhin vorher.
        out["category_name"], out["rule"] = "Private Überweisungen", "IBAN eigenes Konto"
        return out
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


# ---------- Regeln verständlich machen (T-125): Trefferliste, Übersicht, Erklärung am Umsatz ----------
DRAFT = "__entwurf__"  # Schlüssel der noch nicht gespeicherten Regel in der Trefferliste
PREVIEW_MAX_EXAMPLES = 25
MANY_OTHER_ABS = 5  # Warnung "viele anders zugeordnet": mindestens so viele ...
MANY_OTHER_SHARE = 0.25  # ... oder (ab 2) mindestens dieser Anteil der Treffer
BROAD_ABS, BROAD_MIN = 200, 30  # Warnung "sehr breit": ab 200 Treffern oder ab 30, wenn es mindestens ein Drittel aller Umsätze sind


def _rule_label(rid: str | None, r: dict[str, Any] | None, rules: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    if not r:
        return None
    active = [k for k, v in rules.items() if not v.get("archived")]
    return {"id": rid, "nr": active.index(rid) + 1 if rid in active else None, "pattern": r.get("pattern", ""), "fallback": bool(r.get("fallback"))}


def _current_state(b: dict[str, Any]) -> dict[str, Any]:
    return {"category": b.get("category"), "item": b.get("item"), "rule": b.get("rule") or "", "locked": bool(b.get("locked")), "splits": bool(b.get("splits"))}


def _winner(rules: dict[str, dict[str, Any]], items: dict[str, dict[str, Any]], b: dict[str, Any], tx: Texts) -> tuple[str | None, str | None]:
    """Wer ordnet den Umsatz zu (dieselbe Reihenfolge wie classify)? ("rule", Regel-ID), ("item", Posten-ID) oder (None, None) für Standardregeln."""
    rid, r = _first_rule(rules, b, tx, False)
    if r:
        return "rule", rid
    iid = match_item(b, items)
    if iid:
        return "item", iid
    rid, r = _first_rule(rules, b, tx, True)
    return ("rule", rid) if r else (None, None)


def rule_preview(
    bks: dict[str, dict[str, Any]],
    items: dict[str, dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    rules: dict[str, dict[str, Any]],
    draft: dict[str, Any],
    rid: str | None = None,
    limit: int = 8,
    find_category: Callable[[str], str | None] | None = None,
) -> dict[str, Any]:
    """Trefferliste einer (noch nicht gespeicherten) Regel (T-125). `rid`: die Regel, die der Entwurf ersetzt (Bearbeiten), sonst wird er hinter
    alle Regeln gestellt (so legt add_rule neue Regeln an). Rechnet mit denselben Funktionen wie "Regeln neu anwenden" (`classify`, von Hand gesetzte
    Umsätze bleiben unberührt), die Trefferliste stimmt daher mit dem Probelauf überein.

    Zählung (je Umsatz, dessen Text zur Regel passt, Richtung eingerechnet):
      total      Umsätze mit Treffer im Text
      locked     davon von Hand gesetzt (Regeln ändern sie nie)
      shadowed   davon von einer früheren Regel, einem Fixposten oder einer Regel davor schon zugeordnet (der Entwurf greift dort nicht)
      applies    davon, bei denen der Entwurf bei "Regeln neu anwenden" gilt = changes (Zuordnung ändert sich) + same (schon so zugeordnet)
      released   nur beim Bearbeiten: Umsätze, die bisher durch die alte Fassung zugeordnet waren, die neue aber nicht mehr trifft und die sich bei
                 "Regeln neu anwenden" deshalb ändern würden
      other      davon (von Hand gesetzt oder von der Regel geändert) bisher von Hand oder durch eine andere eigene Regel/einen Fixposten anders zugeordnet (Warnung)
    never = Treffer vorhanden, aber nie wirksam (alles verdeckt); no_hit = kein Umsatz passt."""
    rule = {**(rules.get(rid) or {}), **draft} if rid else dict(draft)
    rule["archived"] = False
    mod = dict(rules)
    mod[rid if rid in rules else DRAFT] = rule
    key = rid if rid in rules else DRAFT
    out: dict[str, Any] = {"total": 0, "locked": 0, "shadowed": 0, "applies": 0, "changes": 0, "same": 0, "other": 0, "examples": [], "shadow_by": [],
                           "never": False, "no_hit": False, "warn_many": False, "empty": not _parts(rule.get("pattern")), "limit": max(1, min(int(limit), PREVIEW_MAX_EXAMPLES))}
    if out["empty"]:
        return out
    by_shadow: dict[tuple[str, str], int] = defaultdict(int)
    hits: list[tuple[str, dict[str, Any]]] = []
    old_label = f"Regel {rules[rid].get('pattern', '')}" if rid in rules else None
    out["released"] = 0
    for bid, b in bks.items():
        tx = Texts(b)
        if not _sign_ok(rule, b["amount"]) or not _rule_hits(rule, tx):
            if old_label and b.get("rule") == old_label and not b.get("locked"):  # bisher durch diese Regel zugeordnet, trifft die neue Fassung nicht mehr
                c = classify(b, items, accounts, mod)
                name = None if c["category"] else c["category_name"]
                cat = c["category"] or (find_category(name) if name and find_category else None)
                if (cat, c["item"], c["kind"], c["account"]) != (b.get("category"), b.get("item"), b.get("kind"), b.get("account")) or (name and cat is None):
                    out["released"] += 1
            continue
        out["total"] += 1
        cur = _current_state(b)
        cur_set = bool(cur["category"] or cur["item"])
        state, by = "same", None
        c_target = (rule.get("category") or None, rule.get("item") or None)
        if b.get("locked"):
            state = "locked"
            out["locked"] += 1
        else:
            kind, wid = _winner(mod, items, b, tx)
            if kind == "rule" and wid == key:
                out["applies"] += 1
                c = classify(b, items, accounts, mod)
                new = (c["category"], c["item"], c["kind"], c["account"])
                if new != (b.get("category"), b.get("item"), b.get("kind"), b.get("account")):
                    state = "change"
                    out["changes"] += 1
                else:
                    out["same"] += 1
            else:
                state = "shadowed"
                out["shadowed"] += 1
                if kind == "rule":
                    by = _rule_label(wid, mod[wid], mod)
                    by_shadow[("rule", wid)] += 1
                elif kind == "item":
                    by = {"item": wid, "name": items[wid].get("name", "")}
                    by_shadow[("item", wid)] += 1
        by_hand_or_rule = cur["locked"] or cur["rule"].startswith("Regel ") or cur["rule"] == "Posten"
        if state in ("locked", "change") and cur_set and by_hand_or_rule and (cur["category"], cur["item"]) != c_target and not (rule.get("item") and cur["item"] == rule.get("item")):
            out["other"] += 1
            other = True
        else:
            other = False
        hits.append((bid, {"id": bid, "date": b.get("date"), "counterparty": b.get("counterparty", ""), "amount": b["amount"], "purpose": (b.get("purpose") or "")[:80],
                           "artikel": " · ".join(p.get("title", "") for p in (b.get("amazon") or {}).get("parts", []))[:120],
                           "state": state, "by": by, "other": other, "now": cur}))
    hits.sort(key=lambda x: (x[1]["date"] or "", x[0]), reverse=True)
    out["examples"] = [h for _, h in hits[: out["limit"]]]
    out["truncated"] = out["total"] > out["limit"]
    out["no_hit"] = out["total"] == 0
    out["never"] = out["total"] > 0 and out["applies"] == 0 and out["shadowed"] > 0  # alles, was passt, ist schon verdeckt (Hand-Zuordnungen zählen nicht)
    o = out["other"]
    out["warn_many"] = o >= MANY_OTHER_ABS or (o >= 2 and o >= MANY_OTHER_SHARE * out["total"])
    out["all"] = len(bks)
    out["warn_broad"] = out["total"] >= BROAD_ABS or (out["total"] >= BROAD_MIN and out["total"] * 3 >= len(bks))  # sehr breiter Suchtext
    for (kind, wid), n in sorted(by_shadow.items(), key=lambda kv: -kv[1])[:3]:
        out["shadow_by"].append({**(_rule_label(wid, mod[wid], mod) if kind == "rule" else {"item": wid, "name": items[wid].get("name", "")}), "count": n})
    return out


def rules_overview(
    bks: dict[str, dict[str, Any]], items: dict[str, dict[str, Any]], rules: dict[str, dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Je aktiver Regel: wie viele Umsätze passen (hits), bei wie vielen gilt sie als erste (wins) und was sie meist verdeckt (T-125).
    wins = 0 bei hits > 0: die Regel kann nie greifen (eine frühere Regel oder ein Fixposten deckt alles ab). Von Hand gesetzte Umsätze zählen mit."""
    active = {rid: r for rid, r in rules.items() if not r.get("archived")}
    out = {rid: {"hits": 0, "wins": 0, "by": None, "status": "ok"} for rid in active}
    shadow: dict[str, dict[tuple[str, str], int]] = {rid: defaultdict(int) for rid in active}
    has_fallback = any(r.get("fallback") for r in active.values())
    for b in bks.values():
        tx = Texts(b)
        hit_ids = [rid for rid, r in active.items() if _sign_ok(r, b["amount"]) and _rule_hits(r, tx)]
        if not hit_ids:
            continue
        for rid in hit_ids:
            out[rid]["hits"] += 1
        first = next((rid for rid in hit_ids if not active[rid].get("fallback")), None)
        if first is not None:
            winner = ("rule", first)
        else:
            iid = match_item(b, items) if has_fallback else None
            winner = ("item", iid) if iid else ("rule", hit_ids[0])
        if winner[0] == "rule":
            out[winner[1]]["wins"] += 1
        for rid in hit_ids:
            if rid != winner[1]:
                shadow[rid][winner] += 1
    for rid, o in out.items():
        if o["hits"] == 0:
            o["status"] = "nohit"
        elif o["wins"] == 0:
            o["status"] = "never"
        if shadow[rid]:
            (kind, wid), n = max(shadow[rid].items(), key=lambda kv: kv[1])
            o["by"] = ({**_rule_label(wid, active[wid], rules), "count": n} if kind == "rule" else {"item": wid, "name": items.get(wid, {}).get("name", ""), "count": n})
    return out


def _matched_terms(rule: dict[str, Any], b: dict[str, Any], key: str, scope_key: str) -> list[dict[str, Any]]:
    """Welche Alternativen des Suchtexts im Umsatz vorkommen und in welchem Feld (Gegenseite, Verwendungszweck oder nur über beide hinweg)."""
    scope = rule_scope(rule.get(scope_key))
    text = _scope_text(b, scope)
    cp, pu = fold(b.get("counterparty") or ""), fold(b.get("purpose") or "")
    found = []
    for term in _parts(rule.get(key)):
        if term not in text:
            continue
        where = [f for f, t in (("counterparty", cp), ("purpose", pu)) if term in t and (scope == "both" or scope == f)]
        found.append({"term": term, "in": where or ["both"]})
    return found


def explain_booking(
    b: dict[str, Any], items: dict[str, dict[str, Any]], accounts: dict[str, dict[str, Any]], rules: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """Warum hat der Umsatz seine Zuordnung (T-125)? Rechnet mit den heutigen Regeln nach (dieselbe Reihenfolge wie classify): Quelle "rule" (eigene
    Regel, mit getroffenem Text), "item" (Fixposten, mit Grund Vertragsnummer/Name/Wörter und Betrag), "default" (Standardregel), "transfer" (eigene IBAN)
    oder "none". `locked`: von Hand gesetzt, Regeln ändern das nie. `matches_stored`: ob die heutige Rechnung zur gespeicherten Zuordnung passt."""
    tx = Texts(b)
    c = classify(b, items, accounts, rules)
    out: dict[str, Any] = {"locked": bool(b.get("locked")), "stored": b.get("rule") or "", "source": "none", "rule": None, "matched": None, "item": None,
                           "default": None, "label": c["rule"], "kind": c["kind"], "now": _current_state(b)}
    rid, r = _first_rule(rules, b, tx, False)
    if r is None:
        iid = match_item(b, items)
        if iid:
            reason = next(x[2] for x in _item_scores(b, items) if x[1] == iid)
            out["source"] = "item"
            out["item"] = {"id": iid, "name": items[iid].get("name", ""), **reason}
        else:
            rid, r = _first_rule(rules, b, tx, True)
    if r is not None:
        out["source"] = "rule"
        out["rule"] = {**_rule_label(rid, r, rules), "pattern_in": rule_scope(r.get("pattern_in")), "and_pattern": r.get("and_pattern") or "", "and_in": rule_scope(r.get("and_in")),
                       "not_pattern": r.get("not_pattern") or "", "not_in": rule_scope(r.get("not_in")), "sign": r.get("sign") or "", "category": r.get("category"), "item": r.get("item")}
        out["matched"] = {"main": _matched_terms(r, b, "pattern", "pattern_in"), "and": _matched_terms(r, b, "and_pattern", "and_in")}
    elif out["source"] == "none":
        if str(c["rule"]).startswith("Standard "):
            out["source"], out["default"] = "default", str(c["rule"])[9:]
        elif c["rule"] == "IBAN eigenes Konto":
            out["source"] = "transfer"
    if out["source"] in ("rule", "item"):
        out["matches_stored"] = (c["item"] or None) == (b.get("item") or None) and (c["category"] is None or c["category"] == b.get("category"))
    else:
        out["matches_stored"] = None
    return out


SIG_FOOTER = r"erstellt am|Bitte beachten Sie|Kontonummer|Bu-Tag"
# Bis v0.17.0 stand hinter "Kontonummer" ein unsichtbares Steuerzeichen (Backspace) im Muster; der Marker schnitt dadurch nichts ab (T-067).
# Signaturen, die damit gemerkt wurden (gelöschte Umsätze), werden weiter erkannt: booking_sig_variants liefert beide Fassungen.
SIG_FOOTER_V0 = SIG_FOOTER.replace("Kontonummer", "Kontonummer\x08")


def _sig(b: dict[str, Any], footer: str) -> str:
    # Seitenkopf/-fuß des PDFs, der in älteren Importen am letzten Umsatz eines Auszugs im Zweck hängt, wird abgeschnitten
    purpose = re.split(footer, b.get("purpose") or "")[0].strip()
    return f'{b["date"]}|{b["amount"]:.2f}|{b.get("type", "")}|{b.get("counterparty", "")}|{purpose[:60]}'


def booking_sig(b: dict[str, Any]) -> str:
    """Grobe Signatur (Anfang des Verwendungszwecks): erkennt denselben Umsatz auch, wenn sich der Zweck-Text am Ende unterscheidet."""
    return _sig(b, SIG_FOOTER)


def booking_sig_variants(b: dict[str, Any]) -> list[str]:
    """Die heutige Signatur und, falls abweichend, die der Version bis 0.17.0 (für den Abgleich mit gemerkten gelöschten Umsätzen)."""
    new, old = _sig(b, SIG_FOOTER), _sig(b, SIG_FOOTER_V0)
    return [new] if new == old else [new, old]


REF_WORDS = {"eref", "mref", "cred", "svwz", "kref", "abwa", "end2end", "noref", "nonref", "iban", "bic", "kundenreferenz", "mandatsref", "glaeubiger", "id"}
UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "ae", "Ö": "oe", "Ü": "ue", "ẞ": "ss"})
POSSIBLE_DAYS = 3  # so viele Tage dürfen Buchungs- und Wertstellungsdatum zweier Exporte auseinanderliegen (mögliche Dublette)
SIMILAR_OVERLAP = 0.7  # gleicher Tag, gleicher Betrag und so viel Textübereinstimmung: derselbe Umsatz aus anderem Export (T-110)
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


MAX_SPLITS = 20


def booking_shares(b: dict[str, Any]) -> list[dict[str, Any]]:
    """Anteile eines Umsatzes für die Auswertung (T-065): ohne Aufteilung genau ein Anteil (Betrag, Kategorie, Posten des Umsatzes),
    mit Aufteilung je Teil (Betrag, Kategorie, kein Posten). Alle Auswertungen nach Kategorie lesen nur darüber."""
    parts = b.get("splits")
    if not parts:
        return [{"amount": b["amount"], "category": b.get("category"), "item": b.get("item")}]
    return [{"amount": p["amount"], "category": p.get("category"), "item": p.get("item") or None, "contract": p.get("contract") or ""} for p in parts]


def item_parts(b: dict[str, Any]) -> list[tuple[str, float]]:
    """(Posten-ID, Betrag mit Vorzeichen) je Anteil mit Fixposten: der Posten des Umsatzes oder die Posten der Teile einer Aufteilung (T-142)."""
    if b.get("splits"):
        return [(p["item"], float(p["amount"])) for p in b["splits"] if p.get("item")]
    return [(b["item"], float(b["amount"]))] if b.get("item") else []


def item_view(bks: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Umsätze, die einem Fixposten zugeordnet sind, als Liste einfacher Umsätze: ein Eintrag je Anteil (Teile einer Aufteilung mit Posten
    sind eigene Einträge mit Betrag und Posten des Teils). Für Ist, Kalender, Hinweise und Prognose (T-142)."""
    out = []
    for b in bks.values():
        if b.get("splits"):
            for iid, amount in item_parts(b):
                out.append({**{k: v for k, v in b.items() if k != "splits"}, "item": iid, "amount": amount})
        elif b.get("item"):
            out.append(b)
    return out


def _cents(x: Any) -> int:
    return int(round(float(x) * 100))


def plan_split(b: dict[str, Any], parts: list[dict[str, Any]], categories: dict[str, dict[str, Any]], items: dict[str, dict[str, Any]] | None = None,
               collective: bool = False) -> list[dict[str, Any]]:
    """Prüft eine Aufteilung und gibt die Teile für das Feld `splits` zurück; wirft ValueError mit verständlichem Text.
    Regeln (T-065): 2 bis 20 Teile, kein Teil mit Betrag 0, nur bekannte Kategorien, Summe (in ganzen Cent) gleich dem Umsatzbetrag,
    keine Umbuchung und kein Umsatz mit Fixposten. Gemischte Vorzeichen (Rabatt, Pfand) sind erlaubt.
    T-142: Ein Teil darf einen Fixposten (`item`, muss existieren) und eine Vertragsnummer (`contract`) tragen. Bei einer Sammelabbuchung
    (`collective`) darf der Umsatz schon einen Fixposten haben; er wird durch die Posten der Teile ersetzt."""
    if b.get("kind") == "transfer":
        raise ValueError("Umbuchungen lassen sich nicht aufteilen")
    if b.get("item") and not collective:
        raise ValueError("Umsätze mit Fixposten lassen sich nicht aufteilen (zuerst den Fixposten lösen)")
    if not isinstance(parts, list) or len(parts) < 2:
        raise ValueError("Eine Aufteilung braucht mindestens 2 Teile")
    if len(parts) > MAX_SPLITS:
        raise ValueError(f"Höchstens {MAX_SPLITS} Teile erlaubt")
    out: list[dict[str, Any]] = []
    total = 0
    for n, p in enumerate(parts, 1):
        cents = _cents(p.get("amount", 0))
        if cents == 0:
            raise ValueError(f"Teil {n}: Betrag darf nicht 0 sein")
        if p.get("category") not in categories:
            raise ValueError(f"Teil {n}: Kategorie unbekannt")
        total += cents
        part = {"id": f"s{n}", "amount": cents / 100, "category": p["category"], "note": str(p.get("note") or "")[:120]}
        if p.get("item"):
            if items is not None and p["item"] not in items:
                raise ValueError(f"Teil {n}: Fixposten unbekannt")
            part["item"] = p["item"]
        if p.get("contract"):
            part["contract"] = " ".join(str(p["contract"]).split())[:40]
        out.append(part)
    if total != _cents(b["amount"]):
        diff = (total - _cents(b["amount"])) / 100
        raise ValueError(f"Die Teile ergeben {total / 100:.2f} statt {b['amount']:.2f} (Differenz {diff:+.2f})")
    return out


def amazon_keyword(title: str) -> str:
    """Vorschlag für den Suchtext einer Amazon-Regel (T-159): das erste Wort des Artikelnamens mit mindestens 4 Buchstaben (ohne Zahlen).
    Meist ist das die Marke oder die Produktart; der Nutzer kürzt oder ändert es im Regelformular."""
    for w in fold(title).split():
        if len(w) >= 4 and w.isalpha():
            return w[:30]
    return fold(title)[:30].strip()


def suggest_rule(bookings: dict[str, dict[str, Any]], rules: dict[str, dict[str, Any]], bid: str) -> dict[str, Any] | None:
    """Regelvorschlag nach einer manuellen Zuordnung (T-005): "Wenn der Text <Gegenseite> enthält, dann <Kategorie/Posten>".
    Kein Vorschlag (None), wenn der Umsatz keine Zuordnung oder keine brauchbare Gegenseite hat, eine Umbuchung ist, es keine weiteren
    Umsätze mit dieser Gegenseite gibt oder eine gleiche Regel schon besteht. `aenderbar`: so viele weitere Umsätze hätten eine andere
    Zuordnung (von Hand gesetzte zählen nie mit); `beispiele`: bis zu drei davon."""
    b = bookings.get(bid)
    if not b or b.get("kind") == "transfer" or b.get("splits"):
        return None
    cat, item = b.get("category"), b.get("item")
    parts = (b.get("amazon") or {}).get("parts") or []
    if parts:  # Amazon-Umsatz (T-159): Regel auf den Artikelnamen, nicht auf die Gegenseite (die steht bei allen Amazon-Umsätzen gleich)
        pattern = amazon_keyword(parts[0].get("title", ""))
        if not (cat or item) or len(pattern) < 3:
            return None
        for r in rules.values():
            same = pattern in {fold(p) for p in (r.get("pattern") or "").split("|")}
            if not r.get("archived") and r.get("pattern_in") == "amazon" and same and (r.get("category") or None) == (cat or None):
                return None
        neg = b["amount"] < 0
        similar = [(i, x) for i, x in bookings.items() if i != bid and (x["amount"] < 0) == neg and x.get("kind") != "transfer" and pattern in _scope_text(x, "amazon")]
        if not similar:
            return None
        change = [x for _, x in similar if not x.get("locked") and ((x.get("category") or None, x.get("item") or None) != (cat or None, item or None))]
        change.sort(key=lambda x: x["date"], reverse=True)
        return {"pattern": pattern, "pattern_in": "amazon", "category": cat, "item": item, "sign": "out" if neg else "in", "aehnliche": len(similar), "aenderbar": len(change),
                "beispiele": [{"date": x["date"], "amount": x["amount"], "text": " · ".join(p.get("title", "") for p in x["amazon"]["parts"])[:60]} for x in change[:3]]}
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


LEARN_DEFAULT = 3  # Standardschwelle: so viele gleiche Zuordnungen braucht ein Vorschlag (0 = aus)
LEARN_MIN_SHARE = 0.8  # so groß muss der Anteil der häufigsten Zuordnung an allen Zuordnungen der Gegenseite sein


def _auto_assigned(x: dict[str, Any]) -> bool:
    """Nur automatisch zugeordnet (Auffangkategorie, Regel "keine Regel", nicht gesperrt): gilt wie ein offener Umsatz (T-085)."""
    return not x.get("locked") and x.get("rule") == "keine Regel"


def learn_suggestions(bookings: dict[str, dict[str, Any]], rules: dict[str, dict[str, Any]], threshold: int = LEARN_DEFAULT,
                      min_share: float = LEARN_MIN_SHARE) -> list[dict[str, Any]]:
    """Kategorievorschläge aus bisherigen Zuordnungen (T-031, ohne KI, nur lokal gezählt).

    Wurde dieselbe Gegenseite (gleiche Richtung Einnahme/Ausgabe) mindestens `threshold`-mal gleich zugeordnet und macht diese Zuordnung
    mindestens `min_share` aller Zuordnungen der Gegenseite aus, und gibt es noch nicht zugeordnete Umsätze dieser Gegenseite, entsteht ein
    Vorschlag: Muster, Ziel (Kategorie oder Posten), `treffer` (bisherige gleiche Zuordnungen), `gesamt` (alle Zuordnungen der Gegenseite),
    `offen` (so viele Umsätze würde er betreffen) und bis zu drei `beispiele`. Wendet nichts an; Umbuchungen, aufgeteilte Umsätze und
    gesperrte Umsätze zählen nicht; als offen gilt auch ein ungesperrter Umsatz mit nur der Auffangkategorie (Regel "keine Regel"), er zählt nicht als Zuordnung (T-085); mit threshold 0 oder weniger gibt es keine Vorschläge. Eine gleiche aktive Regel unterdrückt ihn."""
    if threshold <= 0:
        return []
    groups: dict[tuple[str, bool], dict[tuple[Any, Any], int]] = defaultdict(lambda: defaultdict(int))
    for x in bookings.values():
        if x.get("kind") == "transfer" or x.get("splits") or x.get("amazon"):  # Amazon-Umsätze: die Artikel entscheiden, nicht die Gegenseite (T-159)
            continue
        pat = fold(x.get("counterparty") or "")[:30].strip()
        if len(pat) < 3 or not (x.get("category") or x.get("item")) or _auto_assigned(x):
            continue
        groups[(pat, x["amount"] < 0)][(x.get("category") or None, x.get("item") or None)] += 1
    out: list[dict[str, Any]] = []
    for (pat, neg), targets in groups.items():
        (cat, item), hits = max(targets.items(), key=lambda kv: kv[1])
        total = sum(targets.values())
        if hits < threshold or hits / total < min_share:
            continue
        if any(not r.get("archived") and pat in {fold(p) for p in (r.get("pattern") or "").split("|")}
               and (r.get("category") or None) == cat and (r.get("item") or None) == item for r in rules.values()):
            continue
        open_ = [x for x in bookings.values() if (x["amount"] < 0) == neg and x.get("kind") != "transfer" and not x.get("splits") and not x.get("locked")
                 and (not (x.get("category") or x.get("item")) or _auto_assigned(x)) and pat in text_of(x)]
        if not open_:
            continue
        open_.sort(key=lambda x: x["date"], reverse=True)
        out.append({"pattern": pat, "category": cat, "item": item, "sign": "out" if neg else "in", "treffer": hits, "gesamt": total, "offen": len(open_),
                    "beispiele": [{"date": x["date"], "amount": x["amount"], "text": (x.get("counterparty") or x.get("purpose") or "")[:40]} for x in open_[:3]]})
    out.sort(key=lambda v: (-v["offen"], -v["treffer"], v["pattern"]))
    return out


PROCESSOR = re.compile(r"payment|payone|paypal|adyen|sumup|stripe|klarna|worldline|concardis|nexi|vr pay|sg vr", re.I)
SUGGEST_LIMIT = 15


def _group_pattern(b: dict[str, Any]) -> str:
    """Suchmuster für die Gegenseite (T-107). Zahlungsdienstleister (Händler nur im Verwendungszweck) liefern das Muster aus den ersten Wörtern des Zwecks."""
    name = fold(b.get("counterparty") or "")
    if PROCESSOR.search(name) or len(name) < 3:
        words = [w for w in fold(b.get("purpose") or "").split() if not any(c.isdigit() for c in w) and len(w) >= 3 and w not in REF_WORDS]
        return " ".join(words[:2])[:30].strip()
    return name[:30].strip()


def import_suggestions(existing: dict[str, dict[str, Any]], new: list[dict[str, Any]], rules: dict[str, dict[str, Any]],
                       items: dict[str, dict[str, Any]], limit: int = SUGGEST_LIMIT) -> list[dict[str, Any]]:
    """Vorschläge/Fragen für die neuen, noch nicht zugeordneten Umsätze eines Imports (T-107), gruppiert nach Gegenseite. Schreibt nichts, ohne KI.

    `new` sind die Umsätze aus `plan_import` (Feld `rule` == "keine Regel" = offen). Je Gruppe: `pattern`, `sign` (out/in), `anzahl`, `summe`,
    `beispiele` und ein Vorschlag (`quelle`): "gelernt" (diese Gegenseite wurde bisher gleich zugeordnet, `treffer` von `gesamt`), "erstattung"
    (Einnahme von einer Gegenseite, die sonst nur Ausgaben hat: Vorschlag ist die Ausgabenkategorie, die Erstattung mindert sie), "posten" (ein Fixposten
    mit gleichem Betrag in der Historie) oder None (nur Frage, Kategorie wählen). Gruppen mit der meisten Wirkung zuerst, höchstens `limit`."""
    known: dict[tuple[str, bool], dict[tuple[Any, Any], int]] = defaultdict(lambda: defaultdict(int))
    for x in existing.values():
        if x.get("kind") == "transfer" or x.get("splits") or _auto_assigned(x) or not (x.get("category") or x.get("item")):
            continue
        pat = _group_pattern(x)
        if len(pat) >= 3:
            known[(pat, x["amount"] < 0)][(x.get("category") or None, x.get("item") or None)] += 1
    item_amounts: dict[str, list[float]] = defaultdict(list)
    for x in existing.values():
        if x.get("item") and not x.get("splits"):
            item_amounts[x["item"]].append(x["amount"])
    groups: dict[tuple[str, bool], dict[str, Any]] = {}
    for b in new:
        if b.get("kind") == "transfer" or b.get("item") or b.get("rule") != "keine Regel":
            continue
        pat = _group_pattern(b)
        if len(pat) < 3:
            continue
        g = groups.setdefault((pat, b["amount"] < 0), {"pattern": pat, "sign": "out" if b["amount"] < 0 else "in", "anzahl": 0, "summe": 0.0, "beispiele": [], "_amounts": []})
        g["anzahl"] += 1
        g["summe"] = round(g["summe"] + b["amount"], 2)
        g["_amounts"].append(b["amount"])
        if len(g["beispiele"]) < 3:
            g["beispiele"].append({"date": b["date"], "amount": b["amount"], "text": (b.get("counterparty") or b.get("purpose") or "")[:40]})
    out: list[dict[str, Any]] = []
    for (pat, neg), g in groups.items():
        amounts = g.pop("_amounts")
        g.update({"quelle": None, "category": None, "item": None, "treffer": 0, "gesamt": 0})
        targets = known.get((pat, neg))
        if targets:
            (cat, item), hits = max(targets.items(), key=lambda kv: kv[1])
            g.update(quelle="gelernt", category=cat, item=item, treffer=hits, gesamt=sum(targets.values()))
        elif not neg and known.get((pat, True)):
            (cat, item), hits = max(known[(pat, True)].items(), key=lambda kv: kv[1])
            g.update(quelle="erstattung", category=cat, item=item, treffer=hits, gesamt=sum(known[(pat, True)].values()))
        else:
            for iid, vals in item_amounts.items():
                it = items.get(iid)
                if it and not it.get("archived") and len(vals) >= 2 and all(any(abs(a - v) <= max(0.5, abs(v) * 0.02) for v in vals) for a in amounts):
                    g.update(quelle="posten", item=iid, category=None, treffer=len(vals), gesamt=len(vals))
                    break
        if any(not r.get("archived") and pat in {fold(p) for p in (r.get("pattern") or "").split("|")} for r in rules.values()):
            continue  # es gibt schon eine Regel mit diesem Muster; sie hat (noch) nicht gegriffen, der Nutzer pflegt sie selbst
        out.append(g)
    out.sort(key=lambda v: (-v["anzahl"], -abs(v["summe"]), v["pattern"]))
    return out[:limit]


def suggest_transfers(bookings: dict[str, dict[str, Any]], accounts: dict[str, dict[str, Any]], days: int = 3) -> list[dict[str, Any]]:
    """Mögliche Umbuchungen zwischen eigenen Konten (T-107): gleicher Betrag mit Gegenvorzeichen, höchstens `days` Tage auseinander, zwei verschiedene
    Konten, beide Umsätze weder gesperrt noch schon Umbuchung. Jeder Umsatz gehört zu höchstens einem Paar. Schreibt nichts."""
    cand = [(i, b) for i, b in bookings.items() if b.get("kind") != "transfer" and not b.get("locked") and not b.get("splits") and b.get("own_account") in accounts]
    cand.sort(key=lambda x: x[1]["date"])
    used: set[str] = set()
    out: list[dict[str, Any]] = []
    for i, b in cand:
        if i in used or b["amount"] >= 0:
            continue
        d0 = date.fromisoformat(b["date"])
        best = None
        for j, c in cand:
            if j in used or j == i or c["amount"] <= 0 or c["own_account"] == b["own_account"] or abs(c["amount"] + b["amount"]) > 0.004:
                continue
            gap = abs((date.fromisoformat(c["date"]) - d0).days)
            if gap <= days and (best is None or gap < best[0]):
                best = (gap, j, c)
        if best:
            used |= {i, best[1]}
            out.append({"von": i, "nach": best[1], "betrag": abs(b["amount"]), "datum": b["date"], "von_konto": b["own_account"], "nach_konto": best[2]["own_account"],
                        "text": (b.get("counterparty") or b.get("purpose") or "")[:40]})
    return out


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
    gone_keys = {d.get("key") for d in (deleted or []) if d.get("key")}
    gone_sigs: dict[str, int] = defaultdict(int)  # nur für diesen Lauf heruntergezählt, der gemerkte Bestand bleibt unverändert
    for d in deleted or []:
        if d.get("sig"):
            gone_sigs[d["sig"]] += 1
    skipped: list[dict[str, Any]] = []

    def skip(nb: dict[str, Any], reason: str) -> None:
        skipped.append({"date": nb["date"], "amount": nb["amount"], "text": (nb.get("counterparty") or nb.get("purpose") or "")[:40], "reason": reason})

    manual = {i: b for i, b in existing.items() if b.get("source") == "manual" and not b.get("merged")}
    # vorhandene Bank-Umsätze mit normalisiertem Text (T-059); `used`: schon einem neuen Umsatz zugeordnet
    pool = [{"id": i, "b": b, "own": b.get("own_account"), "tok": text_tokens(b), "nsig": norm_sig(b), "sig": booking_sig(b), "used": False, "sig_used": False}
            for i, b in existing.items() if b.get("source") == "bank"]
    by_key: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_sig: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in pool:
        by_key[p["b"].get("key")].append(p)
        by_sig[p["sig"]].append(p)
    possible: list[dict[str, Any]] = []
    assign: dict[str, str] = {}  # vorhandener Umsatz ohne Konto -> Konto (T-081), beim erneuten Import des Auszugs

    def compat(p: dict[str, Any], own: str | None) -> bool:
        """Kann der vorhandene Umsatz derselbe sein? Nur, wenn kein Konto bekannt ist oder es dasselbe Konto ist (T-081)."""
        return p["own"] is None or own is None or p["own"] == own

    def pick(cands: list[dict[str, Any]], own: str | None, flag: str | None = None) -> dict[str, Any] | None:
        ok = [p for p in cands if compat(p, own) and not (flag and p[flag])]
        return min(ok, key=lambda p: p["own"] is None) if ok else None  # gleiches Konto vor "ohne Konto"

    def claim(p: dict[str, Any], own: str | None) -> bool:
        """Ein bereits vorhandener Umsatz ohne Konto bekommt das Konto des erneut importierten Auszugs."""
        if own and p["own"] is None:
            p["own"] = own
            assign[p["id"]] = own
            stats["konto_ergaenzt"] += 1
            return True
        return False

    def take(nb: dict[str, Any], nsig: str) -> None:
        """Merkt, dass ein vorhandener Umsatz zu `nb` gehört (bevorzugt mit gleichem Text), damit er nicht noch einmal als mögliche Dublette zählt."""
        same = [p for p in pool if not p["used"] and compat(p, nb.get("own_account")) and p["b"]["date"] == nb["date"] and abs(p["b"]["amount"] - nb["amount"]) < 0.005]
        hit = next((p for p in same if p["nsig"] == nsig), same[0] if same else None)
        if hit:
            hit["used"] = True

    add: list[dict[str, Any]] = []
    remove: list[str] = []
    stats = defaultdict(int)
    for nb in new:
        sig = booking_sig(nb)
        nsig = norm_sig(nb)
        own = nb.get("own_account")
        by_account = pick(by_key.get(nb["key"], []), own)
        if by_account is not None:
            by_account["sig_used"] = by_account["used"] = True
            added = claim(by_account, own)
            stats["duplikate"] += 1
            stats["duplikate_kennung"] += 1
            skip(nb, "bereits vorhanden (gleiche Kennung" + (", Konto ergänzt)" if added else ")"))
            continue
        if own and any(p["own"] and p["own"] != own for p in by_key.get(nb["key"], [])):
            stats["gleich_anderes_konto"] += 1  # derselbe Umsatz liegt schon auf einem anderen Konto: wird als eigener Umsatz dieses Kontos angelegt
        hit = pick(by_sig.get(sig, []), own, "sig_used")
        if hit is not None:  # gleicher Umsatz, nur der Zweck-Text weicht am Ende ab (z. B. Seitenkopf im PDF)
            hit["sig_used"] = True
            take(nb, nsig)
            added = claim(hit, own)
            stats["duplikate"] += 1
            stats["duplikate_umsatz"] += 1
            skip(nb, "bereits vorhanden (gleicher Umsatz" + (", Konto ergänzt)" if added else ")"))
            continue
        same_text = next((p for p in pool if not p["used"] and p["nsig"] == nsig and compat(p, own)), None)
        if same_text:  # gleicher Tag, Betrag und Text, nur anders geschrieben oder mit anderer Referenz (T-059)
            same_text["used"] = True
            added = claim(same_text, own)
            stats["duplikate"] += 1
            stats["duplikate_text"] += 1
            skip(nb, "bereits vorhanden (gleicher Umsatz, Text anders geschrieben" + (", Konto ergänzt)" if added else ")"))
            continue
        ntok = text_tokens(nb)
        similar = max(
            ((text_overlap(ntok, p["tok"]), p) for p in pool
             if not p["used"] and compat(p, own) and p["b"]["date"] == nb["date"] and abs(p["b"]["amount"] - nb["amount"]) < 0.005),
            key=lambda x: x[0], default=(0.0, None))
        if similar[1] is not None and similar[0] >= SIMILAR_OVERLAP:  # derselbe Umsatz aus einem anderen Format (Export statt Auszug, T-110)
            similar[1]["used"] = True
            added = claim(similar[1], own)
            stats["duplikate"] += 1
            stats["duplikate_aehnlich"] += 1
            skip(nb, "bereits vorhanden (gleicher Tag und Betrag, ähnlicher Text" + (", Konto ergänzt)" if added else ")"))
            continue
        gone_hit = next((v for v in booking_sig_variants(nb) if gone_sigs[v] > 0), None)  # auch Signaturen der Version bis 0.17.0 (T-067)
        if nb["key"] in gone_keys or gone_hit:  # von dir gelöscht: nicht wieder anlegen
            if gone_hit:
                gone_sigs[gone_hit] -= 1
            stats["geloescht_uebersprungen"] += 1
            skip(nb, "von dir gelöscht")
            continue
        rec = {k: v for k, v in nb.items() if k not in ("datei", "own_iban")}
        rec.update({"source": "bank", "locked": False, "posted": False, "note": ""})
        if not rec.get("own_account"):
            rec.pop("own_account", None)
        d0 = date.fromisoformat(nb["date"])
        # mögliche Dublette: gleicher Betrag, Datum höchstens POSSIBLE_DAYS auseinander, ähnlicher Text. Wird importiert, aber ausgewiesen (T-059).
        near = [
            (text_overlap(ntok, p["tok"]), p) for p in pool
            if not p["used"] and compat(p, own) and abs(p["b"]["amount"] - nb["amount"]) < 0.005 and abs((date.fromisoformat(p["b"]["date"]) - d0).days) <= POSSIBLE_DAYS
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
                and (m.get("own_account") is None or own is None or m.get("own_account") == own)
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
            if m.get("splits"):  # Aufteilung bleibt beim Zusammenführen erhalten (gleicher Betrag, T-065)
                rec["splits"], rec["category"], rec["item"], rec["locked"], rec["rule"] = m["splits"], None, None, True, "aufgeteilt"
            remove.append(mid)
            stats["manuell_zugeordnet"] += 1
        stats["neu"] += 1
        stats["umbuchungen"] += rec["kind"] == "transfer"
        stats["posten"] += bool(rec["item"])
        add.append(rec)
    return {"add": add, "remove": remove, "stats": dict(stats), "skipped": skipped, "possible": possible, "assign": assign}


def assign_accounts(
    new: list[dict[str, Any]],
    statements: Any,
    accounts: dict[str, dict[str, Any]],
    file_accounts: dict[str, str] | None = None,
    account: str | None = None,
) -> dict[str, Any]:
    """Ordnet die Umsätze einer Importdatei den Konten zu (T-081) und setzt `own_account` an jedem Umsatz (soweit bekannt).

    Reihenfolge: Auswahl je Datei (`file_accounts`), sonst gemeinsames Konto (`account`), sonst Erkennung über die eigene IBAN im Auszug
    (CAMT.053/MT940) gegen die Kontonummer der Konten. Rückgabe: files (je Datei: datei, account, how = "gewählt"/"erkannt"/None, anzahl,
    own_iban) und missing (Dateien ohne Konto). Wirft ValueError bei unbekanntem Konto."""
    file_accounts = file_accounts or {}
    for aid in [*file_accounts.values(), *([account] if account else [])]:
        if aid not in accounts:
            raise ValueError("Konto unbekannt")
    by_iban = {norm_iban(a.get("number")): aid for aid, a in accounts.items() if not a.get("archived") and norm_iban(a.get("number"))}
    hints = {str(s.get("datei") or ""): s.get("own_iban") for s in (statements if isinstance(statements, list) else []) if isinstance(s, dict)}
    files: dict[str, dict[str, Any]] = {}
    for name in hints:
        files[name] = {"datei": name, "account": None, "how": None, "anzahl": 0, "own_iban": hints[name]}
    for b in new:
        name = str(b.get("datei") or "")
        f = files.setdefault(name, {"datei": name, "account": None, "how": None, "anzahl": 0, "own_iban": None})
        f["anzahl"] += 1
        aid, how = file_accounts.get(name), "gewählt"
        if not aid and account:
            aid = account
        if not aid:
            iban = norm_iban(b.get("own_iban") or hints.get(name))
            aid, how = by_iban.get(iban), "erkannt"
        if aid:
            b["own_account"] = aid
            f["account"], f["how"] = aid, (how if f["how"] in (None, how) else "gemischt")
    return {"files": [f for f in files.values() if f["anzahl"]], "missing": [f["datei"] for f in files.values() if f["anzahl"] and f["account"] is None]}


def plan_balances(
    statements: Any,
    files: list[dict[str, Any]],
    accounts: dict[str, dict[str, Any]],
    balances: dict[str, dict[str, float]],
) -> list[dict[str, Any]]:
    """Kontostände aus den Endsalden der Auszüge (T-106): je Auszug mit Konto und Endsaldo ein Stand zum Enddatum.

    Verbindlichkeiten (`liability`) führen die Schuld als positiven Betrag, daher dreht sich das Vorzeichen. `prev` ist der bisherige Stand am
    selben Tag (wird überschrieben) oder None. Auszüge ohne Konto setzen nichts. Mehrere Auszüge je Konto liefern je einen Stand;
    der aktuelle Stand bleibt der mit dem spätesten Datum, weil die Stände nach Datum geführt werden."""
    acc_of = {f["datei"]: f.get("account") for f in files if f.get("account")}
    out: list[dict[str, Any]] = []
    for s in statements if isinstance(statements, list) else []:
        if not isinstance(s, dict):
            continue
        aid = acc_of.get(str(s.get("datei") or ""))
        end, day = s.get("endsaldo"), s.get("bis")
        if not aid or aid not in accounts or end is None or not day or not isinstance(end, (int, float)):
            continue
        value = round(-end if accounts[aid].get("liability") else end, 2)
        out.append({"account": aid, "date": day, "value": value, "prev": balances.get(aid, {}).get(day), "datei": s.get("datei")})
    out.sort(key=lambda x: (x["account"], x["date"]))
    return out


def changed_balances(stands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Stände aus `plan_balances`, die etwas ändern (T-127): am Tag noch kein Stand vorhanden oder ein anderer Wert."""
    return [s for s in stands if s.get("prev") is None or abs(float(s["prev"]) - float(s["value"])) > 0.004]


def in_account(b: dict[str, Any], account: str | None) -> bool:
    """Gehört der Umsatz zur Kontoauswahl? None = alle, "-" = ohne Konto, sonst Konto-ID (T-081)."""
    if account is None:
        return True
    own = b.get("own_account") or None
    return own is None if account == "-" else own == account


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
        elif not b.get("rule"):
            b["rule"] = c["rule"]  # Zuordnung gleich geblieben, aber noch ohne Regelvermerk (z. B. manueller Umsatz mit Auffangkategorie, T-085)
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
    for b in item_view(bookings):  # auch Teile einer Sammelabbuchung mit Posten (T-142)
        iid = b.get("item")
        if not iid or iid not in items:
            continue
        amount = b["amount"] if items[iid].get("direction") == "income" else -b["amount"]
        out[f'{iid}|{b["date"][:7]}'] += amount
    return {k: round(v, 2) for k, v in out.items()}


def month_overview(bookings: dict[str, dict[str, Any]], ym: str, account: str | None = None) -> dict[str, Any]:
    """Alle Einnahmen und Ausgaben des Monats.

    Einnahmen: Festeinnahmen (Umsatz mit Posten, Betrag > 0, z. B. Gehalt, Rente, Solar-Vergütung) und sonstige Einnahmen (ohne Posten).
    Ausgaben: Fixposten (Umsatz mit Posten, Betrag < 0) und laufende Ausgaben (ohne Posten). Umbuchungen zwischen eigenen Konten
    zählen nicht dazu, sie stehen getrennt. saldo = Einnahmen - Ausgaben; saldo_nach_umbuchungen = saldo - abgehend + eingehend
    (= Veränderung des Kontos, auf dem importiert wird).
    `account` (T-081): None = alle Konten, "-" = Umsätze ohne Konto, sonst die Konto-ID (Feld `own_account` des Umsatzes).
    """
    by_cat: dict[str, dict[str, float]] = defaultdict(lambda: {"sum": 0.0, "count": 0})
    by_income: dict[str, dict[str, float]] = defaultdict(lambda: {"sum": 0.0, "count": 0})
    v = {"variable_expense": 0.0, "other_income": 0.0, "fixed_income": 0.0, "fixed_expense": 0.0, "transfers_out": 0.0, "transfers_in": 0.0,
         "unassigned": 0, "count": 0}
    for b in bookings.values():
        if b["date"][:7] != ym or not in_account(b, account):
            continue
        v["count"] += 1
        if b.get("kind") == "transfer":
            v["transfers_out" if b["amount"] < 0 else "transfers_in"] += abs(b["amount"])
            continue
        if b.get("item"):
            if b["amount"] < 0:
                v["fixed_expense"] -= b["amount"]
            else:
                v["fixed_income"] += b["amount"]
                e = by_income[f'item:{b["item"]}']
                e["sum"] += b["amount"]
                e["count"] += 1
            continue
        sign = -1 if b["amount"] < 0 else 1
        if b["amount"] < 0:
            fixed_part = sum(-a for _, a in item_parts(b) if a < 0)  # Teile einer Sammelabbuchung mit Posten (T-142)
            v["fixed_expense"] += fixed_part
            v["variable_expense"] -= b["amount"] + fixed_part
        else:
            v["other_income"] += b["amount"]
        for sh in booking_shares(b):  # aufgeteilte Umsätze zählen je Teil (T-065); die Monatssumme bleibt gleich
            if b["amount"] > 0:
                e = by_income[f'cat:{sh["category"] or "-"}']
                e["sum"] += sh["amount"]
                e["count"] += 1
            c = by_cat[sh["category"] or "-"]
            c["sum"] += sh["amount"] * sign
            c["count"] += 1
        if not b.get("splits") and (not b.get("category") or not b.get("locked") and b.get("rule") == "keine Regel"):
            v["unassigned"] += 1
    v["income_total"] = v["fixed_income"] + v["other_income"]
    v["expense_total"] = v["fixed_expense"] + v["variable_expense"]
    v["balance"] = v["income_total"] - v["expense_total"]
    v["balance_after_transfers"] = v["balance"] - v["transfers_out"] + v["transfers_in"]
    out = {k: round(x, 2) if isinstance(x, float) else x for k, x in v.items()}
    out["by_category"] = {k: {"sum": round(x["sum"], 2), "count": int(x["count"])} for k, x in by_cat.items()}
    out["income_by_source"] = {k: {"sum": round(x["sum"], 2), "count": int(x["count"])} for k, x in by_income.items()}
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
        for sh in booking_shares(b):  # aufgeteilte Umsätze zählen je Teil (T-065)
            cat = categories.get(sh["category"] or "")
            name = cat["name"] if cat else "Ohne Kategorie"
            direction = cat.get("direction") if cat else ("expense" if sh["amount"] < 0 else "income")
            if direction == "income":
                continue
            entry = out.setdefault(category_slug(name), {"name": name, "months": {}})
            ym = b["date"][:7]
            entry["months"][ym] = round(entry["months"].get(ym, 0.0) - sh["amount"], 2)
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
            out[b["date"][:7]] += -b["amount"] - sum(-a for _, a in item_parts(b) if a < 0)  # ohne Teile mit Posten (T-142)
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


def item_activity(items: dict[str, dict[str, Any]], categories: dict[str, dict[str, Any]], bks: dict[str, dict[str, Any]], today: date) -> list[str]:
    """Posten "mit Zuordnung" für die obere Liste im Reiter Posten (T-129), abgeleitet, nichts wird gespeichert.

    Ein Posten gehört dazu, wenn mindestens eines gilt: (1) ein ihm zugeordneter Umsatz liegt in den letzten 12 Monaten (ältere
    Zuordnungen allein reichen nicht), (2) sein Start liegt im laufenden oder nächsten Monat (aktiv geplant), (3) "Ist automatisch"
    (am Posten, sonst an der Kategorie). Gilt für archivierte Posten gleich. Aufgeteilte Umsätze zählen nur mit den Teilen, die einen Posten haben (T-142).
    """
    try:
        cutoff = today.replace(year=today.year - 1)
    except ValueError:  # 29.2.
        cutoff = today.replace(year=today.year - 1, day=28)
    cut = cutoff.isoformat()
    used = {b["item"] for b in item_view(bks) if str(b.get("date", "")) >= cut}
    this_m = f"{today.year:04d}-{today.month:02d}"
    ny, nm = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
    next_m = f"{ny:04d}-{nm:02d}"
    out = []
    for iid, it in items.items():
        auto = it.get("auto_actual")
        if auto is None:
            auto = (categories.get(it.get("category")) or {}).get("auto_actual", False)
        if iid in used or it.get("start") in (this_m, next_m) or auto:
            out.append(iid)
    return out
