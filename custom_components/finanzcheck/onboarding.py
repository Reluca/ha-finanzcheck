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
from . import taxyear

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
    "internet": ("Internet (Demo)", "Internet (demo)"), "streaming": ("Streaming (Demo)", "Streaming (demo)"),
    "wasser": ("Wasser Abschlag (Demo)", "Water advance (demo)"), "sport": ("Sportclub Beitrag (Demo)", "Sports club fee (demo)"),
    "abfall": ("Abfallgebühr (Demo)", "Waste fee (demo)"), "hausrat": ("Hausrat (Demo)", "Home contents (demo)"),
    "rechtsschutz": ("Rechtsschutz (Demo)", "Legal expenses (demo)"), "steuerberatung": ("Steuerberatung (Demo)", "Tax advice (demo)"),
    "zeitschrift": ("Zeitschrift Abo (Demo)", "Magazine subscription (demo)"), "glasfaser": ("Glasfaser (Demo)", "Fibre line (demo)"),
    "zeitung": ("Zeitung Abo (Demo)", "Newspaper subscription (demo)"),
    "giro": ("Demo-Girokonto", "Demo checking account"), "tages": ("Demo-Tagesgeld", "Demo savings account"), "bank": ("Beispielbank", "Example Bank"),
    "darlehen": ("Demo-Darlehen", "Demo loan"), "anlagekonto": ("Demo-Anlagekonto", "Demo investment account"),
    "kind_giro": ("Girokonto", "Checking account"), "kind_tages": ("Tagesgeld", "Savings account (instant access)"),
    "kind_darlehen": ("Darlehen", "Loan"), "kind_anlage": ("Anlagekonto", "Investment account"),
    "depot": ("Demo-Depot", "Demo depot"), "pos": ("Demo Welt-Fonds", "Demo world fund"),
    "anleihen": ("Demo Anleihen-Fonds", "Demo bond fund"), "rohstoff": ("Demo Rohstoff-Fonds", "Demo commodity fund"),
    "geldmarkt": ("Demo Geldmarkt-Fonds", "Demo money market fund"), "gruppe": ("Strategie Demo", "Strategy demo"),
    "kl_aktien": ("Aktien", "Equities"), "kl_anleihen": ("Anleihen", "Bonds"), "kl_rohstoffe": ("Rohstoffe", "Commodities"),
    "kl_geld": ("Geldmarkt", "Money market"),
    "aktie": ("Demo Beispiel AG", "Demo Example Corp"),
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
    "provider": ("Internetanbieter Beispiel", "Example Internet Provider"), "streamer": ("Streaming Beispiel", "Example Streaming"),
    "wasserwerk": ("Wasserwerk Beispiel", "Example Waterworks"), "sportclub": ("Sportclub Beispiel", "Example Sports Club"),
    "steuerkanzlei": ("Steuerkanzlei Beispiel", "Example Tax Office"), "verlag": ("Zeitschriftenverlag Beispiel", "Example Publisher"),
    "zeitungsverlag": ("Zeitungsverlag Beispiel", "Example Newspaper"), "spendenverein": ("Tierhilfe Beispiel e.V.", "Example Animal Aid"),
    "buchhandel": ("Buchhandlung Beispiel", "Example Bookshop"), "handwerker": ("Handwerker Beispiel GmbH", "Example Tradesman Ltd"),
    "tierbedarf": ("Tierbedarf Beispiel", "Example Pet Supplies"), "heimwerker": ("Heimwerker Beispiel", "Example Handyman Store"),
    "kiosk": ("Kiosk Beispiel", "Example Kiosk"), "paketdienst": ("Paketdienst Beispiel", "Example Parcel Service"),
    "werkstatt": ("Werkstatt Beispiel", "Example Garage"),
    "spenden": ("Spenden", "Donations"), "haustier": ("Haustier", "Pets"),
    "p_tier": ("Tierbedarf", "Pet supplies"), "p_heim": ("Heimwerker", "Handyman"), "p_garten": ("Garten", "garden"), "p_kiosk": ("Kiosk", "Kiosk"),
    "p_lotto": ("Lotto", "lottery"), "p_super": ("Supermarkt", "Supermarket"), "p_tanz": ("Tanzschule", "Dance school"),
    "u_futter": ("Futter", "Pet food"), "u_erde": ("Garten Erde", "garden soil"), "u_werkzeug": ("Werkzeug", "Tools"), "u_zeitschrift": ("Zeitschrift", "Magazine"),
    "u_lotto": ("Lotto Einsatz", "Lottery stake"), "u_sendung": ("Sendung", "Parcel"), "u_sendung_tier": ("Sendung Tierbedarf Beispiel", "Parcel Example Pet Supplies"),
    "u_spende": ("Spende", "Donation"), "u_fachbuch": ("Fachbuch Steuerrecht", "Tax law textbook"), "u_handwerk": ("Handwerkerleistung Badezimmer", "Tradesman work bathroom"),
    "u_inspektion": ("Inspektion", "Service"), "u_reparatur": ("Reparatur", "Repair"),
    "beleg_spende": ("Spendenbescheinigung liegt vor", "Donation receipt on file"), "beleg_buch": ("Beleg im Ordner Steuer", "Receipt in tax folder"),
}

