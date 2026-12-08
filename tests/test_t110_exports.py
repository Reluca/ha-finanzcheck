"""T-110: Umsatz-Exporte je Konto (CAMT.052, MT940 mit Tagesblöcken, CSV mit Saldospalte, PDF-Umsatzliste). Nur erfundene Daten.

Start: python -X utf8 -I tests/test_t110_exports.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc110")
pkg.__path__ = [str(base)]
sys.modules["fc110"] = pkg
for name in ("rhythm", "bankstatement", "structured", "csvimport", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fc110.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc110.{name}"] = mod
    spec.loader.exec_module(mod)
st, bs, cv, bk = (sys.modules[f"fc110.{n}"] for n in ("structured", "bankstatement", "csvimport", "bookings"))

IBAN = "DE02120300000000202051"  # Prüfziffern passen zu BLZ 12030000 / Konto 202051

CAMT52 = """<?xml version="1.0" encoding="ISO-8859-1" ?>
<Document xmlns="urn:iso:std:schema:iso:tech:xsd:camt.052.001.08"><BkToCstmrAcctRpt><Rpt>
<Acct><Id><IBAN>%s</IBAN></Id></Acct>
<Bal><Tp><CdOrPrtry><Cd>OPBD</Cd></CdOrPrtry></Tp><Amt Ccy="EUR">1000.00</Amt><CdtDbtInd>CRDT</CdtDbtInd><Dt><Dt>2026-12-01</Dt></Dt></Bal>
<Bal><Tp><CdOrPrtry><Cd>CLBD</Cd></CdOrPrtry></Tp><Amt Ccy="EUR">1088.50</Amt><CdtDbtInd>CRDT</CdtDbtInd><Dt><Dt>2026-12-03</Dt></Dt></Bal>
<Ntry><Amt Ccy="EUR">11.50</Amt><CdtDbtInd>DBIT</CdtDbtInd><Sts>BOOK</Sts><BookgDt><Dt>2026-12-02</Dt></BookgDt><ValDt><Dt>2026-12-02</Dt></ValDt>
 <NtryDtls><TxDtls><RltdPties><Cdtr><Nm>B\xe4ckerei M\xfcller</Nm></Cdtr></RltdPties><RmtInf><Ustrd>Brot</Ustrd></RmtInf></TxDtls></NtryDtls></Ntry>
<Ntry><Amt Ccy="EUR">100.00</Amt><CdtDbtInd>CRDT</CdtDbtInd><Sts>BOOK</Sts><BookgDt><Dt>2026-12-03</Dt></BookgDt><ValDt><Dt>2026-12-03</Dt></ValDt>
 <NtryDtls><TxDtls><RltdPties><Dbtr><Nm>Anna</Nm></Dbtr></RltdPties><RmtInf><Ustrd>Geschenk</Ustrd></RmtInf></TxDtls></NtryDtls></Ntry>
<Ntry><Amt Ccy="EUR">5.00</Amt><CdtDbtInd>DBIT</CdtDbtInd><Sts>PDNG</Sts><BookgDt><Dt>2026-12-03</Dt></BookgDt></Ntry>
</Rpt></BkToCstmrAcctRpt></Document>""" % IBAN

MT940 = """:20:STARTUMS
:25:12030000/0000202051
:28C:0
:60F:C261201EUR1000,00
:61:2612011201DR10,00NDDTKREF+
:86:105?00Lastschrift?20Strom Dezember?32Stadtwerke
:62F:C261201EUR990,00
-
:20:STARTUMS
:25:12030000/0000202051
:28C:0
:60F:C261201EUR990,00
:61:2612031203CR100,00NTRFKREF+
:86:166?00Gutschrift?20Geschenk?32Anna
:62F:C261203EUR1090,00
-
"""

CSV = (
    "Bezeichnung Auftragskonto;IBAN Auftragskonto;Buchungstag;Valutadatum;Name Zahlungsbeteiligter;Buchungstext;Verwendungszweck;Betrag;Waehrung;Saldo nach Buchung\n"
    f"Giro;{IBAN};03.12.2026;03.12.2026;Anna;Gutschrift;Geschenk;100,00;EUR;1.088,50\n"
    f"Giro;{IBAN};02.12.2026;02.12.2026;Baeckerei;Kartenzahlung;Brot;-11,50;EUR;988,50\n"
)

PDF = f"""Filterparameter 01.12.2026 - 03.12.2026 Buchungsdatum, absteigend
EUR+1.088,50(Endsaldo)Giro
Anna
DE89370400440532013000
Geschenk
 +100,00 EUR
03.12.2026
Baeckerei
Brot
 -11,50 EUR
