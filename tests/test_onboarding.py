"""Tests der Einrichtungshilfe (Starterpaket, Demo-Daten, Checkliste) mit dem echten FinanzStore und Attrappen für Home Assistant.

Start: python -X utf8 -I tests/test_onboarding.py
"""

import copy
import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date
from unittest.mock import MagicMock

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"


class _Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = MagicMock(name=f"{self.__name__}.{name}")
        setattr(self, name, value)
        return value


class _Finder:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("homeassistant", "voluptuous"):
            return importlib.util.spec_from_loader(name, self)
        return None

    def create_module(self, spec):
        m = _Stub(spec.name)
        m.__path__ = []
        return m

    def exec_module(self, module):
        pass


sys.meta_path.insert(0, _Finder())
pkg = types.ModuleType("fco")
pkg.__path__ = [str(base)]
sys.modules["fco"] = pkg
for name in ("const", "migrations", "rhythm", "depot", "accounts", "bookings", "series", "snapshot", "contracts", "taxyear", "recurring", "budget", "onboarding", "paneldata", "store"):
    spec = importlib.util.spec_from_file_location(f"fco.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fco.{name}"] = mod
    spec.loader.exec_module(mod)
ob, bk, paneldata, FinanzStore = sys.modules["fco.onboarding"], sys.modules["fco.bookings"], sys.modules["fco.paneldata"], sys.modules["fco.store"].FinanzStore

TODAY = date(2026, 12, 1)
T6 = date(2026, 12, 8)  # Stand der Bilder und Beispieldateien (T-144, T-146)


def new_store() -> "FinanzStore":
    s = FinanzStore(MagicMock())
    s.settings["pnl_start"] = TODAY.isoformat()  # wie ensure_default_pnl_start beim Start
    return s


class StarterTest(unittest.TestCase):
    def test_starter_pack_creates_all_once(self):
        s = new_store()
        self.assertTrue(ob.is_empty(s))
        r = ob.apply_starter(s)
        self.assertEqual(r["angelegt"], len(bk.CATEGORIES))
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))
        r2 = ob.apply_starter(s)  # zweimal: nichts doppelt
        self.assertEqual(r2, {"angelegt": 0, "vorhanden": len(bk.CATEGORIES)})
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))
        self.assertFalse(ob.is_empty(s))

    def test_starter_contains_rent_and_utilities(self):
        """T-061: Miete und Nebenkosten stehen im Starterpaket, deutsch und englisch (ohne Doppelte)."""
        s = new_store()
        ob.apply_starter(s)
        names = {c["name"] for c in s.categories.values()}
        self.assertTrue({"Miete", "Nebenkosten"} <= names)
        e = new_store()
        ob.apply_starter(e, language="en")
        self.assertTrue({"Rent", "Utilities and service charges"} <= {c["name"] for c in e.categories.values()})
        e.category_by_name("Miete")  # deutscher Name findet die englische Kategorie
        self.assertEqual(len(e.categories), len(bk.CATEGORIES))
        self.assertEqual(ob.apply_starter(e)["angelegt"], 0)

    def test_starter_subset_and_unknown(self):
        s = new_store()
        self.assertEqual(ob.apply_starter(s, ["Gehalt", "Lebensmittel"])["angelegt"], 2)
        with self.assertRaises(ValueError):
            ob.apply_starter(s, ["Gibt es nicht"])
        self.assertEqual(len(s.categories), 2)

    def test_existing_category_is_reused(self):
        s = new_store()
        s.add_category(name="lebensmittel", direction="expense")
        r = ob.apply_starter(s, ["Lebensmittel"])
        self.assertEqual(r["angelegt"], 0)
        self.assertEqual(len(s.categories), 1)


class StatusTest(unittest.TestCase):
    def test_checklist_follows_data(self):
        s = new_store()
        st = ob.status(s)
        self.assertTrue(st["empty"])
        self.assertFalse(any(x["done"] for x in st["steps"]))
        ob.apply_starter(s, ["Gehalt"])
        s.add_account(name="Konto")
        done = {x["key"]: x["done"] for x in ob.status(s)["steps"]}
        self.assertTrue(done["categories"] and done["accounts"])
        self.assertFalse(done["items"] or done["bookings"] or done["depot"] or done["prices"])
        self.assertFalse(ob.status(s)["empty"])

    def test_dismiss(self):
        s = new_store()
        self.assertFalse(ob.status(s)["dismissed"])
        ob.dismiss(s)
        self.assertTrue(ob.status(s)["dismissed"])
        ob.dismiss(s, False)
        self.assertFalse(ob.status(s)["dismissed"])


