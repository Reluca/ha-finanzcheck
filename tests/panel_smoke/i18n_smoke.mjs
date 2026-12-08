// Übersetzungs-Prüfung des Panels: rendert alle Reiter, öffnet alle Formulare/Dialoge und prüft, dass im englischen Modus
// kein deutscher Text mehr durchkommt (jeder Text braucht einen Eintrag im Wörterbuch EN am Ende von panel.js).
// Aufruf: node tests/panel_smoke/i18n_smoke.mjs <panel.js> <daten.json> [<leer.json>] [--list]
import fs from "node:fs";
import vm from "node:vm";

const args = process.argv.slice(2).filter((a) => !a.startsWith("--"));
const [panelPath, dataPath, emptyPath] = args;
const listOnly = process.argv.includes("--list");
const data = JSON.parse(fs.readFileSync(dataPath, "utf-8"));
const source = fs.readFileSync(panelPath, "utf-8");

// Alles, was als Nutzerdaten im Datensatz steht (Namen, Gegenseiten, Verwendungszwecke ...), ist kein Oberflächentext.
const dataStrings = new Set();
(function walk(v) { if (typeof v === "string") dataStrings.add(v.trim()); else if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === "object") Object.values(v).forEach(walk); })({ ...data, onboarding: undefined });  // Texte der Checkliste liefert das Backend: sie sind Oberflächentext, keine Nutzerdaten (T-060)

// Dehnbare Attrappe für DOM-Elemente: nimmt innerHTML entgegen und tut sonst nichts
const fakeEl = () => {
  const store = { _h: "" };
  return new Proxy(function () {}, {
    get: (t, k) => (k === "innerHTML" ? store._h : k in store ? store[k] : k === Symbol.toPrimitive ? () => "" : k === "dataset" ? {} : k === "style" ? {} : k === "classList" ? { add() {}, remove() {} } : (...a) => (k === "querySelectorAll" ? [] : fakeEl())),
    set: (t, k, v) => { store[k] = v; if (k === "innerHTML") { store._h = v; shown.push(v); } else if (k === "textContent") shown.push(String(v)); return true; },
    apply: () => fakeEl(),
  });
};
const shown = [];
const shadow = {
  _h: "", listeners: {}, addEventListener(t, f) { this.listeners[t] = f; }, appendChild() {}, querySelector() { return null; }, querySelectorAll() { return []; },
  set innerHTML(v) { this._h = v; shown.push(v); }, get innerHTML() { return this._h; },
};
let Cls = null;
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const ctx = {
  HTMLElement, customElements: { get: () => undefined, define: (_n, c) => { Cls = c; } }, Intl, console, setTimeout, TextDecoder, globalThis: null, __fcTrack: true,
  document: { body: { appendChild() {} }, createElement: () => fakeEl() }, URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} }, confirm: () => false, FormData: class { append() {} },
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(source, ctx);
if (!Cls) throw new Error("Panel nicht registriert");
const { trText, EN } = vm.runInContext("({ trText, EN })", ctx);
const missed = ctx.__fcMissed;

let bad = 0;
const el = new Cls();
const sent = [];
el._hass = { language: "en", locale: { language: "en" }, fetchWithAuth: async () => ({ ok: true, status: 200, blob: async () => ({}), json: async () => ({ ok: true }) }), callWS: async (m) => { sent.push(m); return m.type === "finanzcheck/data" ? data : { id: "x1", report: {}, geaendert: 0, geprueft: 0, angelegt: 0, vorhanden: 0 }; } };
await el.load();
// Steuerjahr (T-115): Auswertung aus make_data.py (<daten>.tax.json) als Antwort des Dienstes
const taxFile = dataPath + ".tax.json";
if (fs.existsSync(taxFile)) {
  const taxRep = JSON.parse(fs.readFileSync(taxFile, "utf-8")), keepTax = el._hass.callWS;
  el._hass.callWS = async (m) => (m.service === "get_tax_report" ? { response: taxRep } : m.service === "export_tax_year" ? { response: { rows: 0 } } : keepTax(m));
  el._taxYear = 2026; await el.taxFetch();
}

// 1. Alle Reiter und Filter
for (const tab of ["overview", "month", "bookings", "tax", "items", "depot", "accounts", "import", "tools"]) { el._tab = tab; el.render(); }
// Steuerjahr: Reiter mit Daten, Dialoge, Formulare
{
  el._tab = "tax"; el.render();
  el.do_tax_types(); el.do_tax_links(); el.do_tax_type_new(); el.do_tax_type_edit("health"); el.do_tax_link_new(); el.do_tax_link_edit("item:i_barm"); el.do_tax_link_edit("category:c_sonst");
  const bid = Object.keys(el._data.bookings)[0]; el.do_tax_booking(bid); el.do_booking_tax(bid);
  for (const id of Object.keys(el._data.bookings)) el.do_tax_booking(id);
  await el.do_tax_export("pdf"); await el.do_tax_export("csv");
  el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
}
el._tab = "bookings";
for (const f of ["all", "open", "variable", "fixed", "transfer", "income", "manual"]) { el._bfilter = f; el.render(); }
el._showArchived = true; for (const tab of ["items", "depot", "accounts"]) { el._tab = tab; el.render(); } el._showArchived = false;
el._openGroups.add("d1|01|"); el._tab = "depot"; el.render();
// Einrichtungs-Zustände
const D = el._data;
const steps = ["Kategorien anlegen (Starterpaket oder eigene)", "Konten mit aktuellem Stand eintragen", "Feste Posten anlegen (Miete, Gehalt, Versicherungen …)", "Kontoumsätze importieren (PDF oder CSV) oder Ausgaben von Hand erfassen", "Depot und Positionen anlegen (optional)", "Kurse abrufen (optional)"]
  .map((label, i) => ({ key: "s" + i, label, done: i % 2 === 1, tab: ["items", "accounts", "items", "import", "depot", "import"][i] }));
