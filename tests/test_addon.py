"""Test der Add-on-Schnittstelle (T-262, Dienst import_transactions) mit erfundenen Daten und dem echten FinanzStore.

Start: python -X utf8 -I tests/test_addon.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest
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
pkg = types.ModuleType("fct")
pkg.__path__ = [str(base)]
sys.modules["fct"] = pkg
for name in ("const", "migrations", "rhythm", "bankstatement", "bookings", "store", "addon"):
    spec = importlib.util.spec_from_file_location(f"fct.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fct.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fct.bookings"]
FinanzStore = sys.modules["fct.store"].FinanzStore


addon = sys.modules["fct.addon"]
bs = sys.modules["fct.bankstatement"]
OWN = "DE00123456780000000001"
OTHER = "DE00123456780000000002"


def tx(**kw):
    return {"date": "2026-11-10", "amount": -12.5, "counterparty": "Testladen", "purpose": "Einkauf 1", "type": "Lastschrift", **kw}


def payload(transactions=None, iban=OWN, balance=None, **kw):
    acc = {"iban": iban, "transactions": [tx()] if transactions is None else transactions}
    if balance:
        acc["balance"] = balance
    return {"version": 1, "source": "test-addon", "accounts": [acc], **kw}


def new_store(liability=False):
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    s.aid = s.add_account(name="Giro", number="DE00 1234 5678 0000 0000 01", liability=liability)
    return s


def run(s, p, dry=False, balances=False):
    return addon.run(s, p, dry, balances, "EUR", "2026-12-29T10:00")


class Import(unittest.TestCase):
    def test_dry_run_writes_nothing(self):
        s = new_store()
        r = run(s, payload(balance={"date": "2026-11-30", "amount": 100}), dry=True, balances=True)
        self.assertEqual((r["neu"], r["staende_zu_setzen"]), (1, 1))
        self.assertEqual((s.bookings, s.import_log(), s.balances.get(s.aid)), ({}, [], None))
        self.assertEqual(s.categories, {})

    def test_import_and_repeat_without_duplicates(self):
        s = new_store()
        r = run(s, payload())
        self.assertEqual((r["neu"], r["konten"]), (1, [{"konto": "Giro", "iban_ende": "0001", "anzahl": 1}]))
        b = next(iter(s.bookings.values()))
        self.assertEqual((b["own_account"], b["source"], b["import_id"]), (s.aid, "bank", r["protokoll_id"]))
        again = run(s, payload())
        self.assertEqual((again.get("neu", 0), again["duplikate"], len(s.bookings), len(s.import_log())), (0, 1, 1, 1))
        self.assertNotIn("protokoll_id", again)  # kein leerer Protokolleintrag bei wiederholtem Abruf

    def test_identical_transactions_stay_two(self):
        s = new_store()
        self.assertEqual(run(s, payload([tx(), tx()]))["neu"], 2)
        self.assertEqual(run(s, payload([tx(), tx()])).get("neu", 0), 0)
        self.assertEqual(run(s, payload([tx(), tx(), tx()]))["neu"], 1)

    def test_overlap_with_file_import(self):
        s = new_store()
        old = {"date": "2026-11-10", "valuta": "2026-11-10", "amount": -12.5, "type": "SEPA-Lastschrift",
               "counterparty": "TESTLADEN", "purpose": "EINKAUF 1", "iban": None, "own_account": s.aid}
        old["key"] = bs.booking_key(old)
        p = bk.plan_import(s.bookings, [old], s.items, s.accounts, s.rules, s.category_by_name, [])
        s.apply_import(p["add"], p["remove"], p["stats"], p["skipped"], "2026-12-01T10:00")
        r = run(s, payload())
        self.assertEqual((r["duplikate"], len(s.bookings)), (1, 1))

    def test_deleted_stays_deleted_and_undo(self):
        s = new_store()
        run(s, payload())
        s.delete_booking(next(iter(s.bookings)))
        self.assertEqual(run(s, payload())["geloescht_uebersprungen"], 1)
        s2 = new_store()
        iid = run(s2, payload(balance={"date": "2026-11-30", "amount": 100}), balances=True)["protokoll_id"]
        self.assertEqual(s2.balances[s2.aid], {"2026-11-30": 100.0})
        s2.undo_import(iid, dry_run=False)
        self.assertEqual((s2.bookings, s2.balances.get(s2.aid, {})), ({}, {}))

    def test_balance_only_and_liability(self):
        for liability, expected in ((False, -50.0), (True, 50.0)):
            s = new_store(liability)
            p = payload([], balance={"date": "2026-11-30", "amount": -50})
            r = run(s, p, balances=True)
            self.assertEqual(s.balances[s.aid], {"2026-11-30": expected})
            self.assertIn("protokoll_id", r)
            self.assertNotIn("protokoll_id", run(s, p, balances=True))

    def test_balance_not_set_by_default(self):
        s = new_store()
        run(s, payload(balance={"date": "2026-11-30", "amount": 100}))
        self.assertIsNone(s.balances.get(s.aid))

    def test_unknown_account_pending_foreign(self):
        s = new_store()
        r = run(s, payload(iban=OTHER))
        self.assertEqual((r["unbekannte_konten"], r["unbekannte_konten_iban"], s.bookings, len(s.accounts)), (["\u20260002"], [OTHER], {}, 1))
        r = run(s, payload([tx(status="pending"), tx(currency="USD"), tx(currency="EUR")]))
        self.assertEqual((r["vorgemerkt_uebersprungen"], r["fremdwaehrung_uebersprungen"], r["neu"]), (1, 1, 1))


class Eingaben(unittest.TestCase):
    def test_invalid(self):
        bad = [
            payload(version=2), payload(source="x" * 31), payload(source=""), {"version": 1, "source": "a", "accounts": []},
            payload(iban="123"), payload([tx(date="10.11.2026")]), payload([tx(date="2026-02-30")]), payload([tx(amount="12")]),
            payload([tx(amount=float("nan"))]), payload([tx(amount=True)]), payload([tx(betrag=1)]), payload([tx(status="x")]),
            payload([tx(purpose=5)]), payload(["x"]), payload([tx()] * 5001), payload(balance={"date": "2026-11-30"}),
            {"version": 1, "source": "a", "accounts": [{"iban": OWN}, {"iban": OWN}]},
        ]
        for i, p in enumerate(bad):
            s = new_store()
            with self.assertRaises(ValueError, msg=str(i)) as ctx:
                run(s, p)
            self.assertNotIn(OWN, str(ctx.exception))
            self.assertEqual(s.bookings, {})


if __name__ == "__main__":
    unittest.main()