02.12.2026
EUR+1.000,00(Startsaldo)
BIC GENODEF1XXX Datum 03.12.2026
IBAN {IBAN} Uhrzeit 15:00:39
Kontoinhaber Max Muster Abgefragt von Max Muster
Umsätze
Seite 1 von 1
Kundenportale unserer Verbundpartner
"""


class ExportTests(unittest.TestCase):
    def test_camt052_report_with_latin1_and_pending(self):
        r = st.build_import([("a.xml", CAMT52.encode("iso-8859-1"))])
        self.assertEqual(r["problems"], [])
        s = r["statements"][0]
        self.assertEqual((s["own_iban"], s["anzahl"], s["anfangssaldo"], s["endsaldo"], s["saldo_ok"]), (IBAN, 2, 1000.0, 1088.5, True))
        self.assertTrue(any("vorgemerkt" in h for h in r["hinweise"]))
        self.assertEqual(r["payload"]["bookings"][0]["counterparty"], "Bäckerei Müller")

    def test_mt940_iban_from_account_and_day_blocks_merged(self):
        self.assertEqual(st.iban_from_account("12030000", "202051"), IBAN)
        r = st.build_import([("a.mta", MT940.encode())])
        self.assertEqual(r["problems"], [])
        s = r["statements"][0]
        self.assertEqual((s["own_iban"], s["anzahl"], s["anfangssaldo"], s["endsaldo"], s["saldo_ok"]), (IBAN, 2, 1000.0, 1090.0, True))
        self.assertEqual(r["hinweise"], [])

    def test_mt940_broken_block_chain_is_reported(self):
        r = st.build_import([("a.mta", MT940.replace(":60F:C261201EUR990,00", ":60F:C261201EUR995,00").encode())])
        self.assertTrue(any("schließt nicht an" in p for p in r["problems"]))
        self.assertIsNone(r["payload"])

    def test_csv_own_iban_and_balance_column(self):
        r = cv.build_import([("a.csv", CSV.encode())])
        self.assertEqual(r["problems"], [])
        s = r["statements"][0]
        self.assertEqual((s["own_iban"], s["anfangssaldo"], s["endsaldo"], s["saldo_ok"]), (IBAN, 1000.0, 1088.5, True))
        self.assertEqual({b["own_iban"] for b in r["payload"]["bookings"]}, {IBAN})

    def test_csv_balance_mismatch_is_flagged_not_blocked(self):
        r = cv.build_import([("a.csv", CSV.replace("988,50", "900,00").encode())])
        self.assertIsNotNone(r["payload"])
        self.assertFalse(r["statements"][0]["saldo_ok"])
        self.assertTrue(any("Saldospalte" in h for h in r["hinweise"]))

    def test_csv_without_balance_column_unchanged(self):
        plain = "Buchungstag;Betrag;Verwendungszweck\n02.12.2026;-1,00;A\n"
        r = cv.build_import([("a.csv", plain.encode())])
        self.assertEqual((r["statements"][0]["saldo_ok"], r["statements"][0]["own_iban"]), (None, None))

    def test_pdf_umsatzliste(self):
        r = bs.build_import([("u.pdf", PDF)])
        self.assertEqual(r["problems"], [])
        s = r["statements"][0]
        self.assertEqual((s["layout"], s["own_iban"], s["anzahl"], s["anfangssaldo"], s["endsaldo"], s["saldo_ok"]), ("umsatzliste", IBAN, 2, 1000.0, 1088.5, True))
        b = r["payload"]["bookings"]
        self.assertEqual([(x["date"], x["amount"], x["counterparty"]) for x in b], [("2026-12-02", -11.5, "Baeckerei"), ("2026-12-03", 100.0, "Anna")])
        self.assertEqual(b[1]["iban"], "DE89370400440532013000")

    def test_pdf_umsatzliste_wrong_balance_is_rejected(self):
        r = bs.build_import([("u.pdf", PDF.replace("1.088,50", "1.099,50"))])
        self.assertIsNone(r["payload"])
        self.assertTrue(any("Saldo weicht" in p for p in r["problems"]))

    def test_all_formats_agree_and_account_is_detected(self):
        camt = st.build_import([("a.xml", CAMT52.encode("iso-8859-1"))])["payload"]["bookings"]
        csv_ = cv.build_import([("a.csv", CSV.encode())])["payload"]["bookings"]
        pdf = bs.build_import([("u.pdf", PDF)])["payload"]["bookings"]
        sig = lambda bl: sorted((b["date"], b["amount"]) for b in bl)
        self.assertEqual(sig(camt), sig(csv_))
        self.assertEqual(sig(camt), sig(pdf))
        accounts = {"G": {"name": "Giro", "number": "DE02 1203 0000 0000 2020 51"}}
        r = bk.assign_accounts(csv_, [{"datei": "a.csv", "own_iban": IBAN}], accounts)
        self.assertEqual(r["missing"], [])
        self.assertEqual({b["own_account"] for b in csv_}, {"G"})

    def test_export_after_statement_is_not_duplicated(self):
        """Erst Export importieren, später der Auszug (anderes Format, anderer Text): keine Doppelten."""
        existing = {str(i): {**{k: v for k, v in b.items() if k not in ("datei", "own_iban")}, "source": "bank", "own_account": "G"}
                    for i, b in enumerate(cv.build_import([("a.csv", CSV.encode())])["payload"]["bookings"])}
        new = [{"date": "2026-12-02", "valuta": "2026-12-02", "amount": -11.5, "type": "Lastschrift", "counterparty": "Baeckerei", "purpose": "Brot Filiale 3", "iban": None, "key": "x1", "own_account": "G"},
               {"date": "2026-12-03", "valuta": "2026-12-03", "amount": 100.0, "type": "Gutschrift", "counterparty": "Anna", "purpose": "Geschenk Weihnachten", "iban": None, "key": "x2", "own_account": "G"}]
        p = bk.plan_import(existing, new, {}, {}, {}, lambda n: n, [])
        self.assertEqual((len(p["add"]), p["stats"]["duplikate"]), (0, 2))


if __name__ == "__main__":
    unittest.main()