for (const o of [{ empty: true, demo: false, dismissed: false }, { empty: false, demo: false, dismissed: false }, { empty: false, demo: true, dismissed: false }, { empty: false, demo: false, dismissed: true }]) {
  D.onboarding = { ...o, steps, starter_count: 25 }; for (const tab of ["overview", "tools", "import", "bookings"]) { el._tab = tab; el.render(); }
}
if (emptyPath) { const keep = el._data; el._data = JSON.parse(fs.readFileSync(emptyPath, "utf-8")); for (const tab of ["overview", "month", "bookings", "tax", "items", "depot", "accounts", "import", "tools"]) { el._tab = tab; el.render(); } el._data = keep; }
el._data = D; el._tab = "overview"; el.render();
// Importprotokoll, Rückgängig-Vorschau, gemerkte gelöschte Umsätze
{
  // Meldung "keine neuen Umsätze": je nach Grund (T-045)
  {
    const only = (d) => el.noNewHtml(d);
    const checks = [[{ geloescht_uebersprungen: 2 }, "von dir gelöschte", "schon importiert"], [{ duplikate: 3 }, "schon importiert", "gelöschte"], [{ duplikate: 1, geloescht_uebersprungen: 1 }, "schon importiert", null], [{}, "in dieser Datei", "schon importiert"]];
    for (const [d, must, mustNot] of checks) {
      const html = only(d);
      if (!html.includes(must)) { console.log("FEHLT:", JSON.stringify(d), must); process.exitCode = 1; }
      if (mustNot && html.includes(mustNot)) { console.log("FALSCH:", JSON.stringify(d), mustNot); process.exitCode = 1; }
      el.showInfo("Kontoauszug geprüft", html);
    }
    if (!only({ duplikate: 1, geloescht_uebersprungen: 1 }).includes("gelöschte")) { console.log("FEHLT: beide Gründe"); process.exitCode = 1; }
    // mögliche Dubletten (T-059): Probelauf-Block mit Tabelle und Zählhinweis, leer ohne Treffer
    const pl = [{ date: "2026-11-12", amount: -12.5, text: "Edeka", existing_date: "2026-11-10", existing_text: "Edeka" }];
    const ph = el.possibleHtml(pl, 5);
    if (!ph.includes("Mögliche Dubletten") || !ph.includes("5 mögliche Dubletten, angezeigt werden die ersten 1.") || !ph.includes("Edeka")) { console.log("FEHLT: mögliche Dubletten"); process.exitCode = 1; }
    if (el.possibleHtml([], 0) !== "" || el.possibleHtml(undefined, undefined) !== "") { console.log("FALSCH: ohne mögliche Dubletten muss der Block leer sein"); process.exitCode = 1; }
    el.showInfo("Kontoauszug geprüft", ph);
    // Regelvorschlag nach manueller Zuordnung (T-005): Angebot mit und ohne änderbare Umsätze, Weg über das Backend, Regelformular
    {
      const cid = Object.keys(data.categories || {})[0];
      const sug = (n) => ({ pattern: "edeka", category: cid, item: null, sign: "out", aehnliche: 4, aenderbar: n, beispiele: n ? [{ date: "2026-11-10", amount: -12.5, text: "Edeka" }] : [] });
      for (const n of [2, 0]) {
        const html = el.suggestHtml(sug(n));
        if (!html.includes("Vorgeschlagene Regel") || !html.includes("edeka") || (n === 0) !== html.includes("Alle haben schon diese Zuordnung")) { console.log("FALSCH: Regelvorschlag", n); process.exitCode = 1; }
        el.showInfo("Regel für ähnliche Umsätze anlegen?", html);
      }
      const keepWS = el._hass.callWS;
      el._hass.callWS = async (m) => (m.service === "suggest_rule" ? { response: { vorschlag: sug(1) } } : keepWS(m));
      await el.offerRule("b1");
      if (!el._suggest || el._suggest.s.pattern !== "edeka") { console.log("FEHLT: Angebot nach suggest_rule"); process.exitCode = 1; }
      el.do_rule_suggest();
      el._hass.callWS = async (m) => (m.service === "suggest_rule" ? { response: { vorschlag: null } } : keepWS(m));
      el._suggest = null; await el.offerRule("b1");
      if (el._suggest) { console.log("FALSCH: ohne Vorschlag kein Angebot"); process.exitCode = 1; }
      el._hass.callWS = keepWS;
    }
    // Positionsverlauf (T-007): Kennzahlen, Zeilen mit Ausschüttung, Löschweg
    {
      const keepWS = el._hass.callWS;
      const hist = { position: "p1", name: "Fonds X", last_price: 12.5, last_price_date: "2026-11-30",
        summary: { units: 10, eingesetzt: 100, erloes: 0, ausschuettungen: 5, gebuehren: 1, steuern: 1, wert: 125, kursgewinn: 25, wertentwicklung: 30, rendite_prozent: 30, oversold: false },
        rows: [{ kind: "buy", id: "t1", date: "2026-01-02", units: 10, price: 10, fees: 1, tax: null, note: "", gross: 100, cash: -101, units_after: 10, net_invested_after: 101 },
          { kind: "dividend", id: "d1", date: "2026-05-02", units: null, price: null, fees: 0, tax: 1, note: "", gross: 5, cash: 5, units_after: 10, net_invested_after: 96 }] };
      el._hass.callWS = async (m) => (m.service === "get_position_history" ? { response: hist } : keepWS(m));
      await el.do_pos_history("p1");
      const last = [...shown].reverse().find((h) => String(h).includes("Fonds X")) || "";
      if (!last.includes("Distribution") || !last.includes("dist-del") || !last.includes("Return on invested")) { console.log("FEHLT: Verlaufsdialog"); process.exitCode = 1; }
      el._hass.callWS = keepWS;
    }
    // Renditen, Jahresentwicklung, wiederkehrende Zahlungen und Hinweise (T-010, T-011, T-017, T-018)
    {
      const keepWS = el._hass.callWS;
      const cid = Object.keys(data.categories || {})[0];
      const resp = {
        get_returns: { complete: true, total_irr_prozent: 4.2, positions: [{ id: "p1", name: "Fonds X", irr_prozent: 5.1, twr: { prozent: 12.3, tage: 400, pa_prozent: 11.1 }, wertentwicklung: 30, eingesetzt: 100 }, { id: "p2", name: "Fonds X", irr_prozent: null, twr: null, wertentwicklung: null, eingesetzt: 5 }] },
        get_depot_history: { years: [{ year: 2025, eingezahlt: 100, davon_sparplan: 50, erloes: 0, ausschuettungen: 2, wert_ende: 110, wertzuwachs: 10, laufend: false }, { year: 2026, eingezahlt: 10, davon_sparplan: 10, erloes: 0, ausschuettungen: 0, wert_ende: null, wertzuwachs: null, laufend: true }] },
        get_item_alerts: { hinweise: [{ kind: "amount_changed", item: "i", name: "Strom", date: "2026-11-03", planned: 50, paid: 58, diff_percent: 16 }, { kind: "missing", item: "i", name: "Strom", month: "2026-11", due: "2026-11-03", planned: 50 }] },
        suggest_fixed_items: { vorschlaege: [{ pattern: "netflix", name: "Netflix", sign: "out", amount: 12.99, amount_median: 12.99, rhythm: "monthly", every: 1, day: 3, count: 4, first: "2026-08-03", last: "2026-11-03", category: cid, dates: [] }, { pattern: "x", name: "Versicherung", sign: "out", amount: 300, amount_median: 300, rhythm: "yearly", every: 12, day: 20, count: 2, first: "2025-11-20", last: "2026-11-20", category: null, dates: [] }] },
      };
      el._hass.callWS = async (m) => (resp[m.service] ? { response: resp[m.service] } : keepWS(m));
      await el.do_returns(); await el.do_depot_years(); await el.do_recurring_open();
      const html = [...shown].reverse().find((h) => String(h).includes("Detected recurring")) || "";
      if (!html.includes("Netflix") || !html.includes("Payment missing") || !html.includes("recurring-item")) { console.log("FEHLT: Erkennungsdialog"); process.exitCode = 1; }
      el.do_recurring_item("1");
      el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
      el._hass.callWS = keepWS;
    }
    // Budgets (T-020, T-021)
    {
      const keepWS = el._hass.callWS;
      const bud = (id, name, level, pct) => ({ id, name, budget: 100, carry: true, carry_in: 20, available: 120, spent: 90, remaining: 30, percent: pct, level, from: "2026-01", history: [{ month: "2026-10", spent: 50, available: 100 }, { month: "2026-11", spent: 130, available: 100 }] });
      el._hass.callWS = async (m) => (m.service === "get_budgets" ? { response: { month: "2026-11", budgets: [bud("c1", "Lebensmittel", "over", 108), bud("c2", "Freizeit", "warn", 85), bud("c3", "Reisen", "ok", 10)] } } : keepWS(m));
      await el.do_budgets_open();
      const html = [...shown].reverse().find((h) => String(h).includes("Budgets 2026")) || "";
      if (!html.includes("over budget") || !html.includes("80 % used") || !html.includes("budget-set")) { console.log("FEHLT: Budgetdialog"); process.exitCode = 1; }
      el._hass.callWS = keepWS;
    }
    // Kalender, Prognose, Ausreißer (T-019, T-022) und Kostenbasis-Verfahren (T-008)
    {
      const keepWS = el._hass.callWS;
      const resp = { calendar: { month: "2026-12", rows: [{ item: "i", name: "Miete", date: "2026-12-03", amount: 800, income: false, state: "paid", paid: 800 }, { item: "j", name: "Lohn", date: "2026-12-25", amount: 2000, income: true, state: "open", paid: null }, { item: "k", name: "Strom", date: "2026-12-01", amount: 50, income: false, state: "overdue", paid: null }],
        expense_total: 850, expense_open: 50, income_total: 2000, income_open: 2000 }, forecast: { month: "2026-12", kind: "forecast", booked: 900, open_fixed: 50, variable_rest: 210, forecast: 1160 },
        outliers: [{ id: "c", name: "Lebensmittel", spent: 520, usual: 300, limit: 400, months: 6 }] };
      el._hass.callWS = async (m) => (m.service === "get_outlook" ? { response: resp } : keepWS(m));
      await el.do_outlook_open();
      const html = [...shown].reverse().find((h) => String(h).includes("Calendar and forecast")) || "";
      if (!html.includes("overdue") || !html.includes("Expected total") || !html.includes("Unusually high")) { console.log("FEHLT: Kalenderdialog"); process.exitCode = 1; }
      const m4 = { basis: 100, realized: 10, unrealized: 5, total: 15 };
      el._hass.callWS = async (m) => (m.service === "get_position_history" ? { response: { position: "p", name: "Fonds X", summary: { units: 1, eingesetzt: 1, erloes: 0, ausschuettungen: 0, gebuehren: 0, steuern: 0, wert: 1, kursgewinn: 0, wertentwicklung: 0, rendite_prozent: 0 }, rows: [], verfahren: { fifo: m4, lifo: m4, hifo: m4, avg: m4 } } } : keepWS(m));
      await el.do_pos_history("p");
      el._hass.callWS = keepWS;
    }
    // Jahresanalyse (T-039)
    {
      const keepWS = el._hass.callWS;
      const mo = Array.from({ length: 12 }, (_, i) => ({ month: `2026-${String(i + 1).padStart(2, "0")}`, income: 100, expense: 80, fixed: 50, balance: 20 }));
      const resp = { year: 2026, months: mo, income: 1200, expense: 960, balance: 240, fixed: 600, variable: 360, fixed_share: 62.5, categories: [{ category: "c", name: "Lebensmittel", amount: 300 }], projection: { income: 1300, expense: 1000, balance: 300 }, complete: false, tax: { count: 2, expense: 50, income: 0 } };
      el._hass.callWS = async (m) => (m.service === "get_year_analysis" ? { response: resp } : keepWS(m));
      await el.do_year_open();
      const html = [...shown].reverse().find((h) => String(h).includes("Yearly analysis")) || "";
      if (!html.includes("Fixed cost share") || !html.includes("Projected expenses")) { console.log("FEHLT: Jahresanalyse"); process.exitCode = 1; }
      el._hass.callWS = keepWS;
    }
    // Vorschläge aus Zuordnungen (T-031): Dialog mit Liste, ausgeschaltet, leer; Weg zum Regelformular
    {
      const cid = Object.keys(data.categories || {})[0];
      const keepWS = el._hass.callWS;
      const list = [{ pattern: "dorfladen", category: cid, item: null, sign: "out", treffer: 4, gesamt: 4, offen: 2, beispiele: [] }];
      for (const resp of [{ aktiv: true, schwelle: 3, vorschlaege: list }, { aktiv: true, schwelle: 3, vorschlaege: [] }, { aktiv: false, schwelle: 0, vorschlaege: [] }, { aktiv: true, schwelle: 7, vorschlaege: list }]) {
        el._hass.callWS = async (m) => (m.service === "suggest_categories" ? { response: resp } : keepWS(m));
        await el.do_learn_open();
      }
      el._hass.callWS = async (m) => (m.service === "suggest_categories" ? { response: { aktiv: true, schwelle: 3, vorschlaege: list } } : keepWS(m));
      await el.do_learn_open();
      const before = sent.length;
      el.do_learn_rule("0");
      if (!el._learn || el._learn.vorschlaege[0].pattern !== "dorfladen") { console.log("FEHLT: Vorschlag gemerkt"); process.exitCode = 1; }
      el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
      el._hass.callWS = keepWS;
    }
  }
  // Import-Details (T-090): Prüfansicht mit zugeklapptem Bereich und Erfolgsfenster nach dem Import
  {
    const keepCall = el.call;
    const dry = { dry_run: true, neu: 3, duplikate: 2, duplikate_kennung: 2, duplikate_text: 1, konto_ergaenzt: 1, moegliche_dubletten: 1, kategorien: { Lebensmittel: 2, Fixposten: 1 },
      uebersprungen: [{ date: "2026-11-02", amount: -12.5, text: "Edeka", reason: "bereits vorhanden (gleiche Kennung)" }], moegliche: [], konten: [{ datei: "a.pdf", anzahl: 3, account: "", how: "" }], ohne_konto: [], dateien: ["a.pdf"], dateien_uebersprungen: [{ datei: "fremd.pdf", grund: "kein bekanntes Kontoauszug-Layout" }] };
    el._up = { statements: [{ datei: "a.pdf", von: "2026-10-01", bis: "2026-10-31", anzahl: 3, saldo_ok: true, anschluss_ok: true }], hinweise: [], skipped: [{ datei: "fremd.pdf", grund: "kein bekanntes Kontoauszug-Layout" }] }; el._impAcc = {};
    await el.finishUpload({ ok: false, problems: [], statements: [], skipped: [{ datei: "x.pdf", grund: "kein bekanntes Kontoauszug-Layout" }] });
    if (![...shown].some((h) => String(h).includes("not read and skipped"))) { console.log("FEHLT: übersprungene Dateien im Ablehnungsfenster"); process.exitCode = 1; }
    el.call = async () => dry; await el.renderImportDry();
    const html = [...shown].reverse().find((h) => String(h).includes("Import details")) || "";
    if (!html.includes("<details") || html.includes("<details open")) { console.log("FEHLT: Import-Details zugeklappt"); process.exitCode = 1; }
    ctx.confirm = () => true; el.call = async () => ({ ...dry, dry_run: false, file_deleted: true }); await el.do_bimport_real(""); ctx.confirm = () => false;
    const ok = [...shown].reverse().find((h) => String(h).includes("Import successful")) || "";
    if (!ok.includes("3 new bookings imported") || !ok.includes("Import details")) { console.log("FEHLT: Import erfolgreich"); process.exitCode = 1; }
    el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); el.call = keepCall;
  }
  // Wertpapierabrechnung importieren (T-136): Probelauf, Erfolgsfenster, Ablehnung
  {
    const keepCall = el.call;
    const row = (status, extra = {}) => ({ status, datei: "a.pdf", depot_nr: "12345678", depot_name: "Depot A", ud: "01", isin: "DE0000000001", name: "Fonds X", position_name: "Fonds X", date: "2026-10-05", art: "Anlage", side: "buy",
      units: 1.5, price: 100, amount: 150, surcharge: null, fee_included: 0, note: "Kauf", reason: "", ...extra });
    const dry = { dry_run: true, neu: 2, vorhanden: 1, doppelt: 1, depot_unbekannt: 0, position_fehlt: 0, positionen_neu: 1, wiederanlagen: 1, verkaeufe: 0, hinweise: ["Depot nicht angelegt, nichts importiert für Depotnummer: 99999999. Bitte zuerst das Depot mit dieser Nummer anlegen."],
      tabelle: [row("neu", { position_new: true }), row("neu", { art: "Wiederanlage", tax_info: { steuern: 12.5 }, fee_included: 5 }), row("vorhanden", { reason: "gleiche Buchung vorhanden (Datum weicht um 2 Tage ab)" }), row("doppelt", { reason: "Dieselbe Buchung steht schon in einer anderen Datei dieses Uploads" })],
      abgleich: [{ depot_name: "Depot A", ud: "01", isin: "DE0000000001", name: "Fonds X", date: "2026-10-05", laut_abrechnung: 3, in_finanzcheck: 3, ok: true }, { depot_name: "Depot A", ud: "02", isin: "DE0000000002", name: "Fonds Y", date: "2026-10-05", laut_abrechnung: 3, in_finanzcheck: 2, ok: false }] };
    el._dp = { skipped: [{ datei: "q.pdf", grund: "Das ist ein Auszug oder eine Bestandsübersicht, keine Wertpapierabrechnung (nichts importiert)" }], doppelt: [{ datei: "a (1).pdf", gleich: "a.pdf" }], create: true }; el._dpOwn = true;
    el.call = async () => dry; await el.renderDepotDry();
    ctx.confirm = () => true; el.call = async () => ({ ...dry, dry_run: false }); await el.do_depot_import_real(); ctx.confirm = () => false;
    await el.depotUploadFiles([{ name: "x.txt" }]);
    el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); el.call = keepCall;
  }
  // Frühere Umsätze einem neuen Posten zuordnen (T-092)
  {
    const keepCall = el.call; const sentCalls = [];
    const ch = (id, item) => ({ id, date: "2026-10-30", counterparty: "Edeka", purpose: "", amount: 12.5, von: {}, nach: { item, category: null } });
    el.call = async (svc, d) => { sentCalls.push([svc, d]); return svc === "apply_rules" && d.dry_run ? { aenderungen: [ch("b1", "it1"), ch("b2", "it1"), ch("b3", "other")] } : { geaendert: 2 }; };
    await el.offerAssign("it1");
    const html = [...shown].reverse().find((h) => String(h).includes("Assign earlier bookings?")) || "";
    if (!html.includes("2 already imported bookings match this item")) { console.log("FEHLT: Zuordnen-Rückfrage"); process.exitCode = 1; }
    await el.do_assign_go();
    const go = sentCalls.find(([svc, d]) => svc === "apply_rules" && !d.dry_run);
    if (!go || JSON.stringify(go[1].ids) !== JSON.stringify(["b1", "b2"])) { console.log("FEHLT: nur die passenden Umsätze zuordnen"); process.exitCode = 1; }
    sentCalls.length = 0; el.call = async () => ({ aenderungen: [ch("b9", "other")] }); const n = shown.length; await el.offerAssign("it1");
    if (shown.slice(n).some((h) => String(h).includes("Assign earlier bookings?"))) { console.log("FEHLT: keine Rückfrage ohne Treffer"); process.exitCode = 1; }
    el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); el.call = keepCall;
  }
  // Kategorien löschen und zusammenführen (T-093)
  {
    const keepCall = el.call, keepForm = el.openForm; const sentCalls = [];
    D.categories.t1 = { name: "Lebensmittel", direction: "expense", archived: false }; D.categories.t2 = { name: "Energie", direction: "expense", archived: false };
    el.call = async (svc, d) => { sentCalls.push([svc, d]); return svc === "merge_categories" ? { dry_run: d.dry_run, umsaetze: 4, posten: 1, regeln: 2, budget: 0, budget_uebernommen: true } : {}; };
    let form = null; el.openForm = (o) => { form = o; };
    el.catMergeForm("t1");
    if (!form || !form.fields[0].o.some(([k]) => k === "t2") || form.fields[0].o.some(([k]) => k === "t1")) { console.log("FEHLT: Zielauswahl ohne Quelle"); process.exitCode = 1; }
    ctx.confirm = () => true; await form.onSubmit({ target: "t2" }); ctx.confirm = () => false;
    if (!sentCalls.some(([svc, d]) => svc === "merge_categories" && d.dry_run === false && d.target === "t2")) { console.log("FEHLT: Zusammenführen ausgeführt"); process.exitCode = 1; }
    sentCalls.length = 0; let refused = false; try { await form.onSubmit({ target: "t2" }); } catch (e) { refused = true; }
    if (!refused || sentCalls.some(([, d]) => d.dry_run === false)) { console.log("FEHLT: ohne Bestätigung nichts ändern"); process.exitCode = 1; }
    ctx.confirm = () => true; await el.catDelete("t1"); ctx.confirm = () => false;
    if (!sentCalls.some(([svc]) => svc === "delete_category")) { console.log("FEHLT: Löschen"); process.exitCode = 1; }
    el.do_cat_edit("t1"); if (!form.extra || form.extra.length !== 2) { console.log("FEHLT: Knöpfe im Kategorieformular"); process.exitCode = 1; }
    delete D.categories.t1; delete D.categories.t2; el.call = keepCall; el.openForm = keepForm;
  }
  // Symbolauswahl mit Suche (T-091)
  {
    const search = el.constructor.iconSearch;
    const has = (q, n) => search(q).some((i) => i.name === n);
    if (!has("Haus", "mdi:home") || !has("strom", "mdi:flash") || !has("auto", "mdi:car") || !has("büro", "mdi:office-building") || !has("insurance", "mdi:shield-check")) { console.log("FEHLT: Symbolsuche findet Standardbegriffe nicht"); process.exitCode = 1; }
    if (search("xyzzyq").length !== 0 || search("").length < 150 || !has("kfz versicherung", "mdi:shield-car")) { console.log("FEHLT: Symbolsuche leer/alle/mehrere Wörter"); process.exitCode = 1; }
    const inp = { value: "", parentElement: null };
    el.iconPicker(inp);
    const html = [...shown].reverse().find((h) => String(h).includes("Choose icon")) || "";
    if (!html.includes("data-icon=\"mdi:home\"") || !html.includes("Search term")) { console.log("FEHLT: Symbolauswahl-Fenster"); process.exitCode = 1; }
    el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
  }
  const e1 = { id: "i1", time: "2026-12-03T10:15", added: 12, merged: 1, stats: { duplikate: 3, geloescht_uebersprungen: 2, manuell_zugeordnet: 1, umbuchungen: 1, posten: 4, moegliche_dubletten: 2 },
    possible: [{ date: "2026-11-12", amount: -12.5, text: "Edeka", existing_date: "2026-11-10", existing_text: "Edeka" }, { date: "2026-11-13", amount: -3, text: "", existing_date: "2026-11-12", existing_text: "" }],
    skipped: [{ date: "2026-11-02", amount: -12.5, text: "", reason: "bereits vorhanden (gleiche Kennung)" }, { date: "2026-11-03", amount: -3, text: "", reason: "von dir gelöscht" }, { date: "2026-11-04", amount: -4, text: "", reason: "bereits vorhanden (gleicher Umsatz)" }] };
  e1.files = [{ name: "Auszug_10.pdf", format: "pdf", layout: "sparkasse", von: "2026-10-01", bis: "2026-10-31", anzahl: 12 }, { name: "umsatz.csv", format: "csv", layout: "", von: "2026-11-01", bis: "2026-11-30", anzahl: 4 },
    { name: "alt.pdf", format: "pdf", layout: "vr", von: null, bis: null, anzahl: null }, { name: "x", format: "", layout: "", von: null, bis: null, anzahl: null }];
  const e4 = { id: "i4", kind: "depot", time: "2026-12-03T12:00", added: 5, merged: 0, stats: { vorhanden: 2, doppelt: 1, positionen_neu: 1, wiederanlagen: 2, verkaeufe: 1 }, files: [{ name: "Abrechnung 1.pdf", format: "pdf", layout: "depot", anzahl: 5 }] };
  D.import_log = [e1, { ...e1, id: "i2", undone: "2026-12-03T11:00", skipped: [] }, { ...e1, id: "i3", files: undefined }, e4]; D.deleted_count = 2;
  el._tab = "tools"; el.render();
  el.do_import_log_view("i1"); el.do_import_log_view("i2"); el.do_import_log_view("i3"); el.do_import_log_view("i4");
  el.call = async () => ({ entfernt: 12, bearbeitet: 2, verbucht: 1, manuell_wiederhergestellt: 1, vergessen: 2, dry_run: true });
  await el.do_import_undo("i1");
  el.call = async () => ({ entfernt: 5, manuell_wiederhergestellt: 0, dry_run: true });
  await el.do_import_undo("i1");
  el.call = async () => ({ entfernt: 5, positionen_entfernt: 1, positionen_behalten: 1, depot: 1, dry_run: true });
  await el.do_import_undo("i4");
  globalThis.confirm = () => true; await el.do_import_undo_go("i1"); await el.do_forget_deleted(); globalThis.confirm = () => false;
  ["dorfladen", "Lohn", "Miete", "Lebensmittel", "Freizeit", "Reisen", "Fonds X", "Fonds Y", "Strom", "Netflix", "Versicherung", "MyBank", "Shop · x", "colA · colB · colC · colD · colE · colF …"].forEach((t) => dataStrings.add(t)); // Beispiel-Daten des Tests, keine Oberflächentexte
  D.csv_profiles = [{ id: "ab12cd34", name: "MyBank", columns: ["colA", "colB", "colC", "colD", "colE", "colF", "colG"], used: "2026-12-04" }, { id: "ef56", name: "", columns: [], used: null }];
  el._tab = "tools"; el.render();
  el.do_csvprof_rename("ab12cd34"); el.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
  globalThis.confirm = () => true; el.call = async () => ({}); el.do_csvprof_del("ab12cd34"); globalThis.confirm = () => false;
  D.csv_profiles = []; el.render(); delete D.csv_profiles; el.render();
  D.deleted_count = 0; D.import_log = []; el.render();
  delete D.import_log; delete D.deleted_count; el.render();
}
// Regeln neu anwenden (T-050/T-051): Zeitraum-Formular und Vorschaufenster mit Auswahl
{
  const cs = Object.keys(D.categories), keepCall = el.call, cp0 = Object.values(D.bookings)[0].counterparty;
  el.do_rules_apply();
  const side = (c) => ({ category: c, item: null, kind: "normal", account: null });
  el.call = async () => ({ geprueft: 3, aenderungen: [
    { id: "x1", date: "2026-11-20", counterparty: cp0, purpose: "Zweck", amount: -12.5, von: side(cs[0]), nach: { ...side(cs[1]), category_name: null }, rule: "Regel edeka" },
    { id: "x2", date: "2026-11-19", counterparty: cp0, purpose: "", amount: 50, von: side(null), nach: { ...side(null), category_name: "Neue Kategorie" }, rule: "Standard Lebensmittel" },
    { id: "x3", date: "2026-11-18", counterparty: cp0, purpose: "", amount: -5, von: side(null), nach: { category: null, item: null, kind: "transfer", account: Object.keys(D.accounts)[0], category_name: null }, rule: "IBAN eigenes Konto" }] });
  await el.runRulesPlan({ date_from: "2026-11-01", date_to: "2026-11-30" });
  await el.runRulesPlan({});
  el.call = async () => ({ geprueft: 1, aenderungen: [{ id: "x1", date: "2026-11-20", counterparty: cp0, purpose: "", amount: -1, von: side(cs[0]), nach: { ...side(cs[1]), category_name: null }, rule: "Regel edeka" }] });
  await el.runRulesPlan({});
  el.call = async () => ({ geprueft: 1, aenderungen: [] }); await el.runRulesPlan({});
  { const st = el.rpNew(); el.rpHtml(st); el.rpHtml({ ...st, open: true }); el.rpHtml({ ...st, kind: "all", open: true }); el.rpHtml({ ...st, kind: "custom", editing: false, from: "2026-11-03", to: "2026-11-09" }); el.rpHtml({ ...st, kind: "custom", open: true, editing: true, from: "2026-11-10", to: "2026-11-20", v: { s: [2026, 10], e: [2026, 10] } }); try { el.rpResult({ kind: "custom", from: null, to: null }); } catch (e) { el.toast(e.message); } }
  el.call = keepCall;
}
// Umsatz aufteilen (T-066): Dialog leer und mit vorhandener Aufteilung, Liste, Meldungen
{
  const bid2 = Object.keys(D.bookings).find((k) => !D.bookings[k].item && D.bookings[k].kind !== "transfer");
  if (bid2) {
    const cs2 = Object.keys(D.categories), keep2 = D.bookings[bid2], half = keep2.amount / 2;
    Object.values(D.categories).forEach((c) => dataStrings.add(String(c.name).trim()));  // Kategorienamen sind Nutzerdaten
    Object.values(D.bookings).forEach((x) => { if (String(x.rule || "").startsWith("Standard ")) dataStrings.add(x.rule.slice(9).trim()); });  // Kategoriename in der Herkunft (Standardregel)
    el.do_booking_split(bid2);
    D.bookings[bid2] = { ...keep2, category: null, locked: true, rule: "aufgeteilt", splits: [{ id: "s1", amount: half, category: cs2[0], note: "Notiz" }, { id: "s2", amount: half, category: cs2[1], note: "" }] };
    el.do_booking_split(bid2); el._tab = "bookings"; el._bfilter = "all"; el._month = keep2.date.slice(0, 7); el.render();
    for (const m of ["Eine Aufteilung braucht mindestens 2 Zeilen", "Höchstens 20 Teile", "Bitte für jede Zeile eine Kategorie wählen", "Bitte für jede Zeile einen Betrag ungleich 0 eintragen", "Der Rest muss 0 sein (jetzt 1,00)", "Aufteilung gespeichert", "Aufteilung aufgehoben"]) el.toast(m);
    D.bookings[bid2] = keep2; el.render();
  }
}
// Sammelabbuchung aufteilen (T-142): Vorschau-Dialog mit Vertragsnummer und Posten je Teil
{
  const cid = Object.keys(D.bookings).find((k) => D.bookings[k].collective && D.bookings[k].collective.ok);
  if (cid) {
    const keepW = el._hass.callWS, cat0 = Object.keys(D.categories)[0], item0 = Object.keys(D.items)[0];
    el._hass.callWS = async () => ({ response: { parts: [{ contract: "1.2345678.90", period: "11/2026", amount: -319.69, item: item0, category: cat0, note: "1.2345678.90 11/2026" }, { contract: "3.9876543.21", period: "11/2026", amount: -1438.01, item: null, category: null, note: "3.9876543.21 11/2026" }], total: -1757.7, n: 2 } });
    await el.do_booking_collective(cid);
    D.bookings[cid].item = item0; await el.do_booking_collective(cid); D.bookings[cid].item = null;  // mit Fixposten: Hinweis zum Ersetzen
    el._hass.callWS = keepW;
  }
}
// Abgelaufenes Vertragsende (T-140): Reiter Posten mit Hinweis, Rückfrage, Hinweis-Fenster, Formular mit unlesbarem Datum
{
  const keepW = el._hass.callWS, keepCall = el.call, fit = Object.keys(D.items).find((k) => D.items[k].name === "Fitness Muster");
  if (fit) {
    el._tab = "items"; el.render();
    ctx.confirm = () => true; el.call = async () => ({}); await el.do_ce_end(fit); await el.do_ce_ignore(fit); ctx.confirm = () => false;
    el._hass.callWS = async (m) => ({ response: m.service === "get_item_alerts" ? { hinweise: [{ kind: "contract_expired", item: fit, name: "Fitness Muster", contract_end: "2026-09-15", end_month: "2026-09" }] } : { vorschlaege: [] } });
    await el.do_recurring_open();
    el._hass.callWS = keepW; el.call = keepCall;
    const keepEx = D.items[fit].extra; D.items[fit].extra = { contract_end: "31.02.2026", contract_end_auto: "2026-09-15" }; el.do_item_edit(fit); D.items[fit].extra = keepEx;
  }
}
// Kurs-Hinweis (fehlend, veraltet, letzter Abruf ohne Kurs)
{
  const ids2 = Object.keys(D.positions || {}), pid = ids2[0] || "p1", other = ids2[1] || pid;
  const nm = (id) => (D.positions[id] || {}).name || "Position";
  D.price_health = { missing: [{ id: other, name: nm(other) }], stale: [{ id: pid, name: nm(pid), date: "2026-11-01", days: 30 }], last_run: { time: "2026-12-03T10:15", failed: { [pid]: "none" } } };
  for (const tab of ["overview", "depot", "month"]) { el._tab = tab; el.render(); }
  delete D.price_health; el._tab = "overview"; el.render();
}

