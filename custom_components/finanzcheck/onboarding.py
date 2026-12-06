"""Einrichtungshilfe: Starterpaket (Kategorien), Demo-Daten und Checkliste "Erste Schritte".

Reine Logik ohne Home-Assistant-Abhängigkeit (testbar mit einer Attrappe des Stores).

Demo-Daten sind frei erfunden. Alle dabei neu angelegten Einträge werden in ``store.settings["demo"]`` mit ihrer ID
vermerkt; beim Entfernen werden genau diese Einträge gelöscht, nichts anderes. Demo-Daten lassen sich nur in einer leeren
Installation laden. Solange sie aktiv sind, schreibt FinanzCheck keine Langzeitstatistik (siehe ``demo_active``).
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any

from . import bookings as booking_logic
from . import depot as depot_logic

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
        {"key": "bookings", "label": "Kontoumsätze importieren (PDF oder CSV) oder Ausgaben von Hand erfassen", "done": have("bookings"), "tab": "import"},
        {"key": "depot", "label": "Depot und Positionen anlegen (optional)", "done": have("depots") or have("positions"), "tab": "depot"},
        {"key": "prices", "label": "Kurse abrufen (optional)", "done": have("prices"), "tab": "import"},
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
    "handy": ("Mobilfunk (Demo)", "Mobile phone (demo)"), "darlehen_item": ("Darlehensrate (Demo)", "Loan repayment (demo)"),
    "kindergeld": ("Kindergeld (Demo)", "Child benefit (demo)"),
    "giro": ("Demo-Girokonto", "Demo checking account"), "tages": ("Demo-Tagesgeld", "Demo savings account"), "bank": ("Beispielbank", "Example Bank"),
    "darlehen": ("Demo-Darlehen", "Demo loan"),
    "kind_giro": ("Girokonto", "Checking account"), "kind_tages": ("Tagesgeld", "Savings account (instant access)"),
    "kind_darlehen": ("Darlehen", "Loan"),
    "depot": ("Demo-Depot", "Demo depot"), "pos": ("Demo Welt-Fonds", "Demo world fund"), "fonds": ("Fonds", "Fund"),
    "aktie": ("Demo Beispiel AG", "Demo Example Corp"), "aktie_klasse": ("Aktie", "Stock"),
    "etf": ("Demo Welt-ETF (Vergleich)", "Demo world ETF (benchmark)"), "etf_klasse": ("ETF", "ETF"),
    "s1": ("Supermarkt Beispiel", "Example Supermarket"), "s2": ("Tankstelle Beispiel", "Example Gas Station"),
    "s3": ("Pizzeria Beispiel", "Example Pizzeria"), "s4": ("Wochenmarkt Beispiel", "Example Market"),
    "s5": ("Hofladen Beispiel", "Example Farm Shop"), "s6": ("Fitnessstudio Beispiel", "Example Gym"),
    "s7": ("Warenhaus Beispiel", "Example Department Store"), "s8": ("Reisebüro Beispiel", "Example Travel Agency"),
    "s9": ("Erstattung Beispiel", "Example Refund"), "s10": ("Apotheke Beispiel", "Example Pharmacy"),
    "arbeitgeber": ("Arbeitgeber Beispiel GmbH", "Example Employer Ltd"), "vermieter": ("Vermieter Beispiel", "Example Landlord"),
    "stadtwerke": ("Stadtwerke Beispiel", "Example Utilities"), "versicherer": ("Versicherung Beispiel", "Example Insurer"),
    "mobilfunk": ("Mobilfunk Beispiel", "Example Mobile"), "familienkasse": ("Familienkasse Beispiel", "Example Family Office"),
    "kreditgeber": ("Beispielbank Darlehen", "Example Bank Loan"), "umbuchung": ("Umbuchung Tagesgeld", "Transfer to savings"),
    "zinsen": ("Zinsen Beispielbank", "Interest Example Bank"),
}

DEMO_OWNER = "Anna Mustermann"


def _last_day(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def _wave(m: int, n: int, spread: float = 0.12) -> float:
    """Gleichmäßige, feste Schwankung (kein Zufall, damit Tests und Bilder gleich bleiben): Faktor um 1."""
    return 1.0 + (((m * 7 + n * 5) % 9) - 4) / 4.0 * spread


def apply_demo(store: Any, today: date, language: str | None = None) -> dict[str, int]:
    """Lädt erfundene Beispieldaten (deutsch oder englisch) für das laufende Jahr bis heute (T-095): zwei Konten und ein Darlehen mit Umsätzen
    und Salden, Posten mit Hinweisen, Teilzahlung, Budgets, Depot mit Sparplan, Watchlist-Vergleichswert und Kursalarm. Nur in einer leeren Installation erlaubt."""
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
    year = today.year
    months = list(range(1, today.month + 1))
    ym = lambda m: f"{year:04d}-{m:02d}"  # noqa: E731
    cat = store.category_by_name

    for name in ("Gehalt", "Kindergeld", "Energie", "Lebensmittel", "Mobilität", "Restaurant und Freizeit", "Versicherungen",
                 "Kommunikation und Abos", "Gesundheit", "Drogerie", "Kleidung und Haushalt", "Sonstige Ausgaben", "Sonstige Einnahmen", "Sparen"):
        cat(name)
    wohnen = store.add_category(name=tx("wohnen"), direction="expense", icon="mdi:home")
    start = ym(1)

    # Posten
    miete = store.add_item(850.0, start, name=tx("miete"), category=wohnen, direction="expense", rhythm={"every": 1},
                           due_day=1, start=start, auto_actual=True)
    strom = store.add_item(85.0, start, name=tx("strom"), category=cat("Energie"), direction="expense",
                           rhythm={"every": 1}, due_day=15, start=start, auto_actual=True)
    haft = store.add_item(312.0, start, name=tx("haftpflicht"), category=cat("Versicherungen"), direction="expense",
                          rhythm={"every": 12, "from": ym(3)}, due_day=1, start=start, auto_actual=True)
    gehalt = store.add_item(2800.0, start, name=tx("gehalt"), category=cat("Gehalt"), direction="income",
                            rhythm={"every": 1}, due_day="end", start=start, auto_actual=True)
    kinder = store.add_item(250.0, start, name=tx("kindergeld"), category=cat("Kindergeld"), direction="income",
                            rhythm={"every": 1}, due_day=5, start=start, auto_actual=True)
    end = today + timedelta(days=50)  # Vertragsende in 50 Tagen, Kündigungsfrist 30 Tage: der Hinweis "Kündigung in 20 Tagen" erscheint
    handy = store.add_item(19.9, start, name=tx("handy"), category=cat("Kommunikation und Abos"), direction="expense",
                           rhythm={"every": 1}, due_day=20, start=start, auto_actual=True,
                           extra={"contract_end": end.isoformat(), "notice_days": 30})
    kredit = store.add_item(300.0, start, name=tx("darlehen_item"), category=wohnen, direction="expense",
                            rhythm={"every": 1}, due_day=28, start=start, auto_actual=True)
    items_cat = {miete: wohnen, strom: cat("Energie"), haft: cat("Versicherungen"), gehalt: cat("Gehalt"), kinder: cat("Kindergeld"),
                 handy: cat("Kommunikation und Abos"), kredit: wohnen}

    # Regeln für die Händler der Demo (damit "Regeln neu anwenden" nichts verändert)
    def rule(pattern_keys: tuple[str, ...], category: str) -> None:
        store.add_rule(pattern="|".join(tx(k) for k in pattern_keys), category=cat(category), sign="out")
    rule(("s1", "s4"), "Lebensmittel")
    rule(("s2",), "Mobilität")
    rule(("s3",), "Restaurant und Freizeit")
    rules_by_key = {"s1": "Regel " + "|".join(tx(k) for k in ("s1", "s4")), "s4": "Regel " + "|".join(tx(k) for k in ("s1", "s4")),
                    "s2": "Regel " + tx("s2"), "s3": "Regel " + tx("s3")}

    # Konten
    giro = store.add_account(name=tx("giro"), bank=tx("bank"), owner=DEMO_OWNER, kind=tx("kind_giro"), number="DE00 0000 0000 0000 0001 00")
    tages = store.add_account(name=tx("tages"), bank=tx("bank"), owner=DEMO_OWNER, kind=tx("kind_tages"), number="DE00 0000 0000 0000 0002 00", rate=500.0, interest=2.5)
    loan = store.add_account(name=tx("darlehen"), bank=tx("bank"), owner=DEMO_OWNER, kind=tx("kind_darlehen"), liability=True)

    # Umsätze (Jan bis heute) auf zwei Konten
    rows: list[dict[str, Any]] = []

    def add(account: str, day: date, amount: float, who: str, purpose: str, **kw: Any) -> None:
        if day > today:
            return
        rows.append({"own": account, "date": day.isoformat(), "amount": round(amount, 2), "who": who, "purpose": purpose, **kw})

    last_booked: dict[str, dict[str, Any]] = {}
    for m in months:
        d = lambda n: date(year, m, min(n, _last_day(year, m)))  # noqa: E731
        add(giro, d(1), -850.0, tx("vermieter"), tx("miete"), item=miete)
        add(giro, d(15), -85.0, tx("stadtwerke"), tx("strom"), item=strom)
        if m == 3:
            add(giro, d(1), -312.0, tx("versicherer"), tx("haftpflicht"), item=haft)
        add(giro, d(_last_day(year, m)), 2800.0, tx("arbeitgeber"), tx("gehalt"), item=gehalt)
        add(giro, d(5), 250.0, tx("familienkasse"), tx("kindergeld"), item=kinder)
        add(giro, d(20), -19.9, tx("mobilfunk"), tx("handy"), item=handy)
        add(giro, d(28), -300.0, tx("kreditgeber"), tx("darlehen_item"), item=kredit)
        add(giro, d(10), -500.0, tx("umbuchung"), tx("tages"), kind="transfer", target=tages)
        add(tages, d(10), 500.0, tx("umbuchung"), tx("giro"), kind="transfer", target=giro)
        for n, (key, dom, base, category) in enumerate((("s1", 3, 62.0, "Lebensmittel"), ("s1", 13, 71.5, "Lebensmittel"), ("s1", 22, 54.0, "Lebensmittel"),
                                                         ("s4", 18, 23.8, "Lebensmittel"), ("s2", 6, 58.9, "Mobilität"), ("s2", 20, 55.2, "Mobilität"),
                                                         ("s3", 9, 41.5, "Restaurant und Freizeit"))):
            add(giro, d(dom), -base * _wave(m, n), tx(key), "Demo", category=cat(category), rule=rules_by_key[key])
        add(giro, d(8), -29.9, tx("s6"), "Demo", category=cat("Restaurant und Freizeit"), locked=True)  # wiederkehrend, ohne Posten (Vorschlag)
        add(giro, d(24), -9.0 * _wave(m, 3, 0.1) * 2, tx("s5"), "Demo", category=cat("Lebensmittel"), locked=True)  # von Hand zugeordnet (lernt)
        if m % 2 == 0:
            add(giro, d(25), -19.4 * _wave(m, 4), tx("s10"), "Demo",
                category=cat("Gesundheit"), locked=True)
    add(giro, date(year, 8, 12), -1450.0, tx("s8"), "Demo", category=cat("Restaurant und Freizeit"), locked=True)
    add(giro, date(year, 5, 14), 35.0, tx("s9"), "Demo", category=cat("Sonstige Einnahmen"), locked=True)
    # aufgeteilter Umsatz (ein Einkauf mit zwei Kategorien) im jüngsten Monat
    py, pm = _prev_month(today)
    sp_day = date(today.year, today.month, 4) if today.day >= 4 else date(py, pm, 4)
    add(giro, sp_day, -64.35, tx("s7"), "Demo", kind="split")
    # offene Umsätze: nur automatisch in die Auffangkategorie gesetzt (Bäckerei, wie oben von Hand gelernt)
    for back in (6, 3):
        add(giro, today - timedelta(days=back), -(7.8 + back / 10), tx("s5"), "Demo", category=cat("Sonstige Ausgaben"), rule="keine Regel")

    handy_rows = sorted((r for r in rows if r.get("item") == handy), key=lambda r: r["date"])
    if handy_rows:
        handy_rows[-1]["amount"] = -24.9  # letzte Abbuchung höher als geplant: Hinweis "Betrag geändert"

    # Salden: Anfangsstände + laufende Umsätze; Zinsen auf dem Tagesgeld je Monat (auf den Stand am Monatsanfang)
    opening = {giro: 3200.0, tages: 4000.0}
    running = dict(opening)
    by_month: dict[int, list[dict[str, Any]]] = {}
    for r in rows:
        by_month.setdefault(int(r["date"][5:7]), []).append(r)
    interest_rows: list[dict[str, Any]] = []
    year_start = date(year, 1, 1) - timedelta(days=1)
    store.set_balance(giro, year_start.isoformat(), opening[giro])
    store.set_balance(tages, year_start.isoformat(), opening[tages])
    for m in months:
        iday = date(year, m, _last_day(year, m))
        interest = round(running[tages] * 0.025 / 12, 2)
        if iday <= today:
            interest_rows.append({"own": tages, "date": iday.isoformat(), "amount": interest, "who": tx("zinsen"), "purpose": "Demo",
                                  "category": cat("Sonstige Einnahmen"), "locked": True, "src": "bank"})
            running[tages] = round(running[tages] + interest, 2)
        for r in by_month.get(m, []):
            running[r["own"]] = round(running[r["own"]] + r["amount"], 2)
        eom = iday if iday <= today else today
        store.set_balance(giro, eom.isoformat(), running[giro])
        store.set_balance(tages, eom.isoformat(), running[tages])
    rows += interest_rows
    debt = 12000.0
    store.set_balance(loan, year_start.isoformat(), debt)
    for m in months:
        debt = round(debt - 260.0, 2)
        store.set_balance(loan, min(date(year, m, _last_day(year, m)), today).isoformat(), debt)

    # Umsätze anlegen
    n_key = 0
    for r in sorted(rows, key=lambda r: r["date"]):
        n_key += 1
        fixed = r.get("item")
        base = {"counterparty": r["who"], "purpose": r["purpose"], "amount": r["amount"], "date": r["date"], "valuta": r["date"], "own_account": r["own"]}
        if r.get("kind") == "split":  # ein Einkauf, auf zwei Kategorien aufgeteilt
            sp = [{"id": "s1", "amount": -40.1, "category": cat("Lebensmittel"), "note": ""},
                  {"id": "s2", "amount": round(r["amount"] + 40.1, 2), "category": cat("Drogerie"), "note": ""}]
            store.add_booking(source="bank", category=None, splits=sp, locked=True, rule="aufgeteilt", type="Kartenzahlung", key=f"demo-{n_key}", **base)
        elif r.get("locked"):  # von Hand zugeordnet (oder gesperrt): bleibt, wie es ist
            src = r.get("src") or "manual"
            store.add_booking(source=src, category=r["category"], locked=True, type="Manuell" if src == "manual" else "Gutschrift",
                              **({"key": f"demo-{n_key}"} if src == "bank" else {}), **base)
        else:  # Bank-Umsatz: Zuordnung genau so, wie sie die Regeln des Programms ergeben (damit "Regeln neu anwenden" nichts ändert)
            rec = {"source": "bank", "type": "Umbuchung" if r.get("kind") == "transfer" else "SEPA", "key": f"demo-{n_key}",
                   "iban": store.accounts[r["target"]].get("number") if r.get("kind") == "transfer" else None, "locked": False, "posted": True, **base}
            if r.get("rule") == "keine Regel":
                rec["type"] = "Kartenzahlung"
            c = booking_logic.classify(rec, store.items, store.accounts, store.rules)
            category = c["category"] or (cat(c["category_name"]) if c["category_name"] else None)
            store.add_booking(**rec, category=category, item=c["item"], kind=c["kind"], account=c["account"], rule=c["rule"])
    # Teilzahlung mit Rest (Mobilfunk, solange der Monat noch nicht gebucht ist)
    if today.day < 20:
        store.add_partial(handy, ym(today.month), 8.0, today.isoformat())

    # Budgets (Lebensmittel ok, Mobilität überschritten, Restaurant im Rahmen)
    store.update_category(cat("Lebensmittel"), budget=280.0, budget_carry=False, budget_from=ym(1))
    store.update_category(cat("Mobilität"), budget=100.0, budget_carry=False, budget_from=ym(1))
    store.update_category(cat("Restaurant und Freizeit"), budget=150.0, budget_carry=False, budget_from=ym(1))

    # Depot: Fonds mit Einmalkauf und Sparplan, Aktie mit Kauf, Verkauf, Ausschüttung und Kursalarm, Watchlist-ETF als Vergleichswert
    depot = store.add_depot(name=tx("depot"), owners=[DEMO_OWNER], kind="Depot", bank=tx("bank"))
    fonds = store.add_position(name=tx("pos"), depot=depot, asset_class=tx("fonds"), owner=DEMO_OWNER)
    aktie = store.add_position(name=tx("aktie"), depot=depot, asset_class=tx("aktie_klasse"), owner=DEMO_OWNER, alert_high=60.0)
    etf = store.add_position(name=tx("etf"), asset_class=tx("etf_klasse"), watch=True)
    days = sorted({date(year, m, dd) for m in months for dd in (1, 5, 10, 15, 20, 25) if date(year, m, dd) <= today} | {today})
    for dt in days:
        t = (dt - date(year, 1, 1)).days / 30.0
        store.set_price(fonds, dt.isoformat(), round(72.0 + 1.5 * t + 0.9 * ((dt.day * 3 + dt.month) % 5 - 2) / 2, 2))
        store.set_price(aktie, dt.isoformat(), round(40.0 + 1.9 * t + 0.7 * ((dt.day * 5 + dt.month) % 5 - 2), 2))
        store.set_price(etf, dt.isoformat(), round(95.0 + 1.1 * t + 0.6 * ((dt.day * 2 + dt.month) % 5 - 2), 2))
    first_buy = date(year, 1, 15)
    if first_buy <= today:
        store.add_transaction(position=fonds, date=first_buy.isoformat(), side="buy", units=40.0,
                              price=store.prices[fonds].get(first_buy.isoformat(), 72.0), fees=0.0, note="Demo")
    if date(year, 2, 10) <= today:
        store.add_transaction(position=aktie, date=date(year, 2, 10).isoformat(), side="buy", units=15.0, price=41.0, fees=1.0, note="Demo")
    if date(year, 9, 14) <= today:
        store.add_transaction(position=aktie, date=date(year, 9, 14).isoformat(), side="sell", units=5.0, price=58.0, fees=1.0, note="Demo")
    if date(year, 6, 18) <= today:
        store.add_distribution(aktie, date(year, 6, 18).isoformat(), 9.8, 3.2, "Demo")
    store.add_plan(kind="buy", position=fonds, size={"amount": 100.0}, rhythm={"every": 1}, day=5, start=ym(3) + "-01",
                          price_mode="current", fees=0.0)
    store.add_generated(depot_logic.generate(store.plans, list(store.transactions.values()), store.prices, today))
    store.set_pnl_start(date(year, 1, 1).isoformat())

    ids = {name: sorted(set(getattr(store, name)) - before[name]) for name in COLLECTIONS}
    ids["balances"] = sorted(set(store.balances) - before_bal)
    ids["prices"] = sorted(set(store.prices) - before_prices)
    meta["ids"] = ids
    store.settings["demo"] = meta
    store.save()
    return {name: len(v) for name, v in ids.items() if v and name in ("categories", "items", "accounts", "positions", "bookings")}


def _prev_month(day: date) -> tuple[int, int]:
    return (day.year - 1, 12) if day.month == 1 else (day.year, day.month - 1)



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
    parts = store.settings.get("partials", {})
    for key in [k for k in parts if k.split("|")[0] in item_ids]:
        del parts[key]
    if "partials" in store.settings and not parts:
        del store.settings["partials"]
    before = meta.get("pnl_start_before")
    if before:
        store.settings["pnl_start"] = before
    else:
        store.settings.pop("pnl_start", None)
    del store.settings["demo"]
    store.save()
    return {"entfernt": removed}
