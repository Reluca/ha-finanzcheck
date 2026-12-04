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

// 1. Alle Reiter und Filter
for (const tab of ["overview", "month", "bookings", "items", "depot", "accounts", "import", "tools"]) { el._tab = tab; el.render(); }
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
if (emptyPath) { const keep = el._data; el._data = JSON.parse(fs.readFileSync(emptyPath, "utf-8")); for (const tab of ["overview", "month", "bookings", "items", "depot", "accounts", "import", "tools"]) { el._tab = tab; el.render(); } el._data = keep; }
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
  }
  const e1 = { id: "i1", time: "2026-12-03T10:15", added: 12, merged: 1, stats: { duplikate: 3, geloescht_uebersprungen: 2, manuell_zugeordnet: 1, umbuchungen: 1, posten: 4, moegliche_dubletten: 2 },
    possible: [{ date: "2026-11-12", amount: -12.5, text: "Edeka", existing_date: "2026-11-10", existing_text: "Edeka" }, { date: "2026-11-13", amount: -3, text: "", existing_date: "2026-11-12", existing_text: "" }],
    skipped: [{ date: "2026-11-02", amount: -12.5, text: "", reason: "bereits vorhanden (gleiche Kennung)" }, { date: "2026-11-03", amount: -3, text: "", reason: "von dir gelöscht" }, { date: "2026-11-04", amount: -4, text: "", reason: "bereits vorhanden (gleicher Umsatz)" }] };
  e1.files = [{ name: "Auszug_10.pdf", format: "pdf", layout: "sparkasse", von: "2026-10-01", bis: "2026-10-31", anzahl: 12 }, { name: "umsatz.csv", format: "csv", layout: "", von: "2026-11-01", bis: "2026-11-30", anzahl: 4 },
    { name: "alt.pdf", format: "pdf", layout: "vr", von: null, bis: null, anzahl: null }, { name: "x", format: "", layout: "", von: null, bis: null, anzahl: null }];
  D.import_log = [e1, { ...e1, id: "i2", undone: "2026-12-03T11:00", skipped: [] }, { ...e1, id: "i3", files: undefined }]; D.deleted_count = 2;
  el._tab = "tools"; el.render();
  el.do_import_log_view("i1"); el.do_import_log_view("i2"); el.do_import_log_view("i3");
  el.call = async () => ({ entfernt: 12, bearbeitet: 2, verbucht: 1, manuell_wiederhergestellt: 1, vergessen: 2, dry_run: true });
  await el.do_import_undo("i1");
  el.call = async () => ({ entfernt: 5, manuell_wiederhergestellt: 0, dry_run: true });
  await el.do_import_undo("i1");
  globalThis.confirm = () => true; await el.do_import_undo_go("i1"); await el.do_forget_deleted(); globalThis.confirm = () => false;
  ["MyBank", "Shop · x", "colA · colB · colC · colD · colE · colF …"].forEach((t) => dataStrings.add(t)); // Beispiel-Daten des Tests, keine Oberflächentexte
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
const skipActions = new Set(["do_upload_pdf", "do_price_csv"]);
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