// 2. Alle Aktionen (öffnen Formulare, Dialoge, Meldungen) mit allen plausiblen Kennungen durchprobieren
el.call = async (service, d) => { sent.push([service, d]); return { id: "x1", report: {}, geaendert: 1, geprueft: 2, angelegt: 3, vorhanden: 1, neu: 1, count: 2, first: "2026-11-01", last: "2026-11-30", skipped: 0, headers: ["Datum", "Kurs"], date_col: 0, price_col: 1, beispiele: [["2026-11-30", 1.5]], dry_run: true, ok: true, statements: [], hinweise: [], problems: [] }; };
const ids = ["", ...["categories", "items", "depots", "positions", "transactions", "plans", "accounts", "bookings", "rules"].map((k) => Object.keys(D[k] || {})[0]).filter(Boolean)];
const skipActions = new Set(["do_upload_pdf", "do_price_csv", "do_depot_upload"]);
const neverRan = [];
for (const name of Object.getOwnPropertyNames(Cls.prototype).filter((n) => n.startsWith("do_") && !skipActions.has(n))) {
  let ran = false;
  for (const id of ids) { try { await el[name](id); ran = true; } catch (e) { /* falsche Kennung für diese Aktion */ } }
  if (!ran) neverRan.push(name);
}
if (neverRan.length) console.log("Hinweis: Aktionen ohne erfolgreichen Aufruf im Test:", neverRan.join(", "));
ctx.confirm = () => true;   // auch die Pfade nach der Rückfrage
for (const name of Object.getOwnPropertyNames(Cls.prototype).filter((n) => n.startsWith("do_") && !skipActions.has(n))) {
  for (const id of ids.slice(0, 3)) { try { await el[name](id); } catch (e) { /* ignorieren */ } }
}
// Assistent komplett
el._data.onboarding = { empty: true, demo: false, dismissed: false, steps, starter_count: 25 }; el._data.categories = {};
try { el.do_wizard(); } catch (e) { /* ignorieren */ }
for (const step of ["categories", "accounts", "depot", "positions", "items", "bookings"]) { try { el.wizStep(step); } catch (e) { /* ignorieren */ } }
try { el.wizDone(); el.wizDone(true); } catch (e) { /* ignorieren */ }
el._data = D;
try { await el.priceCsvFile("p1", { name: "k.csv", size: 10, arrayBuffer: async () => new TextEncoder().encode("Datum;Kurs\n01.11.2026;1\n").buffer }); } catch (e) { /* ignorieren */ }