class DemoTest(unittest.TestCase):
    def test_demo_loads_and_panel_data_builds(self):
        s = new_store()
        r = ob.apply_demo(s, TODAY)
        self.assertGreater(r["items"], 2)
        self.assertGreater(r["bookings"], 3)
        self.assertTrue(ob.demo_active(s))
        data = paneldata.build_data(s, "2026-12", TODAY)
        self.assertTrue(data["onboarding"]["demo"])
        self.assertFalse(data["onboarding"]["empty"])
        self.assertGreater(data["snapshot"]["net_worth"], 0)
        self.assertGreater(data["portfolio"]["totals"]["value"], 0)
        self.assertEqual(len(data["history"]["net_worth"]) > 10, True)
        for b in s.bookings.values():  # jede Demo-Buchung hat eine existierende Kategorie (aufgeteilte je Teil)
            for c in ([sp["category"] for sp in b["splits"]] if b.get("splits") else [b["category"]]):
                self.assertIn(c, s.categories)

    def test_demo_remove_restores_exactly(self):
        s = new_store()
        before = copy.deepcopy(s._as_dict())
        ob.apply_demo(s, TODAY)
        self.assertNotEqual(s._as_dict(), before)
        ob.remove_demo(s)
        self.assertEqual(s._as_dict(), before)
        self.assertTrue(ob.is_empty(s))
        self.assertEqual(s.pnl_start, TODAY.isoformat())

    def test_demo_remove_keeps_own_data(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        own_cat = s.add_category(name="Eigene Kategorie", direction="expense")
        own_acc = s.add_account(name="Mein Konto")
        s.set_balance(own_acc, "2026-12-01", 123.0)
        ob.remove_demo(s)
        self.assertEqual(list(s.categories), [own_cat])
        self.assertEqual(list(s.accounts), [own_acc])
        self.assertEqual(s.balances, {own_acc: {"2026-12-01": 123.0}})
        self.assertFalse(s.items or s.bookings or s.positions or s.transactions or s.depots or s.prices or s.actuals)

    def test_demo_needs_empty_install(self):
        s = new_store()
        s.add_account(name="Echtes Konto")
        with self.assertRaises(ValueError):
            ob.apply_demo(s, TODAY)
        self.assertFalse(ob.demo_active(s))
        self.assertEqual(len(s.accounts), 1)

    def test_demo_twice_and_remove_without_demo(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        with self.assertRaises(ValueError):
            ob.apply_demo(s, TODAY)
        ob.remove_demo(s)
        with self.assertRaises(ValueError):
            ob.remove_demo(s)

    def test_demo_isins_are_invented_and_never_looked_up(self):
        """T-146: Demo-Fonds tragen erfundene ISINs (für den Import der Beispiel-Abrechnung); die Kursabfrage überspringt sie über `demo_position_ids`."""
        s = new_store()
        ob.apply_demo(s, TODAY)
        with_isin = {pid for pid, p in s.positions.items() if p.get("isin")}
        self.assertEqual(len(with_isin), 4)
        self.assertTrue(all(s.positions[pid]["isin"].startswith("DE000DEMO") for pid in with_isin))
        self.assertEqual(ob.demo_position_ids(s), set(s.positions))
        ob.remove_demo(s)
        self.assertEqual(ob.demo_position_ids(s), set())

    def test_pnl_start_restored_when_none(self):
        s = FinanzStore(MagicMock())
        ob.apply_demo(s, TODAY)
        self.assertIsNotNone(s.pnl_start)
        ob.remove_demo(s)
        self.assertIsNone(s.pnl_start)


class DemoContentTest(unittest.TestCase):
    """T-095: die Demo-Daten decken das Jahr ab und füllen jeden Reiter und Dialog."""

    def setUp(self):
        self.s = new_store()
        ob.apply_demo(self.s, TODAY)

    def test_two_years_accounts_and_loan(self):
        s = self.s
        months = {b["date"][:7] for b in s.bookings.values()}
        self.assertEqual(months, {f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)})  # T-146: Vorjahr und laufendes Jahr
        accs = {a["name"]: aid for aid, a in s.accounts.items()}
        self.assertEqual(len(accs), 4)
        used = {b.get("own_account") for b in s.bookings.values()}
        self.assertEqual(used, {accs["Demo-Girokonto"], accs["Demo-Tagesgeld"]})  # jeder Umsatz hat ein Konto, beide Konten haben Umsätze
        self.assertTrue(s.accounts[accs["Demo-Darlehen"]]["liability"])
        self.assertTrue(s.accounts[accs["Demo-Tagesgeld"]]["rate"] and s.accounts[accs["Demo-Tagesgeld"]]["interest"])

    def test_balances_match_bookings(self):
        s = self.s
        used = {b.get("own_account") for b in s.bookings.values()}
        for aid in (a for a, x in s.accounts.items() if not x.get("liability") and a in used):  # das Anlagekonto hat nur Stände
            hist = s.balances[aid]
            first = min(hist)
            total = round(hist[first] + sum(b["amount"] for b in s.bookings.values() if b.get("own_account") == aid), 2)
            self.assertAlmostEqual(hist[max(hist)], total, places=2)

    def test_transfers_cancel_out(self):
        s = self.s
        tr = [b for b in s.bookings.values() if b["kind"] == "transfer"]
        self.assertGreaterEqual(len(tr), 20)
        self.assertEqual(round(sum(b["amount"] for b in tr), 2), 0.0)
        self.assertTrue(all(b["posted"] for b in tr))

    def test_features_have_content(self):
        s = self.s
        d = paneldata.build_data(s, "2026-12", TODAY)
        self.assertTrue(any(i.get("extra", {}).get("contract_end") for i in s.items.values()))
        self.assertTrue(s.settings.get("partials"))
        self.assertTrue(any(b.get("splits") for b in s.bookings.values()))
        self.assertTrue(any(c.get("budget") for c in s.categories.values()))
        self.assertTrue(any(p.get("watch") for p in s.positions.values()))
        self.assertGreaterEqual(len(s.positions), 3)
        self.assertTrue(any(t.get("plan_id") for t in s.transactions.values()))
        self.assertTrue(any(t["side"] == "sell" for t in s.transactions.values()))
        self.assertTrue(any(p.get("distributions") for p in s.positions.values()))
        self.assertTrue(d["onboarding"]["demo"])

    def test_hints_suggestions_and_alerts(self):
        s = self.s
        rec = sys.modules.get("fco.recurring") or self._load("recurring")
        found = rec.detect(s.bookings, s.rules, TODAY, posten=s.items)
        self.assertTrue(any("fitness" in f["pattern"] for f in found), found)
        kinds = {a["kind"] for a in rec.alerts(s.items, s.bookings, TODAY)}
        self.assertIn("notice", kinds)
        self.assertIn("amount_changed", kinds)
        learn = bk.learn_suggestions(s.bookings, s.rules, bk.LEARN_DEFAULT)
        self.assertTrue(any("hofladen" in x["pattern"] for x in learn), learn)
        budgets = self._load("budget").status(s.categories, bk.spending_by_category_month(s.bookings, s.categories), "2026-11")
        self.assertTrue({r["level"] for r in budgets} >= {"ok", "warn", "over"}, [(r["name"], r["level"]) for r in budgets])

    def test_rules_keep_demo_stable(self):
        """„Regeln neu anwenden“ verändert die Demo-Zuordnung nicht."""
        s = self.s
        plan = bk.reclassify_plan(s.bookings, s.items, s.accounts, s.rules, s.find_category)
        self.assertEqual(plan, [])

    def test_removal_is_exact_with_partials(self):
        s = self.s
        ob.remove_demo(s)
        self.assertTrue(ob.is_empty(s))
        self.assertNotIn("partials", s.settings)

    def _load(self, name):
        spec = importlib.util.spec_from_file_location(f"fco.{name}", base / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[f"fco.{name}"] = mod
        spec.loader.exec_module(mod)
        return mod


class Phase6dDemoTest(unittest.TestCase):
    """T-146: die Demo-Daten zeigen alle neuen Funktionen von v0.19.0 (Steuerjahr, Monatsstatus, Posten, Sammelabbuchung, Vertragsende, Regeln, Konten, Depot, offene Umsätze)."""

    def setUp(self):
        self.s = FinanzStore(MagicMock())
        self.s.settings["pnl_start"] = T6.isoformat()
        ob.apply_demo(self.s, T6)
        self.name = {i: v["name"] for i, v in self.s.items.items()}
        self.mods = {n: sys.modules[f"fco.{n}"] for n in ("taxyear", "contracts", "recurring", "rhythm", "paneldata")}

    def item(self, text):
        return next(i for i, n in self.name.items() if n.startswith(text))

    # ---- Steuerjahr
    def test_tax_year_sums_follow_the_assignments(self):
        s, tax = self.s, self.mods["taxyear"]
        rep = tax.report(s.bookings, s.categories, s.items, s.accounts, s.tax, 2026, "de")
        by = {g["id"]: g for g in rep["types"]}
        self.assertEqual(set(by), {"provision", "donation", "work"})
        self.assertEqual((by["provision"]["gross"], by["provision"]["deductible"]), (312.0, 312.0))  # Haftpflicht über den Posten
        self.assertEqual((by["donation"]["gross"], by["donation"]["deductible"]), (50.0, 50.0))  # Kategorie Spenden, nur die Spende bis heute
        internet = [e for e in by["work"]["entries"] if e["item"].startswith("Internet")]
        self.assertEqual(len(internet), 12)  # Januar bis Dezember (die Abbuchung am 3. liegt vor "heute")
        self.assertTrue(all(e["share"] == 50.0 and abs(e["deductible"] - e["gross"] / 2) <= 0.005 for e in internet))  # Anteil 50 % am Posten
        book = [e for e in by["work"]["entries"] if e["source"] == "manual"]
        self.assertEqual(len(book), 1)  # Einzelmarkierung am Umsatz
        self.assertEqual((book[0]["gross"], book[0]["share"], book[0]["note"]), (34.9, 100.0, "Beleg im Ordner Steuer"))
        self.assertEqual(round(rep["gross"], 2), round(sum(g["gross"] for g in rep["types"]), 2))

    def test_tax_year_hints_and_two_years(self):
        s, tax = self.s, self.mods["taxyear"]
        rep26 = tax.report(s.bookings, s.categories, s.items, s.accounts, s.tax, 2026, "de")
        rep25 = tax.report(s.bookings, s.categories, s.items, s.accounts, s.tax, 2025, "de")
        self.assertEqual([(c["counterparty"], c["gross"]) for c in rep26["candidates"]], [("Handwerker Beispiel GmbH", 420.0)])  # unmarkierter Kandidat
        self.assertEqual([(m["name"], m["gross"]) for m in rep26["missing"]], [("Steuerberatung (Demo)", 180.0)])  # Vorjahr gezahlt, dieses Jahr nicht
        self.assertEqual(rep25["missing"], [])
        self.assertEqual({g["id"] for g in rep25["types"]}, {"provision", "donation", "work", "advice"})
        self.assertEqual([g["gross"] for g in rep25["types"] if g["id"] == "donation"], [100.0])
        self.assertEqual(rep25["count"], 17)
        # Beleghinweis an der Spende
        notes = [e["note"] for g in rep25["types"] for e in g["entries"] if e["note"]]
        self.assertIn("Spendenbescheinigung liegt vor", notes)

    def test_removal_keeps_user_tax_settings(self):
        s = self.s
        own = s.add_category(name="Eigene", direction="expense")
        s.tax_set_link("category", own, "church", 100.0)
        ob.remove_demo(s)
        self.assertEqual(s.settings["tax"]["links"], {f"category:{own}": {"type": "church", "share": 100.0}})

    # ---- Monatsstatus und Posten
    def test_month_status_has_every_state(self):
        d = self.mods["paneldata"].build_data(self.s, "2026-12", T6)
        ms = d["month_status"]
        st = {self.name[i]: r["status"] for i, r in ms["rows"].items()}
        self.assertEqual(st["Miete (Demo)"], "booked")
        self.assertEqual(st["Sportclub Beitrag (Demo)"], "partial")
        self.assertEqual(st["Wasser Abschlag (Demo)"], "expected")
        self.assertEqual(st["Streaming (Demo)"], "overdue")
        self.assertEqual(st["Abfallgebühr (Demo)"], "auto")
        for key in ("booked", "partial", "expected", "overdue", "auto"):
            self.assertGreaterEqual(ms["counts"][key], 1, key)

    def test_items_without_bookings_and_contract_end(self):
        s = self.s
        active = set(bk.item_activity(s.items, s.categories, s.bookings, T6))
        quiet = {self.name[i] for i in s.items if i not in active}
        self.assertEqual(quiet, {"Steuerberatung (Demo)", "Zeitschrift Abo (Demo)", "Glasfaser (Demo)"})
        alerts = self.mods["recurring"].alerts(s.items, s.bookings, T6)
        expired = [a for a in alerts if a["kind"] == "contract_expired"]
        self.assertEqual([a["name"] for a in expired], ["Zeitung Abo (Demo)"])
        self.assertIn("notice", {a["kind"] for a in alerts})  # zweiter Posten: Vertragsende in der Zukunft (Kündigungsfrist)
        future = s.items[self.item("Mobilfunk")]["extra"]["contract_end"]
        self.assertGreater(future, T6.isoformat())
        self.assertLess(s.items[self.item("Zeitung")]["extra"]["contract_end"], T6.isoformat())
        self.assertNotIn("end", s.items[self.item("Zeitung")])

    # ---- Sammelabbuchung
    def test_collective_booking_is_detected_and_older_ones_are_split(self):
        s, ct = self.s, self.mods["contracts"]
        coll = sorted((b for b in s.bookings.values() if "9.0000001.11" in (b.get("purpose") or "")), key=lambda b: b["date"])
        self.assertEqual(len(coll), 24)
        last = coll[-1]
        info = ct.detect(last)
        self.assertTrue(info["ok"] and info["n"] == 2)
        self.assertEqual(round(sum(p["amount"] for p in info["parts"]), 2), last["amount"])  # Summe = Umsatzbetrag
        prop = ct.proposal(last, s.items, s.categories)
        self.assertEqual({p["item_name"] for p in prop["parts"]}, {"Hausrat (Demo)", "Rechtsschutz (Demo)"})
        self.assertTrue(all(p["category"] for p in prop["parts"]))
        self.assertFalse(last.get("splits"))  # noch nicht aufgeteilt
        done = coll[-2]
        self.assertEqual([p["contract"] for p in done["splits"]], ["9.0000001.11", "9.0000002.22"])
        self.assertEqual(round(sum(p["amount"] for p in done["splits"]), 2), done["amount"])
        self.assertEqual({s.items[i]["extra"]["Vertragsnummer"] for i in (self.item("Hausrat"), self.item("Rechtsschutz"))}, {"9.0000001.11", "9.0000002.22"})

    # ---- Regeln
    def test_rules_show_warnings_and_new_fields(self):
        s = self.s
        ov = bk.rules_overview(s.bookings, s.items, s.rules)
        status = {r["pattern"]: ov[rid]["status"] for rid, r in s.rules.items()}
        self.assertEqual(status["Supermarkt"], "never")  # greift nie: die erste Regel deckt alles ab
        self.assertEqual(status["Tanzschule"], "nohit")
        self.assertEqual(status["Tierbedarf"], "ok")
        rules = {r["pattern"]: r for r in s.rules.values()}
        self.assertEqual(rules["Tierbedarf"]["pattern_in"], "counterparty")
        self.assertEqual((rules["Heimwerker"]["and_pattern"], rules["Heimwerker"]["and_in"]), ("Garten", "purpose"))
        self.assertEqual((rules["Kiosk"]["not_pattern"], rules["Kiosk"]["not_in"]), ("Lotto", "purpose"))
        # "nur Gegenseite": der Suchtext im Zweck genügt nicht, UND und Ausschluss lassen Umsätze offen
        by_purpose = {b["purpose"]: b for b in s.bookings.values()}
        self.assertEqual(by_purpose["Sendung Tierbedarf Beispiel"]["rule"], "keine Regel")
        self.assertEqual(by_purpose["Werkzeug"]["rule"], "keine Regel")
        self.assertEqual(by_purpose["Lotto Einsatz"]["rule"], "keine Regel")
        self.assertEqual(by_purpose["Garten Erde"]["rule"], "Regel Heimwerker")
        self.assertEqual(by_purpose["Zeitschrift"]["rule"], "Regel Kiosk")

    # ---- Konten, offene Umsätze, Budgets, Depot
    def test_balance_history_and_savings_rate(self):
        s = self.s
        for aid, a in s.accounts.items():
            self.assertGreaterEqual(len(s.balances[aid]), 24, a["name"])
        anlage = next(a for a, x in s.accounts.items() if x["name"] == "Demo-Anlagekonto")
        self.assertFalse(any(b.get("own_account") == anlage for b in s.bookings.values()))
        tages = next(x for x in s.accounts.values() if x["name"] == "Demo-Tagesgeld")
        self.assertEqual((tages["rate"], tages["interest"]), (800.0, 2.5))
        tr = [b for b in s.bookings.values() if b["kind"] == "transfer" and b["amount"] > 0]
        self.assertEqual({b["amount"] for b in tr}, {800.0})  # Umbuchung = Sparrate

    def test_open_bookings_spread_over_months_and_years(self):
        s = self.s
        open_ = [b for b in s.bookings.values() if not b.get("locked") and b.get("rule") == "keine Regel"]
        self.assertGreaterEqual(len(open_), 20)
        self.assertEqual({b["date"][:4] for b in open_}, {"2025", "2026"})
        self.assertGreaterEqual(len({b["date"][:7] for b in open_}), 12)
        counts = {}
        for b in open_:
            counts[b["counterparty"]] = counts.get(b["counterparty"], 0) + 1
        self.assertGreaterEqual(sum(1 for n in counts.values() if n >= 3), 3)  # Gegenseiten mehrfach: Gruppierung

    def test_budgets_alerts_for_the_dashboard(self):
        s = self.s
        rows = self._budget(s)
        self.assertTrue({r["level"] for r in rows} >= {"ok", "warn", "over"}, [(r["name"], r["level"]) for r in rows])
        self.assertTrue(any(p.get("alert_high") for p in s.positions.values()))

    def _budget(self, s):
        return sys.modules["fco.budget"].status(s.categories, bk.spending_by_category_month(s.bookings, s.categories), "2026-11")

    def test_depot_with_classes_group_and_reinvestment(self):
        s = self.s
        classes = {p.get("asset_class") for p in s.positions.values() if not p.get("watch")}
        self.assertEqual(classes, {"Aktien", "Anleihen", "Rohstoffe", "Geldmarkt"})
        group = [p for p in s.positions.values() if p.get("group")]
        self.assertEqual(len(group), 3)
        self.assertEqual({(p["depot"], p["ud"], p["group"]) for p in group}, {(group[0]["depot"], "01", "Strategie Demo")})
        depot = s.depots[group[0]["depot"]]
        self.assertEqual(depot["number"], "99990001")
        wieder = [t for t in s.transactions.values() if "Wiederanlage" in (t.get("note") or "")]
        self.assertEqual(len(wieder), 1)
        self.assertEqual(wieder[0]["tax"], 4.9)
        self.assertTrue(any(t["side"] == "sell" and s.positions[t["position"]]["asset_class"] == "Geldmarkt" for t in s.transactions.values()))
        d = self.mods["paneldata"].build_data(s, "2026-12", T6)
        self.assertGreater(d["portfolio"]["totals"]["value"], 0)

    # ---- für jedes "heute"
    def test_every_start_date_loads_and_removes_exactly(self):
        tax = self.mods["taxyear"]
        for today in (date(2026, 1, 1), date(2026, 1, 31), date(2026, 2, 28), date(2028, 2, 29), date(2026, 6, 30), date(2026, 12, 31), date(2027, 1, 1)):
            s = FinanzStore(MagicMock())
            s.settings["pnl_start"] = today.isoformat()
            before = copy.deepcopy(s._as_dict())
            ob.apply_demo(s, today)
            data = paneldata.build_data(s, today.strftime("%Y-%m"), today)
            self.assertIn(data["month_status"]["counts"]["booked"] + data["month_status"]["counts"]["expected"], range(1, 40), today)
            tax.report(s.bookings, s.categories, s.items, s.accounts, s.tax, today.year, "de")
            plan = bk.reclassify_plan(s.bookings, s.items, s.accounts, s.rules, s.find_category)
            self.assertEqual(plan, [], today)  # "Regeln neu anwenden" ändert nichts
            ob.remove_demo(s)
            self.assertEqual(s._as_dict(), before, today)


class EnglishTest(unittest.TestCase):
    def test_starter_pack_in_english(self):
        s = new_store()
        r = ob.apply_starter(s, language="en")
        self.assertEqual(r["angelegt"], len(bk.CATEGORIES))
        names = {c["name"] for c in s.categories.values()}
        self.assertIn("Groceries", names)
        self.assertIn("Salary", names)
        self.assertNotIn("Lebensmittel", names)
        self.assertEqual(s.settings["language"], "en")
        # Richtung und Symbol stimmen
        by = {c["name"]: c for c in s.categories.values()}
        self.assertEqual(by["Salary"]["direction"], "income")
        self.assertEqual(by["Groceries"]["icon"], "mdi:cart")
        # zweiter Lauf, auch mit deutschen Namen: nichts doppelt
        self.assertEqual(ob.apply_starter(s, ["Lebensmittel", "Gehalt"])["angelegt"], 0)
        self.assertEqual(ob.apply_starter(s, ["Groceries"])["angelegt"], 0)
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))

    def test_german_stays_default(self):
        s = new_store()
        ob.apply_starter(s, ["Lebensmittel"])
        self.assertEqual([c["name"] for c in s.categories.values()], ["Lebensmittel"])
        self.assertEqual(s.language, "de")

    def test_rules_find_english_categories(self):
        """Die Standardregeln nennen deutsche Namen; sie müssen die englisch benannte Kategorie finden statt eine zweite anzulegen."""
        s = new_store()
        ob.apply_starter(s, ["Lebensmittel"], language="en")
        cid = next(iter(s.categories))
        self.assertEqual(s.category_by_name("Lebensmittel"), cid)
        self.assertEqual(s.category_by_name("Groceries"), cid)
        self.assertEqual(s.category_by_name("groceries"), cid)
        self.assertEqual(len(s.categories), 1)

    def test_missing_category_is_created_in_installation_language(self):
        s = new_store()
        s.set_language("en")
        s.category_by_name("Sonstige Ausgaben")
        self.assertEqual([c["name"] for c in s.categories.values()], ["Other expenses"])
        s2 = new_store()
        s2.category_by_name("Sonstige Ausgaben")
        self.assertEqual([c["name"] for c in s2.categories.values()], ["Sonstige Ausgaben"])

    def test_own_category_names_are_not_translated(self):
        s = new_store()
        s.set_language("en")
        cid = s.category_by_name("Hundesteuer")
        self.assertEqual(s.categories[cid]["name"], "Hundesteuer")

    def test_unknown_starter_name_in_either_language(self):
        s = new_store()
        with self.assertRaises(ValueError):
            ob.apply_starter(s, ["Groceries", "Does not exist"])

    def test_default_language_from_home_assistant_only_once(self):
        s = new_store()
        s.ensure_default_language("en-GB")
        self.assertEqual(s.language, "en")
        s.ensure_default_language("de")  # spätere Starts ändern nichts
        self.assertEqual(s.language, "en")
        s2 = new_store()
        s2.ensure_default_language("de")
        self.assertEqual(s2.language, "de")
        s3 = new_store()
        s3.ensure_default_language(None)
        self.assertEqual(s3.language, "de")

    def test_demo_in_english_and_exact_removal(self):
        s = new_store()
        before = copy.deepcopy(s._as_dict())
        ob.apply_demo(s, TODAY, language="en")
        texts = [c["name"] for c in s.categories.values()] + [i["name"] for i in s.items.values()] + [a["name"] for a in s.accounts.values()]
        self.assertIn("Rent (demo)", texts)
        self.assertIn("Housing", texts)
        self.assertIn("Demo checking account", texts)
        self.assertIn("Groceries", texts)
        self.assertFalse(any("Miete" in t or "Wohnen" in t for t in texts))
        self.assertTrue(any(b["counterparty"].startswith("Example") for b in s.bookings.values()))
        data = paneldata.build_data(s, "2026-12", TODAY)
        self.assertGreater(data["snapshot"]["net_worth"], 0)
        ob.remove_demo(s)
        after = s._as_dict()
        after["settings"] = {k: v for k, v in after["settings"].items() if k != "language"}  # die gewählte Sprache bleibt bewusst
        self.assertEqual(after, before)

    def test_demo_german_default_unchanged(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        self.assertIn("Miete (Demo)", [i["name"] for i in s.items.values()])


if __name__ == "__main__":
    unittest.main(verbosity=1)