DEMO_OWNER = "Anna Mustermann"
DEMO_DEPOT_NUMBER = "99990001"  # erfunden; die Beispiel-Wertpapierabrechnung (testdaten/demo) trägt dieselbe Nummer
DEMO_ISIN = {"pos": "DE000DEMO011", "anleihen": "DE000DEMO021", "rohstoff": "DE000DEMO031", "geldmarkt": "DE000DEMO041"}  # erfunden, es gibt keine Abfrage im Netz
TRANSFER = 800.0  # monatliche Umbuchung Girokonto -> Tagesgeld (= Sparrate des Tagesgeldkontos)
DEMO_CONTRACTS = {"hausrat": "9.0000001.11", "rechtsschutz": "9.0000002.22"}  # erfundene Vertragsnummern der Sammelabbuchung


def _last_day(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def _wave(m: int, n: int, spread: float = 0.12) -> float:
    """Gleichmäßige, feste Schwankung (kein Zufall, damit Tests und Bilder gleich bleiben): Faktor um 1."""
    return 1.0 + (((m * 7 + n * 5) % 9) - 4) / 4.0 * spread


def _de(value: float) -> str:
    """Betrag mit deutschem Komma für den Verwendungszweck der Sammelabbuchung."""
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def demo_position_ids(store: Any) -> set[str]:
    """Positionen, die zu den Demo-Daten gehören (sie tragen erfundene ISINs und werden nie online abgefragt)."""
    return set(((_settings(store).get("demo") or {}).get("ids") or {}).get("positions", []))


def apply_demo(store: Any, today: date, language: str | None = None) -> dict[str, int]:
    """Lädt erfundene Beispieldaten (deutsch oder englisch) für das Vorjahr und das laufende Jahr bis heute (T-095, T-146): Konten mit Kontoständen über zwei Jahre,
    Darlehen, Posten mit allen Zuständen (gebucht, teilweise, erwartet, überfällig, automatisch, ohne Umsätze, Vertragsende), Sammelabbuchung, Regeln (Suchen in, UND, Ausschluss, greift nie),
    Steuerjahr (Zuordnungen, Anteil, Einzelmarkierung, Beleghinweis, Kandidat), offene Umsätze, Budgets, Depot mit mehreren Anlageklassen, Gruppe, Wiederanlage, Watchlist und Kursalarm.
    Nur in einer leeren Installation erlaubt."""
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
    had_tax = "tax" in store.settings
    meta: dict[str, Any] = {"since": today.isoformat(), "pnl_start_before": store.settings.get("pnl_start")}
    year = today.year
    prev = year - 1
    periods = [(y, m) for y in (prev, year) for m in range(1, 13) if (y, m) <= (year, today.month)]
    ymf = lambda y, m: f"{y:04d}-{m:02d}"  # noqa: E731
    ym = lambda m: ymf(year, m)  # noqa: E731
    cur_ym = ymf(year, today.month)
    start = ymf(prev, 1)
    cat = store.category_by_name

    for name in ("Gehalt", "Kindergeld", "Energie", "Lebensmittel", "Mobilität", "Restaurant und Freizeit", "Versicherungen",
                 "Kommunikation und Abos", "Gesundheit", "Drogerie", "Kleidung und Haushalt", "Sonstige Ausgaben", "Sonstige Einnahmen", "Sparen"):
        cat(name)
    wohnen = store.add_category(name=tx("wohnen"), direction="expense", icon="mdi:home")
    spenden = store.add_category(name=tx("spenden"), direction="expense", icon="mdi:hand-heart")
    haustier = store.add_category(name=tx("haustier"), direction="expense", icon="mdi:paw")

    # ---------------- Posten
    def item(key: str, amount: float, category: str, due: Any, direction: str = "expense", every: int = 1, **kw: Any) -> str:
        rhythm = {"every": every, "from": ymf(prev, 3)} if every == 12 else {"every": every}
        first = kw.pop("start", start)
        return store.add_item(amount, first, name=tx(key), category=category, direction=direction, rhythm=rhythm, due_day=due, start=first, **kw)

    miete = item("miete", 850.0, wohnen, 1, auto_actual=True)
    strom = item("strom", 85.0, cat("Energie"), 15, auto_actual=True)
    haft = item("haftpflicht", 312.0, cat("Versicherungen"), 1, every=12, auto_actual=True)
    gehalt = item("gehalt", 2800.0, cat("Gehalt"), "end", direction="income", auto_actual=True)
    kinder = item("kindergeld", 250.0, cat("Kindergeld"), 5, direction="income", auto_actual=True)
    end = today + timedelta(days=50)  # Vertragsende in 50 Tagen, Kündigungsfrist 30 Tage: der Hinweis "Kündigung in 20 Tagen" erscheint
    handy = item("handy", 19.9, cat("Kommunikation und Abos"), 20, auto_actual=True, extra={"contract_end": end.isoformat(), "notice_days": 30})
    kredit = item("darlehen_item", 300.0, wohnen, 28, auto_actual=True)
    internet = item("internet", 39.99, cat("Kommunikation und Abos"), 3)  # Anteil 50 % im Steuerjahr
    streaming = item("streaming", 12.99, cat("Kommunikation und Abos"), 1)  # im laufenden Monat nicht gebucht: überfällig
    wasser = item("wasser", 24.0, cat("Energie"), 28)  # noch nicht fällig: erwartet
    sport = item("sport", 40.0, cat("Restaurant und Freizeit"), 10)  # im laufenden Monat nur eine Teilzahlung
    abfall = item("abfall", 18.36, cat("Energie"), 1, auto_actual=True)  # nie eine Bankbuchung: gilt ab Fälligkeit automatisch als Ist
    hausrat = item("hausrat", 29.4, cat("Versicherungen"), 3, extra={"Vertragsnummer": DEMO_CONTRACTS["hausrat"]})  # Teil der Sammelabbuchung
    rechtsschutz = item("rechtsschutz", 41.8, cat("Versicherungen"), 3, extra={"Vertragsnummer": DEMO_CONTRACTS["rechtsschutz"]})
    steuerberatung = item("steuerberatung", 180.0, cat("Sonstige Ausgaben"), 12, every=12, end=ymf(prev, 12))  # nur im Vorjahr gezahlt, danach beendet
    zeitschrift = item("zeitschrift", 9.9, cat("Kommunikation und Abos"), 5, end=ymf(prev, 6))  # beendet: ohne Umsätze der letzten 12 Monate
    fy, fm = divmod(year * 12 + today.month - 1 + 3, 12)
    glasfaser = item("glasfaser", 45.0, cat("Kommunikation und Abos"), 3, start=ymf(fy, fm + 1))  # neuer Vertrag, noch ohne Umsatz
    zeitung_end = today - timedelta(days=20)  # Vertragsende vorbei, der Posten läuft noch: Hinweis "Vertrag abgelaufen"
    zeitung = item("zeitung", 28.5, cat("Kommunikation und Abos"), 3, extra={"contract_end": zeitung_end.isoformat()})

    # ---------------- Regeln (Reihenfolge zählt: die erste passende gilt)
    def rule(pattern: str, category: str, **kw: Any) -> str:
        return store.add_rule(pattern=pattern, category=category, sign="out", **kw)

    rule("|".join(tx(k) for k in ("s1", "s4")), cat("Lebensmittel"))
    rule(tx("s2"), cat("Mobilität"))
    rule(tx("s3"), cat("Restaurant und Freizeit"))
    rule(tx("p_tier"), haustier, pattern_in="counterparty")  # nur in der Gegenseite suchen
    rule(tx("p_heim"), cat("Kleidung und Haushalt"), and_pattern=tx("p_garten"), and_in="purpose")  # UND-Text im Verwendungszweck
    rule(tx("p_kiosk"), cat("Kleidung und Haushalt"), not_pattern=tx("p_lotto"), not_in="purpose")  # Ausschluss
    rule(tx("p_super"), cat("Drogerie"))  # steht hinter der ersten Regel und greift nie
    rule(tx("p_tanz"), cat("Restaurant und Freizeit"))  # kein Treffer
    rules_by_key = {"s1": "Regel " + "|".join(tx(k) for k in ("s1", "s4")), "s4": "Regel " + "|".join(tx(k) for k in ("s1", "s4")),
                    "s2": "Regel " + tx("s2"), "s3": "Regel " + tx("s3")}

    # ---------------- Konten
    giro = store.add_account(name=tx("giro"), bank=tx("bank"), owner=DEMO_OWNER, kind=tx("kind_giro"), number="DE00 0000 0000 0000 0001 00")
    tages = store.add_account(name=tx("tages"), bank=tx("bank"), owner=DEMO_OWNER, kind=tx("kind_tages"), number="DE00 0000 0000 0000 0002 00", rate=TRANSFER, interest=2.5)
    loan = store.add_account(name=tx("darlehen"), bank=tx("bank"), owner=DEMO_OWNER, kind=tx("kind_darlehen"), liability=True)
    anlage = store.add_account(name=tx("anlagekonto"), bank=tx("bank"), owner=DEMO_OWNER, kind=tx("kind_anlage"), number="DE00 0000 0000 0000 0003 00")

    # ---------------- Umsätze (Vorjahr bis heute) auf zwei Konten
    rows: list[dict[str, Any]] = []

    def add(account: str, day: date, amount: float, who: str, purpose: str, **kw: Any) -> None:
        if day > today:
            return
        rows.append({"own": account, "date": day.isoformat(), "amount": round(amount, 2), "who": who, "purpose": purpose, **kw})

    collective_parts = (("hausrat", 29.4), ("rechtsschutz", 41.8))
    coll_items = {"hausrat": hausrat, "rechtsschutz": rechtsschutz}
    last_coll = max((p for p in periods if date(p[0], p[1], min(3, _last_day(*p))) <= today), default=None)  # jüngste Sammelabbuchung bleibt unaufgeteilt
    for y, m in periods:
        w = m + (12 if y == year else 0)
        d = lambda n: date(y, m, min(n, _last_day(y, m)))  # noqa: E731
        current = (y, m) == (year, today.month)
        add(giro, d(1), -850.0, tx("vermieter"), tx("miete"), item=miete)
        add(giro, d(15), -85.0, tx("stadtwerke"), tx("strom"), item=strom)
        if m == 3:
            add(giro, d(1), -312.0, tx("versicherer"), tx("haftpflicht"), item=haft)
        add(giro, d(_last_day(y, m)), 2800.0, tx("arbeitgeber"), tx("gehalt"), item=gehalt)
        add(giro, d(5), 250.0, tx("familienkasse"), tx("kindergeld"), item=kinder)
        add(giro, d(20), -19.9, tx("mobilfunk"), tx("handy"), item=handy)
        add(giro, d(28), -300.0, tx("kreditgeber"), tx("darlehen_item"), item=kredit)
        add(giro, d(3), -39.99, tx("provider"), tx("internet"), item=internet)
        if not current:
            add(giro, d(1), -12.99, tx("streamer"), tx("streaming"), item=streaming)
            add(giro, d(10), -40.0, tx("sportclub"), tx("sport"), item=sport)
            add(giro, d(28), -24.0, tx("wasserwerk"), tx("wasser"), item=wasser)
        if (y, m) <= (prev, 6):
            add(giro, d(5), -9.9, tx("verlag"), tx("zeitschrift"), item=zeitschrift)
        if d(3) <= zeitung_end:
            add(giro, d(3), -28.5, tx("zeitungsverlag"), tx("zeitung"), item=zeitung)
        if (y, m) == (prev, 3):
            add(giro, d(12), -180.0, tx("steuerkanzlei"), tx("steuerberatung"), item=steuerberatung)
        # Sammelabbuchung: ein Umsatz, zwei Verträge im Verwendungszweck
        period = f"{m:02d}/{y}"
        purpose = " ".join(f"{DEMO_CONTRACTS[k]} {period} {_de(a)}" for k, a in collective_parts)
        add(giro, d(3), -round(sum(a for _, a in collective_parts), 2), tx("versicherer"), purpose,
            kind="collective", split=(y, m) != last_coll, parts=[(k, DEMO_CONTRACTS[k], a, period) for k, a in collective_parts])
        add(giro, d(10), -TRANSFER, tx("umbuchung"), tx("tages"), kind="transfer", target=tages)
        add(tages, d(10), TRANSFER, tx("umbuchung"), tx("giro"), kind="transfer", target=giro)
        for n, (key, dom, base, category) in enumerate((("s1", 3, 62.0, "Lebensmittel"), ("s1", 13, 71.5, "Lebensmittel"), ("s1", 22, 54.0, "Lebensmittel"),
                                                         ("s4", 18, 23.8, "Lebensmittel"), ("s2", 6, 58.9, "Mobilität"), ("s2", 20, 55.2, "Mobilität"),
                                                         ("s3", 9, 41.5, "Restaurant und Freizeit"))):
            add(giro, d(dom), -base * _wave(w, n), tx(key), "Demo", category=cat(category), rule=rules_by_key[key])
        add(giro, d(8), -29.9, tx("s6"), "Demo", category=cat("Restaurant und Freizeit"), locked=True)  # wiederkehrend, ohne Posten (Vorschlag)
        add(giro, d(24), -9.0 * _wave(w, 3, 0.1) * 2, tx("s5"), "Demo", category=cat("Lebensmittel"), locked=True)  # von Hand zugeordnet (lernt)
        if m % 2 == 0:
            add(giro, d(25), -19.4 * _wave(w, 4), tx("s10"), "Demo", category=cat("Gesundheit"), locked=True)
        # Umsätze, die die Regeln mit Suchen in, UND und Ausschluss treffen
        if m % 2 == 1:
            add(giro, d(11), -32.4 * _wave(w, 6), tx("tierbedarf"), tx("u_futter"), rule="Regel " + tx("p_tier"))
        if m in (4, 5):
            add(giro, d(14), -18.9 * _wave(w, 7), tx("heimwerker"), tx("u_erde"))
        if m % 3 == 1:
            add(giro, d(16), -3.8, tx("kiosk"), tx("u_zeitschrift"))
        # offene Umsätze: keine Regel greift, über beide Jahre und mehrere Monate verteilt, Gegenseiten mehrfach
        if m in (2, 6, 10):
            add(giro, d(19), -(6.0 + m / 4), tx("kiosk"), tx("u_lotto"), rule="keine Regel")
        if m in (1, 4, 7, 10):
            add(giro, d(17), -(5.99 + m / 10), tx("paketdienst"), tx("u_sendung"), rule="keine Regel")
        if m in (3, 9):
            add(giro, d(12), -(21.5 + m), tx("heimwerker"), tx("u_werkzeug"), rule="keine Regel")
        if (y, m) == (prev, 5):
            add(giro, d(21), -189.5, tx("werkstatt"), tx("u_inspektion"), rule="keine Regel")
        if (y, m) == (year, 11):
            add(giro, d(21), -240.1, tx("werkstatt"), tx("u_reparatur"), rule="keine Regel")
        if (y, m) == (year, 9):
            add(giro, d(8), -7.45, tx("paketdienst"), tx("u_sendung_tier"), rule="keine Regel")  # der Suchtext steht nur im Zweck: die Regel "nur Gegenseite" greift nicht
    # Steuerjahr: Spenden, Fachbuch (Einzelmarkierung), Handwerker (Kandidat)
    for y, m, dom, amount, note in ((prev, 3, 9, -50.0, tx("beleg_spende")), (prev, 12, 14, -50.0, ""), (year, 3, 9, -50.0, tx("beleg_spende")), (year, 12, 10, -60.0, "")):
        add(giro, date(y, m, dom), amount, tx("spendenverein"), tx("u_spende"), category=spenden, locked=True, tax_note=note)
    add(giro, date(prev, 10, 15), -29.9, tx("buchhandel"), tx("u_fachbuch"), category=cat("Kleidung und Haushalt"), locked=True,
        tax={"mode": "type", "tid": "work", "share": None, "note": tx("beleg_buch")})
    add(giro, date(year, 10, 15), -34.9, tx("buchhandel"), tx("u_fachbuch"), category=cat("Kleidung und Haushalt"), locked=True,
        tax={"mode": "type", "tid": "work", "share": None, "note": tx("beleg_buch")})
    add(giro, date(prev, 7, 8), -310.0, tx("handwerker"), tx("u_handwerk"), rule="keine Regel")  # Kandidat der Hinweisliste im Vorjahr
    add(giro, date(year, 6, 8), -420.0, tx("handwerker"), tx("u_handwerk"), rule="keine Regel")  # unmarkierter Kandidat im Steuerjahr
    # einzelne Ereignisse
    for y, amount in ((prev, 980.0), (year, 1450.0)):
        add(giro, date(y, 8, 12), -amount, tx("s8"), "Demo", category=cat("Restaurant und Freizeit"), locked=True)
    add(giro, date(year, 5, 14), 35.0, tx("s9"), "Demo", category=cat("Sonstige Einnahmen"), locked=True)
    add(giro, date(prev, 5, 14), 28.0, tx("s9"), "Demo", category=cat("Sonstige Einnahmen"), locked=True)
    # aufgeteilter Umsatz (ein Einkauf mit zwei Kategorien) im jüngsten Monat
    py, pm = _prev_month(today)
    sp_day = date(today.year, today.month, 4) if today.day >= 4 else date(py, pm, 4)
    add(giro, sp_day, -64.35, tx("s7"), "Demo", kind="split")
    # offene Umsätze der letzten Tage: nur automatisch in die Auffangkategorie gesetzt (Hofladen, wie oben von Hand gelernt)
    for back in (6, 3):
        add(giro, today - timedelta(days=back), -(7.8 + back / 10), tx("s5"), "Demo", category=cat("Sonstige Ausgaben"), rule="keine Regel")

    handy_rows = sorted((r for r in rows if r.get("item") == handy), key=lambda r: r["date"])
    if handy_rows:
        handy_rows[-1]["amount"] = -24.9  # letzte Abbuchung höher als geplant: Hinweis "Betrag geändert"

    # ---------------- Salden: Anfangsstände + laufende Umsätze; Zinsen auf dem Tagesgeld je Monat (auf den Stand am Monatsanfang)
    opening = {giro: 3200.0, tages: 4000.0, anlage: 8000.0}
    running = dict(opening)
    by_month: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for r in rows:
        by_month.setdefault((int(r["date"][:4]), int(r["date"][5:7])), []).append(r)
    interest_rows: list[dict[str, Any]] = []
    base_day = date(prev, 1, 1) - timedelta(days=1)
    for aid, bal in opening.items():
        store.set_balance(aid, base_day.isoformat(), bal)
    debt = 15120.0
    store.set_balance(loan, base_day.isoformat(), debt)
    for y, m in periods:
        iday = date(y, m, _last_day(y, m))
        interest = round(running[tages] * 0.025 / 12, 2)
        if iday <= today:
            interest_rows.append({"own": tages, "date": iday.isoformat(), "amount": interest, "who": tx("zinsen"), "purpose": "Demo",
                                  "category": cat("Sonstige Einnahmen"), "locked": True, "src": "bank"})
            running[tages] = round(running[tages] + interest, 2)
        for r in by_month.get((y, m), []):
            running[r["own"]] = round(running[r["own"]] + r["amount"], 2)
        running[anlage] = round(running[anlage] * 1.003 + 150.0, 2)  # Anlagekonto: nur Stände, keine Umsätze
        debt = round(debt - 260.0, 2)
        eom = iday if iday <= today else today
        for aid in (giro, tages, anlage):
            store.set_balance(aid, eom.isoformat(), running[aid])
        store.set_balance(loan, eom.isoformat(), debt)
    rows += interest_rows

    # ---------------- Umsätze anlegen
    n_key = 0
    bid_of: list[tuple[str, dict[str, Any]]] = []
    for r in sorted(rows, key=lambda r: r["date"]):
        n_key += 1
        base = {"counterparty": r["who"], "purpose": r["purpose"], "amount": r["amount"], "date": r["date"], "valuta": r["date"], "own_account": r["own"]}
        if r.get("kind") == "split":  # ein Einkauf, auf zwei Kategorien aufgeteilt
            sp = [{"id": "s1", "amount": -40.1, "category": cat("Lebensmittel"), "note": ""},
                  {"id": "s2", "amount": round(r["amount"] + 40.1, 2), "category": cat("Drogerie"), "note": ""}]
            bid = store.add_booking(source="bank", category=None, splits=sp, locked=True, rule="aufgeteilt", type="Kartenzahlung", key=f"demo-{n_key}", **base)
        elif r.get("kind") == "collective" and r.get("split"):  # frühere Sammelabbuchungen sind schon auf ihre Verträge aufgeteilt
            sp = [{"id": f"s{n}", "amount": -a, "category": cat("Versicherungen"), "note": f"{nr} {period}", "item": coll_items[k], "contract": nr}
                  for n, (k, nr, a, period) in enumerate(r["parts"], 1)]
            bid = store.add_booking(source="bank", category=None, splits=sp, locked=True, rule="aufgeteilt", type="Basislastschrift", key=f"demo-{n_key}", **base)
        elif r.get("locked"):  # von Hand zugeordnet (oder gesperrt): bleibt, wie es ist
            src = r.get("src") or "manual"
            bid = store.add_booking(source=src, category=r["category"], locked=True, type="Manuell" if src == "manual" else "Gutschrift",
                                    **({"key": f"demo-{n_key}"} if src == "bank" else {}), **base)
        else:  # Bank-Umsatz: Zuordnung genau so, wie sie die Regeln des Programms ergeben (damit "Regeln neu anwenden" nichts ändert)
            rec = {"source": "bank", "type": "Umbuchung" if r.get("kind") == "transfer" else "SEPA", "key": f"demo-{n_key}",
                   "iban": store.accounts[r["target"]].get("number") if r.get("kind") == "transfer" else None, "locked": False, "posted": True, **base}
            if r.get("rule") == "keine Regel":
                rec["type"] = "Kartenzahlung"
            c = booking_logic.classify(rec, store.items, store.accounts, store.rules)
            category = c["category"] or (cat(c["category_name"]) if c["category_name"] else None)
            bid = store.add_booking(**rec, category=category, item=c["item"], kind=c["kind"], account=c["account"], rule=c["rule"])
        bid_of.append((bid, r))
    # Steuerjahr: Beleghinweise und Einzelmarkierungen
    for bid, r in bid_of:
        if r.get("tax_note"):
            store.set_booking_tax(bid, note=r["tax_note"])
        if r.get("tax"):
            t = r["tax"]
            store.set_booking_tax(bid, mode=t["mode"], tid=t["tid"], share=t["share"], note=t["note"])
    # Teilzahlung mit Rest (Mobilfunk, solange der Monat noch nicht gebucht ist; Sportclub immer, der Monat bleibt offen)
    if today.day < 20:
        store.add_partial(handy, cur_ym, 8.0, today.isoformat())
    store.add_partial(sport, cur_ym, 15.0, today.isoformat())

    # Steuerjahr: Zuordnung zu Steuerarten (die Steuerarten selbst sind vorbelegt), Anteil absetzbar
    tax_links = [("item", haft, "provision", 100.0), ("item", internet, "work", 50.0), ("item", steuerberatung, "advice", 100.0), ("category", spenden, "donation", 100.0)]
    for kind, target, tid, share in tax_links:
        store.tax_set_link(kind, target, tid, share)
    meta["tax_links"] = [f"{kind}:{target}" for kind, target, _, _ in tax_links]
    meta["tax_before"] = had_tax

    # Budgets (Lebensmittel ok, Mobilität überschritten, Restaurant im Rahmen)
    store.update_category(cat("Lebensmittel"), budget=280.0, budget_carry=False, budget_from=ym(1))
    store.update_category(cat("Mobilität"), budget=100.0, budget_carry=False, budget_from=ym(1))
    store.update_category(cat("Restaurant und Freizeit"), budget=150.0, budget_carry=False, budget_from=ym(1))

    # ---------------- Depot: Fonds mit Einmalkauf und Sparplan (Gruppe im Unterdepot 01), Anleihen- und Rohstoff-Fonds, Geldmarkt-Fonds im Unterdepot 02,
    # Aktie mit Kauf, Verkauf, Ausschüttung und Kursalarm, Watchlist-ETF als Vergleichswert
    depot = store.add_depot(name=tx("depot"), owners=[DEMO_OWNER], kind="Depot", bank=tx("bank"), number=DEMO_DEPOT_NUMBER)
    pos_kw = dict(depot=depot, owner=DEMO_OWNER)
    fonds = store.add_position(name=tx("pos"), asset_class=tx("kl_aktien"), isin=DEMO_ISIN["pos"], ud="01", group=tx("gruppe"), **pos_kw)
    anleihen = store.add_position(name=tx("anleihen"), asset_class=tx("kl_anleihen"), isin=DEMO_ISIN["anleihen"], ud="01", group=tx("gruppe"), **pos_kw)
    rohstoff = store.add_position(name=tx("rohstoff"), asset_class=tx("kl_rohstoffe"), isin=DEMO_ISIN["rohstoff"], ud="01", group=tx("gruppe"), **pos_kw)
    geldmarkt = store.add_position(name=tx("geldmarkt"), asset_class=tx("kl_geld"), isin=DEMO_ISIN["geldmarkt"], ud="02", **pos_kw)
    aktie = store.add_position(name=tx("aktie"), asset_class=tx("kl_aktien"), alert_high=60.0, **pos_kw)
    etf = store.add_position(name=tx("etf"), asset_class=tx("etf_klasse"), watch=True)
    days = sorted({date(year, m, dd) for m in range(1, today.month + 1) for dd in (1, 5, 10, 15, 20, 25) if date(year, m, dd) <= today} | {today})
    for dt in days:
        t = (dt - date(year, 1, 1)).days / 30.0
        store.set_price(fonds, dt.isoformat(), round(72.0 + 1.5 * t + 0.9 * ((dt.day * 3 + dt.month) % 5 - 2) / 2, 2))
        store.set_price(aktie, dt.isoformat(), round(40.0 + 1.9 * t + 0.7 * ((dt.day * 5 + dt.month) % 5 - 2), 2))
        store.set_price(etf, dt.isoformat(), round(95.0 + 1.1 * t + 0.6 * ((dt.day * 2 + dt.month) % 5 - 2), 2))
        store.set_price(anleihen, dt.isoformat(), round(48.0 + 0.12 * t + 0.25 * ((dt.day * 3 + dt.month) % 5 - 2), 2))
        store.set_price(rohstoff, dt.isoformat(), round(84.0 + 0.2 * t + 0.6 * ((dt.day * 7 + dt.month) % 5 - 2), 2))
        store.set_price(geldmarkt, dt.isoformat(), round(100.0 + 0.04 * t + 0.03 * ((dt.day + dt.month) % 5 - 2), 2))

    def buy(pos: str, day: date, side: str, units: float, price: float, fees: float = 0.0, note: str = "Demo", **kw: Any) -> None:
        if day <= today:
            store.add_transaction(position=pos, date=day.isoformat(), side=side, units=units, price=price, fees=fees, note=note, **kw)

    first_buy = date(year, 1, 15)
    if first_buy <= today:
        buy(fonds, first_buy, "buy", 40.0, store.prices[fonds].get(first_buy.isoformat(), 72.0))
    buy(aktie, date(year, 2, 10), "buy", 15.0, 41.0, 1.0)
    buy(aktie, date(year, 9, 14), "sell", 5.0, 58.0, 1.0)
    buy(anleihen, date(year, 2, 12), "buy", 30.0, 48.2)
    buy(anleihen, date(year, 6, 18), "buy", 0.62, 49.8, 0.0, "Wiederanlage (Ertragsausschüttung), Demo", tax=4.9)
    buy(rohstoff, date(year, 4, 2), "buy", 12.0, 85.4)
    buy(geldmarkt, date(year, 3, 20), "buy", 10.0, 100.1)
    buy(geldmarkt, date(year, 9, 30), "sell", 4.0, 100.4)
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



def _tax_untouched(tax: dict[str, Any], language: str) -> bool:
    """True, wenn die Steuer-Einstellungen nur noch die vorbelegten Steuerarten ohne Zuordnung enthalten (so entstehen sie beim Laden der Demo)."""
    return not tax.get("links") and all(k in ("links", "types") for k in tax) and (tax.get("types") or taxyear.default_types(language)) == taxyear.default_types(language)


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
    tax = store.settings.get("tax")
    if isinstance(tax, dict):  # Steuerjahr: nur die Zuordnungen der Demo entfernen; nichts vom Nutzer
        for key in meta.get("tax_links") or []:
            (tax.get("links") or {}).pop(key, None)
        if not meta.get("tax_before") and _tax_untouched(tax, store.settings.get("language") or "de"):
            del store.settings["tax"]
    del store.settings["demo"]
    store.save()
    return {"entfernt": removed}