// 2b. Upload-Dialoge (PDF/CSV) mit nachgestellten Serverantworten
{
  const stmts = [{ datei: "a.pdf", von: "2026-10-01", bis: "2026-10-31", anzahl: 3, saldo_ok: true, anschluss_ok: false }, { datei: "b.pdf", von: "2026-11-01", bis: "2026-11-30", anzahl: 2, saldo_ok: null, anschluss_ok: null }];
  el.postUpload = async () => ({ ok: true, field_labels: { date: "Buchungsdatum", amount: "Betrag (mit Vorzeichen)", purpose: "Verwendungszweck" }, field_order: ["date", "amount", "purpose"],
    analysis: { columns: ["Datum", "Betrag", "Zweck"], fields: { date: 0, amount: 1, purpose: [2, 0] }, options: { date_order: "dmy", invert: false }, mapping_source: "profil", encoding: "utf-8", delimiter: "\t",
      preview: [["01.11.2026", "-5", "x"]], listing: [["2026-11-01", -5, "Shop · x"], ["2026-11-02", 0, "y"]], problems: ["Es ist keine Spalte für das Buchungsdatum zugeordnet."], count: 400, von: "2026-11-01", bis: "2026-11-02", summe: -5 } });
  await el.uploadCsv([{ name: "a.csv" }]);
  el.postUpload = async () => ({ ok: false, error: "Das ist keine Textdatei (CSV)." });
  await el.uploadCsv([{ name: "b.csv" }]);
  await el.finishUpload({ ok: true, statements: stmts, hinweise: ["Lücke zwischen den Auszügen"], problems: [] });
  await el.finishUpload({ ok: false, error: "Nicht freigegeben", problems: ["a.pdf: schließt nicht am vorherigen Auszug an"], statements: stmts });
}

