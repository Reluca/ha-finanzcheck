"""Tests für CAMT.053- und MT940-Import (T-028, erfundene Beispieldaten). Start: python -X utf8 -I tests/test_structured.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc10")
pkg.__path__ = [str(base)]
sys.modules["fc10"] = pkg
for name in ("rhythm", "bankstatement", "structured"):
    spec = importlib.util.spec_from_file_location(f"fc10.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc10.{name}"] = mod
    spec.loader.exec_module(mod)
st = sys.modules["fc10.structured"]

CAMT = """<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:schema:iso:tech:xsd:camt.053.001.02">
 <BkToCstmrStmt><Stmt>
  <Acct><Id><IBAN>DE02120300000000202051</IBAN></Id></Acct>
  <Bal><Tp><CdOrPrtry><Cd>OPBD</Cd></CdOrPrtry></Tp><Amt Ccy="EUR">1000.00</Amt><CdtDbtInd>CRDT</CdtDbtInd><Dt><Dt>2026-11-01</Dt></Dt></Bal>
  <Bal><Tp><CdOrPrtry><Cd>CLBD</Cd></CdOrPrtry></Tp><Amt Ccy="EUR">3505.30</Amt><CdtDbtInd>CRDT</CdtDbtInd><Dt><Dt>2026-11-30</Dt></Dt></Bal>
  <Ntry><Amt Ccy="EUR">3000.00</Amt><CdtDbtInd>CRDT</CdtDbtInd><Sts>BOOK</Sts><BookgDt><Dt>2026-11-03</Dt></BookgDt><ValDt><Dt>2026-11-03</Dt></ValDt>
   <NtryDtls><TxDtls><RltdPties><Dbtr><Nm>Muster GmbH</Nm></Dbtr><DbtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></DbtrAcct></RltdPties>
   <RmtInf><Ustrd>Gehalt November</Ustrd></RmtInf></TxDtls></NtryDtls></Ntry>
  <Ntry><Amt Ccy="EUR">514.70</Amt><CdtDbtInd>DBIT</CdtDbtInd><Sts>BOOK</Sts><BookgDt><Dt>2026-11-10</Dt></BookgDt><ValDt><Dt>2026-11-11</Dt></ValDt>
   <NtryDtls><TxDtls><RltdPties><Cdtr><Nm>Stadtwerke</Nm></Cdtr></RltdPties><RmtInf><Ustrd>Strom</Ustrd><Ustrd>Vertrag 12345</Ustrd></RmtInf></TxDtls></NtryDtls></Ntry>
  <Ntry><Amt Ccy="EUR">20.00</Amt><CdtDbtInd>DBIT</CdtDbtInd><RvslInd>true</RvslInd><Sts>BOOK</Sts><BookgDt><Dt>2026-11-12</Dt></BookgDt><AddtlNtryInf>Storno Karte</AddtlNtryInf></Ntry>
  <Ntry><Amt Ccy="EUR">99.99</Amt><CdtDbtInd>DBIT</CdtDbtInd><Sts>PDNG</Sts><BookgDt><Dt>2026-11-29</Dt></BookgDt></Ntry>
 </Stmt></BkToCstmrStmt></Document>""".encode()

MT = (
    "{1:F01TESTDEFFAXXX0000000000}{2:O9400000000000TESTDEFFAXXX00000000000000000000N}{4:\r\n"
    ":20:STARTUMS\r\n:25:12030000/0000202051\r\n:28C:00001/001\r\n:60F:C261101EUR1000,00\r\n"
    ":61:2611031103C3000,00NTRFNONREF\r\n:86:051?00Gehalt?10901?20Gehalt?21November?32Muster GmbH?31?30?33?34\r\n"
    ":61:2611101111D514,70NMSCNONREF\r\n:86:008?00Lastschrift?20Strom Vertrag?2112345?32Stadtwerke\r\n"
    ":62F:C261130EUR3485,30\r\n-}\r\n"
).encode("cp1252")


class CamtTests(unittest.TestCase):
    def test_detect(self):
        self.assertEqual(st.detect(CAMT), "camt053")
        self.assertEqual(st.detect(MT), "mt940")
        self.assertIsNone(st.detect(b"Datum;Betrag\n1;2\n"))

    def test_parse(self):
        acc = st.parse_camt053(CAMT)[0]
        self.assertEqual(acc.iban, "DE02120300000000202051")
        self.assertEqual((acc.opening, acc.closing), (1000.0, 3505.3))
        self.assertEqual(acc.pending, 1)
        amounts = [b["amount"] for b in acc.bookings]
        self.assertEqual(amounts, [3000.0, -514.7, 20.0])  # Storno einer Lastschrift = Gutschrift
        self.assertEqual(acc.bookings[0]["counterparty"], "Muster GmbH")
        self.assertEqual(acc.bookings[0]["iban"], "DE89370400440532013000")
        self.assertEqual(acc.bookings[1]["purpose"], "Strom Vertrag 12345")
        self.assertEqual(acc.bookings[1]["valuta"], "2026-11-11")
        self.assertEqual(acc.check(), 0.0)

    def test_entity_rejected(self):
        evil = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><Document><Stmt/></Document>'
        with self.assertRaises(ValueError):
            st.parse_camt053(evil)

    def test_broken_xml(self):
        with self.assertRaises(ValueError):
            st.parse_camt053(b"<Document><Stmt>")


class Mt940Tests(unittest.TestCase):
    def test_parse(self):
        acc = st.parse_mt940(MT)[0]
        self.assertEqual(acc.iban, "DE02120300000000202051")
        self.assertEqual((acc.opening, acc.closing), (1000.0, 3485.3))
        self.assertEqual([b["amount"] for b in acc.bookings], [3000.0, -514.7])
        b0, b1 = acc.bookings
        self.assertEqual(b0["counterparty"], "Muster GmbH")
        self.assertIn("Gehalt November", b0["purpose"])
        self.assertEqual(b1["counterparty"], "Stadtwerke")
        self.assertEqual(b1["date"], "2026-11-11")
        self.assertEqual(acc.check(), 0.0)

    def test_debit_opening_and_year_change(self):
        data = (":20:X\n:25:DE02120300000000202051\n:60F:D261231EUR10,00\n:61:2701020102C5,00NTRFNONREF\n:86:Freitext Zweck\n:62F:D270102EUR5,00\n").encode()
        acc = st.parse_mt940(data)[0]
        self.assertEqual(acc.opening, -10.0)
        self.assertEqual(acc.bookings[0]["date"], "2027-01-02")
        self.assertEqual(acc.bookings[0]["purpose"], "Freitext Zweck")
        self.assertEqual(acc.check(), 0.0)

    def test_latin1(self):
        data = (":20:X\n:60F:C261101EUR0,00\n:61:2611031103C1,00NTRFNONREF\n:86:?20Grüße?32Müller\n:62F:C261130EUR1,00\n").encode("cp1252")
        b = st.parse_mt940(data)[0].bookings[0]
        self.assertEqual(b["counterparty"], "Müller")
        self.assertEqual(b["purpose"], "Grüße")

    def test_bad_61(self):
        with self.assertRaises(ValueError):
            st.parse_mt940(b":20:X\n:60F:C261101EUR0,00\n:61:kaputt\n")


class BuildTests(unittest.TestCase):
    def test_ok(self):
        r = st.build_import([("a.xml", CAMT), ("b.sta", MT)])
        self.assertEqual(r["problems"], [])
        self.assertEqual(len(r["statements"]), 2)
        self.assertTrue(all(s["saldo_ok"] for s in r["statements"]))
        self.assertTrue(any("vorgemerkt" in h for h in r["hinweise"]))
        self.assertEqual(r["new"], 5)
        keys = [b["key"] for b in r["payload"]["bookings"]]
        self.assertEqual(len(keys), len(set(keys)))

    def test_unreadable_file_is_skipped_others_import(self):
        """T-087: eine nicht lesbare Datei blockiert die anderen nicht; sind alle unlesbar, wird abgelehnt."""
        r = st.build_import([("a.xml", CAMT), ("kaputt.sta", b":20:X\n:61:kaputt\n")])
        self.assertEqual(r["problems"], [])
        self.assertIsNotNone(r["payload"])
        self.assertEqual([s["datei"] for s in r["skipped"]], ["kaputt.sta"])
        r = st.build_import([("kaputt.sta", b":20:X\n:61:kaputt\n")])
        self.assertIsNone(r["payload"])
        self.assertTrue(r["problems"])

    def test_saldo_mismatch_blocks(self):
        bad = CAMT.replace(b"3505.30", b"3505.31")
        r = st.build_import([("a.xml", bad)])
        self.assertIsNone(r["payload"])
        self.assertTrue(any("abweicht" in p or "weicht" in p for p in r["problems"]))

    def test_without_balances_hint(self):
        data = b":20:X\n:61:2611031103C1,00NTRFNONREF\n:86:?20Zweck\n:62F:C261130EUR1,00\n"
        r = st.build_import([("c.sta", data)])
        self.assertIsNone(r["statements"][0]["saldo_ok"])
        self.assertTrue(r["hinweise"])
        self.assertIsNotNone(r["payload"])

    def test_merge_existing_no_duplicates(self):
        first = st.build_import([("a.xml", CAMT)])["payload"]
        again = st.build_import([("a.xml", CAMT)], first)["payload"]
        self.assertEqual(len(again["bookings"]), len(first["bookings"]))

    def test_identical_bookings_unique_keys(self):
        entry = CAMT[CAMT.index(b"<Ntry>"):CAMT.index(b"</Ntry>") + 7]
        doubled = CAMT.replace(entry, entry + entry).replace(b"3505.30", b"6505.30")
        r = st.build_import([("d.xml", doubled)])
        keys = [b["key"] for b in r["payload"]["bookings"]]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(r["new"], 4)

    def test_unknown_format(self):
        r = st.build_import([("x.txt", b"hallo")])
        self.assertTrue(r["problems"])
        self.assertIsNone(r["payload"])

    def test_is_structured(self):
        self.assertTrue(st.is_structured([("a", CAMT), ("b", MT)]))
        self.assertFalse(st.is_structured([("a", CAMT), ("b", b"x;y")]))
        self.assertFalse(st.is_structured([]))


if __name__ == "__main__":
    unittest.main()
