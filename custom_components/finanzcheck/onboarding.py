"""Einrichtungshilfe: Starterpaket (Kategorien), Demo-Daten und Checkliste "Erste Schritte".

Reine Logik ohne Home-Assistant-Abhängigkeit (testbar mit einer Attrappe des Stores).

Demo-Daten sind frei erfunden. Alle dabei neu angelegten Einträge werden in ``store.settings["demo"]`` mit ihrer ID
vermerkt; beim Entfernen werden genau diese Einträge gelöscht, nichts anderes. Demo-Daten lassen sich nur in einer leeren
Installation laden. Solange sie aktiv sind, schreibt FinanzCheck keine Langzeitstatistik (siehe ``demo_active``).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from . import bookings as booking_logic

# Datensammlungen des Stores, die Demo-Daten befüllen können (Name im Store -> Schlüssel im Merkzettel)
COLLECTIONS = (
    "categories", "items", "accounts", "depots", "positions", "transactions", "plans", "bookings", "rules",
)
DATA_COLLECTIONS = (*COLLECTIONS, "balances", "prices", "actuals")


def _settings(store: Any) -> dict[str, Any]:
    return getattr(store, "settings", None) or {}


def is_empty(store: Any) -> bool:
    """True, wenn noch keine eigenen Daten angelegt wurden (Einstellungen zählen nicht)."""
    return not any(getattr(store, name, None) for name in DATA_COLLECTIONS)


def demo_active(store: Any) -> bool:
    return bool(_settings(store).get("demo"))


def starter_names() -> list[str]:
    """Namen der Kategorien im Starterpaket (Reihenfolge wie in bookings.CATEGORIES)."""
    return list(booking_logic.CATEGORIES)


def apply_starter(store: Any, names: list[str] | None = None, language: str | None = None) -> dict[str, int]:
    """Legt die Kategorien des Starterpakets an (deutsch oder englisch benannt). Vorhandene Kategorien bleiben unverändert."""
    canon = [booking_logic.canonical_category(n) for n in (names if names is not None else starter_names())]
    unknown = [n for n, c in zip(names or [], canon) if c is None]
    if unknown:
        raise ValueError("Unbekannte Kategorie im Starterpaket: " + ", ".join(unknown))
    wanted = canon
    if language:
        store.set_language(language)
    before = len(store.categories)
    for name in wanted:
        store.category_by_name(name)
    created = len(store.categories) - before
    return {"angelegt": created, "vorhanden": len(wanted) - created}


def dismiss(store: Any, dismissed: bool = True) -> None:
    """Blendet die Checkliste "Erste Schritte" aus (oder wieder ein)."""
    if dismissed:
        store.settings["onboarding_dismissed"] = True
    else:
        store.settings.pop("onboarding_dismissed", None)
    store.save()


def status(store: Any) -> dict[str, Any]:
    """Zustand für das Panel: leere Installation, Demo, Checkliste."""
    have = lambda name: bool(getattr(store, name, None))  # noqa: E731 - Attrappen im Test haben nicht alle Sammlungen
    steps = [
        {"key": "categories", "label": "Kategorien anlegen (Starterpaket oder eigene)", "done": have("categories"), "tab": "items"},
        {"key": "accounts", "label": "Konten mit aktuellem Stand eintragen", "done": have("accounts"), "tab": "accounts"},
        {"key": "items", "label": "Feste Posten anlegen (Miete, Gehalt, Versicherungen …)", "done": have("items"), "tab": "items"},
        {"key": "bookings", "label": "Kontoumsätze importieren (PDF oder CSV) oder Ausgaben von Hand erfassen", "done": have("bookings"), "tab": "bookings"},
        {"key": "depot", "label": "Depot und Positionen anlegen (optional)", "done": have("depots") or have("positions"), "tab": "depot"},
        {"key": "prices", "label": "Kurse abrufen (optional)", "done": have("prices"), "tab": "tools"},
    ]
    return {
        "empty": is_empty(store),
        "demo": demo_active(store),
        "dismissed": bool(_settings(store).get("onboarding_dismissed")),
        "steps": steps,
        "starter_count": len(booking_logic.CATEGORIES),
    }


# ---------------------------------------------------------------- Demo-Daten (erfunden)

def _ym(day: date) -> str:
    return day.strftime("%Y-%m")


def _month_start(day: date, back: int) -> date:
    y, m = day.year, day.month - back
    while m < 1:
        y, m = y - 1, m + 12
    return date(y, m, 1)


# Texte der Demo-Daten (deutsch, englisch)
DEMO_TEXT = {
    "wohnen": ("Wohnen", "Housing"), "miete": ("Miete (Demo)", "Rent (demo)"), "strom": ("Strom Abschlag (Demo)", "Electricity advance (demo)"),
    "haftpflicht": ("Haftpflicht (Demo)", "Liability insurance (demo)"), "gehalt": ("Gehalt (Demo)", "Salary (demo)"),
    "giro": ("Demo-Girokonto", "Demo checking account"), "tages": ("Demo-Tagesgeld", "Demo savings account"), "bank": ("Beispielbank", "Example Bank"),
    "kind_giro": ("Girokonto", "Checking account"), "kind_tages": ("Tagesgeld", "Savings account (instant access)"),
    "depot": ("Demo-Depot", "Demo depot"), "pos": ("Demo Welt-Fonds", "Demo world fund"), "fonds": ("Fonds", "Fund"),
    "s1": ("Supermarkt Beispiel", "Example Supermarket"), "s2": ("Tankstelle Beispiel", "Example Gas Station"),
    "s3": ("Pizzeria Beispiel", "Example Pizzeria"), "s4": ("Wochenmarkt Beispiel", "Example Market"),
}


def apply_demo(store: Any, today: date, language: str | None = None) -> dict[str, int]:
    """Lädt erfundene Beispieldaten (deutsch oder englisch). Nur in einer leeren Installation erlaubt."""
    if demo_active(store):
        raise ValueError("Die Demo-Daten sind schon geladen.")
    if not is_empty(store):
        raise ValueError("Demo-Daten lassen sich nur in einer leeren Installation laden, damit nichts vermischt wird.")
    if language:
        store.set_language(language)
    en = 1 if booking_logic.is_english(store.settings.get("language")) else 0
    tx = lambda key: DEMO_TEXT[key][en]  # noqa: E731
    before = {name: set(getattr(store, name)) for name in COLLECTIONS}
    before_bal, before_prices = set(store.balances), set(store.prices)
    meta: dict[str, Any] = {"since": today.isoformat(), "pnl_start_before": store.settings.get("pnl_start")}

    for name in ("Gehalt", "Energie", "Lebensmittel", "Mobilität", "Restaurant und Freizeit", "Versicherungen"):
        store.category_by_name(name)
    wohnen = store.add_category(name=tx("wohnen"), direction="expense", icon="mdi:home")
    start = _ym(_month_start(today, 6))
    cat = store.category_by_name
    store.add_item(850.0, start, name=tx("miete"), category=wohnen, direction="expense", rhythm={"every": 1},
                   due_day=1, start=start, auto_actual=True)
    store.add_item(85.0, start, name=tx("strom"), category=cat("Energie"), direction="expense",
                   rhythm={"every": 1}, due_day=15, start=start, auto_actual=True)
    store.add_item(312.0, start, name=tx("haftpflicht"), category=cat("Versicherungen"), direction="expense",
                   rhythm={"every": 12, "from": _ym(_month_start(today, 4))}, due_day=1, start=start, auto_actual=True)
    store.add_item(2800.0, start, name=tx("gehalt"), category=cat("Gehalt"), direction="income",
                   rhythm={"every": 1}, due_day="end", start=start, auto_actual=True)

    # Konten mit Verlauf
    giro = store.add_account(name=tx("giro"), bank=tx("bank"), owner="Anna Mustermann", kind=tx("kind_giro"))
    tages = store.add_account(name=tx("tages"), bank=tx("bank"), owner="Anna Mustermann", kind=tx("kind_tages"))
    for back, g, t in ((6, 2100.0, 6000.0), (5, 2350.0, 6400.0), (4, 2200.0, 6800.0), (3, 2600.0, 7200.0),
                       (2, 2450.0, 7600.0), (1, 2900.0, 8000.0), (0, 3150.0, 8400.0)):
        day = (_month_start(today, back) + timedelta(days=14)) if back else today
        if day > today:
            day = today
        store.set_balance(giro, day.isoformat(), g)
        store.set_balance(tages, day.isoformat(), t)

    # Depot mit zwei Käufen und einem Kursverlauf (ohne ISIN: es werden keine Kurse aus dem Internet abgerufen)
    depot = store.add_depot(name=tx("depot"), owners=["Anna Mustermann"], kind="Depot", bank=tx("bank"))
    pos = store.add_position(name=tx("pos"), depot=depot, asset_class=tx("fonds"), owner="Anna Mustermann")
    store.add_transaction(position=pos, date=(today - timedelta(days=180)).isoformat(), side="buy", units=20.0,
                          price=75.0, fees=0.0, note="Demo")
    store.add_transaction(position=pos, date=(today - timedelta(days=90)).isoformat(), side="buy", units=10.0,
                          price=82.5, fees=0.0, note="Demo")
    for back, price in ((180, 75.0), (150, 77.2), (120, 79.0), (90, 82.5), (60, 81.0), (30, 85.4), (0, 88.1)):
        store.set_price(pos, (today - timedelta(days=back)).isoformat(), price)
    store.set_pnl_start((today - timedelta(days=200)).isoformat())

    # Ein paar Umsätze (manuell) in den letzten zwei Monaten
    samples = ((tx("s1"), 64.35, "Lebensmittel", 3), (tx("s2"), 58.9, "Mobilität", 6),
               (tx("s3"), 41.5, "Restaurant und Freizeit", 9), (tx("s1"), 78.2, "Lebensmittel", 13),
               (tx("s4"), 23.8, "Lebensmittel", 18))
    for back in (0, 1):
        first = _month_start(today, back)
        for name, amount, category, dom in samples:
            day = first + timedelta(days=dom - 1)
            if day > today:
                continue
            store.add_booking(counterparty=name, purpose="Demo", amount=-amount, date=day.isoformat(),
                              valuta=day.isoformat(), category=cat(category), locked=True)

    ids = {name: sorted(set(getattr(store, name)) - before[name]) for name in COLLECTIONS}
    ids["balances"] = sorted(set(store.balances) - before_bal)
    ids["prices"] = sorted(set(store.prices) - before_prices)
    meta["ids"] = ids
    store.settings["demo"] = meta
    store.save()
    return {name: len(v) for name, v in ids.items() if v and name in ("categories", "items", "accounts", "positions", "bookings")}


def remove_demo(store: Any) -> dict[str, int]:
    """Entfernt genau die Einträge, die beim Laden der Demo-Daten angelegt wurden, und stellt das Startdatum wieder her."""
    meta = store.settings.get("demo")
    if not meta:
        raise ValueError("Es sind keine Demo-Daten geladen.")
    ids = meta.get("ids", {})
    removed = 0
    for name in COLLECTIONS:
        coll = getattr(store, name)
        for key in ids.get(name, []):
            if coll.pop(key, None) is not None:
                removed += 1
    for key in ids.get("balances", []):
        store.balances.pop(key, None)
    for key in ids.get("prices", []):
        store.prices.pop(key, None)
        store.price_live.pop(key, None)
    item_ids = set(ids.get("items", []))
    for key in [k for k in store.actuals if k.split("|")[0] in item_ids]:
        del store.actuals[key]
    before = meta.get("pnl_start_before")
    if before:
        store.settings["pnl_start"] = before
    else:
        store.settings.pop("pnl_start", None)
    del store.settings["demo"]
    store.save()
    return {"entfernt": removed}