// 2b2. Wiederherstellung aus dem Export (Vorschau, Fehler, Anwenden)
{
  const rows = ["Kategorien", "Posten", "Umsätze", "Kurse", "Einstellungen"].map((label, i) => ({ key: "k" + i, label, now: i * 3, export: i * 5 }));
  el.postRestore = async () => ({ ok: true, applied: false, exported: "2026-12-01T10:00:00+01:00", app_version: "0.16.0", rows, ignored: [] });
  await el.restorePreview({ name: "finanzcheck_export_2026-12-01.zip" });
  el.postRestore = async () => ({ ok: false, error: "Das ist kein FinanzCheck-Export (Formatkennung fehlt oder stimmt nicht)." });
  await el.restorePreview({ name: "x.zip" });
  el.postRestore = async () => ({ ok: true, applied: true, backup: "vor_wiederherstellung_2026-12-03_101500.zip", rows });
  el._restore = { file: { name: "a.zip" } };
  globalThis.confirm = () => true;
  try { await el.do_restore_go(); } catch (e) { /* ignorieren */ }
  globalThis.confirm = () => false;
}

// 2c. Muster mit Beispielen: deutsche Meldung -> erwartete englische Fassung
const SAMPLES = [
  ["Kategorie c_x unbekannt", "Category c_x unknown"], ["'Kategorie c_x unbekannt'", "'Category c_x unknown'"], ["Zeile 3: Betrag nicht lesbar ('x')", "Row 3: amount not readable ('x')"],
  ["PDF konnte nicht gelesen werden (ValueError)", "PDF could not be read (ValueError)"], ["2 neue/geänderte Kurse (SAP.DE)", "2 new/changed prices (SAP.DE)"],
  ["5 neue/geänderte Kurse (SAP.DE, Zwischenstand 14:30)", "5 new/changed prices (SAP.DE, interim 14:30)"], ["Die Datei hat mehr als 20000 Zeilen.", "The file has more than 20000 rows."],
  ["Gewinn/Verlust offen (ab 29.11.2026)", "Unrealized gain/loss (from 29.11.2026)"], ["Kurs (CHF)", "Price (CHF)"], ["Kurs (CHF) *", "Price (CHF) *"],
  ["Bitte den Stand als Zahl eintragen", "Please enter the balance as a number"], ["Bitte die Stückzahl als Zahl eintragen (größer als 0)", "Please enter the number of units as a number (greater than 0)"],
  ["Einrichtung, Schritt 2 von 6: Konten", "Setup, step 2 of 6: Accounts"], ["alle 3 Monate ab 2026-02", "every 3 months from 2026-02"], ["Monate 2, 5, 8", "Months 2, 5, 8"],
  ["Lebensmittel (Ausgabe)", "Lebensmittel (expense)"], ["Gehalt (Einnahme) *", "Gehalt (income) *"], ["3 Kategorien angelegt, 2 waren schon da", "3 categories created, 2 already existed"],
  ["12 Umsätze im Monat", "12 transactions this month"], ["Datum ▼", "Date ▼"], ["Summe: 1.234,50 €", "Total: 1.234,50 €"], ["Demo-Daten aktiv.", "Demo data active."],
  ["Position abc unbekannt", "Position abc unknown"], ["Yahoo ohne Treffer, Alpha Vantage: Abruflimit erreicht (Limit)", "Yahoo without result, Alpha Vantage: request limit reached (Limit)"],
];
for (const [de, en] of SAMPLES) { const got = trText(de); if (got !== en) { bad++; console.log("Beispiel falsch:", JSON.stringify(de), "->", JSON.stringify(got), "erwartet", JSON.stringify(en)); } }

// 3. Feste Texte im Quelltext (Meldungen, Fehler, Rückfragen, Beschriftungen), auch wenn sie bei diesem Durchlauf nicht erschienen
const lits = new Set();
for (const re of [/\btoast\("([^"\n]+)"/g, /\bError\("([^"\n]+)"/g, /\bask\("([^"\n]+)"/g, /\b(?:l|h|note|title|label|submit|cancelLabel|placeholder): "([^"\n]+)"/g, /\bbtn\("([^"\n]+)"/g, /\[\["[a-z_]+", "([^"\n]+)"\]/g]) {
  for (const m of source.matchAll(re)) lits.add(m[1]);
}
for (const l of lits) trText(l);

// 4. Alle übrigen Zeichenketten im Quelltext, die wie Oberflächentext aussehen (nur Hinweis, mit --static)
if (process.argv.includes("--static")) {
  const before = new Set(missed);
  const srcNoDict = source.replace(/\/\* -+ Englische Texte[\s\S]*?\n\};\n/, "");
  for (const m of srcNoDict.matchAll(/"((?:[^"\\\n]|\\.)*)"/g)) {
    const x = m[1];
    if (/^[a-z_\-./:#\[\]=*,0-9 ]+$/.test(x) || /^(mdi:|data-|f_|q_|http|finanzcheck\/|\$\{)/.test(x) || !/[A-Za-zÄÖÜäöüß]{3}/.test(x)) continue;
    if (!/[ ÄÖÜäöüß]|^[A-ZÄÖÜ]/.test(x)) continue;
    trText(x);
  }
  console.log([...missed].filter((t) => !before.has(t)).sort().map((t) => "statisch: " + JSON.stringify(t)).join("\n"));
}
// Ergebnis
const isData = (t) => dataStrings.has(t) || [...dataStrings].some((d) => d.length > 3 && t.includes(d));
const left = [...missed].filter((t) => !isData(t) && !/^[{\[]/.test(t) && !/^\d+: /.test(t) && !/\.(pdf|csv)$/.test(t) && !/^(Enter|INPUT|SELECT|POST|NFD|Wer|Monate|Stk|keine Regel|\? r\.actual :|b \$\{extra\}|tab \$\{this\._tab === k \?|\} sortable|\(größer als|Lücke zwischen den Auszügen|Zweck|Edeka)$/.test(t) && !/^[\d\s.,:;()\-–+/%€$*]+$/.test(t)).sort();
if (listOnly) { console.log(left.map((t) => JSON.stringify(t)).join("\n")); process.exit(0); }
for (const t of left) { bad++; console.log("ohne Übersetzung:", JSON.stringify(t)); }
console.log(`Wörterbuch: ${Object.keys(EN).length} Einträge, ${left.length} Texte ohne Übersetzung`);
console.log(bad ? "I18N-TEST FEHLGESCHLAGEN" : "I18N-TEST OK");
process.exit(bad ? 1 : 0);
