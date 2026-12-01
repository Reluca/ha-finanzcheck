// Rauchtest der Panel-Oberfläche mit einer DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/smoke.mjs <panel.js> <daten.json>
import fs from "node:fs";
import vm from "node:vm";

const [, , panelPath, dataPath] = process.argv;
const data = JSON.parse(fs.readFileSync(dataPath, "utf-8"));
let Cls = null;
const inputs = {};
const shadow = {
  innerHTML: "", listeners: {}, addEventListener(t, f) { this.listeners[t] = f; }, appendChild() {},
  querySelector(sel) { const id = sel.replace("#", ""); return inputs[id] || null; }, querySelectorAll() { return []; },
};
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const ctx = {
  HTMLElement, customElements: { get: () => undefined, define: (_n, c) => { Cls = c; } }, Intl, console, setTimeout,
  document: { createElement: () => ({ className: "", appendChild() {}, remove() {}, set innerHTML(v) { this._h = v; }, addEventListener() {}, querySelector() { return null; } }) },
  confirm: () => true, FormData: class { constructor() { this.parts = []; } append(k, v, n) { this.parts.push([k, v, n]); } },
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(panelPath, "utf-8"), ctx);
if (!Cls) throw new Error("Panel nicht registriert");

const sent = [];
const el = new Cls();
el._hass = { callWS: async (m) => { sent.push(m); return m.type === "finanzcheck/data" ? data : { geaendert: 1, geprueft: 2, report: {}, booked: 0 }; } };
await el.load();
let bad = 0;
for (const tab of ["overview", "month", "bookings", "items", "depot", "accounts", "tools"]) {
  el._tab = tab; el.render();
  const html = shadow.innerHTML;
  const problems = ["undefined", "NaN", "[object"].filter((p) => html.includes(p));
  console.log(tab.padEnd(9), "HTML", String(html.length).padStart(6), "Zeichen", problems.length ? "PROBLEM: " + problems.join(",") : "ok");
  if (problems.length) { bad++; const i = html.indexOf(problems[0]); console.log("   …", html.slice(Math.max(0, i - 100), i + 60).replace(/\s+/g, " ")); }
}
// Umsätze-Reiter: alle Filter durchprobieren und Inhalte prüfen
el._tab = "bookings";
for (const f of ["all", "open", "variable", "fixed", "transfer", "income", "manual"]) {
  el._bfilter = f; el.render();
  if (["undefined", "NaN"].some((p) => shadow.innerHTML.includes(p))) { bad++; console.log("Filter", f, "PROBLEM"); }
}
el._bfilter = "all"; el.render();
const h = shadow.innerHTML;
for (const must of ["Einkaufen Edeka", "Fixposten", "Umbuchung", "Laufende Ausgaben", "Kategorie / Posten"]) {
  if (!h.includes(must)) { bad++; console.log("fehlt im Umsätze-Reiter:", must); }
}
// Monat: Herkunft des Ist (Bank / automatisch)
el._tab = "month"; el.render();
for (const must of ["chip\">Bank", "chip\">automatisch"]) { if (!shadow.innerHTML.includes(must)) { bad++; console.log("fehlt im Monat-Reiter:", must); } }

// Formulare und Schnellerfassung
const forms = [];
el.openForm = (f) => forms.push(f);
const bid = Object.keys(data.bookings).find((k) => data.bookings[k].source === "bank" && !data.bookings[k].item);
const man = "man1";
el.do_booking_edit(bid); el.do_booking_edit(man); el.do_booking_rule(bid);
console.log("Formulare gebaut:", forms.length);
sent.length = 0;
el.call = async (s, d) => { sent.push([s, d]); return { geaendert: 3 }; };
await forms[0].onSubmit({ category: "c_food", item: "", kind: "normal", account: "", note: "x" });
await forms[1].onSubmit({ description: "Edeka", amount: "99,5".replace(",", "."), direction: "expense", date: "2026-11-20", category: "c_food", item: "", kind: "normal", account: "", note: "" });
await forms[2].onSubmit({ pattern: "unbekannt handel", category: "c_food", item: "", sign: "out" });
inputs.q_desc = { value: "Einkaufen Edeka" }; inputs.q_amount = { value: "123,56" }; inputs.q_date = { value: "2026-11-20" }; inputs.q_cat = { value: "c_food" }; inputs.q_dir = { value: "expense" };
await el.do_booking_quick();
inputs.q_amount = { value: "" }; sent.push(["---leere Eingabe---"]); await el.do_booking_quick();
for (const x of sent) console.log("  ->", x[0], JSON.stringify(x[1] ?? ""));
const quick = sent.find((x) => x[0] === "add_booking");
if (!quick || quick[1].amount !== 123.56 || quick[1].description !== "Einkaufen Edeka" || quick[1].direction !== "expense") { bad++; console.log("Schnellerfassung falsch"); }
if (sent.filter((x) => x[0] === "add_booking").length !== 1) { bad++; console.log("leere Eingabe darf nichts senden"); }
// Kontoauszug-Upload (Erfolg und Ablehnung)
let changeFn = null, clicked = false;
ctx.document.createElement = () => ({ type: "", accept: "", multiple: false, files: [], addEventListener: (_e, fn) => { changeFn = fn; }, click: () => { clicked = true; } });
const infos = [];
el.showInfo = (title, html) => infos.push([title, html]);
el.toast = () => {};
el.call = async (s, d) => ({ dry_run: true, neu: 3, umbuchungen: 1 });
el._hass.fetchWithAuth = async (url, opt) => ({ json: async () => ({ ok: true, statements: [{ datei: "a.pdf", von: "2026-10-30", bis: "2026-11-27", anzahl: 3, saldo_ok: true, anschluss_ok: true }], hinweise: ["Lücke"], problems: [] }) });
el.do_upload_pdf();
if (!clicked || !changeFn) { bad++; console.log("Upload: Dateiauswahl wurde nicht geöffnet"); }
const inp = { files: [{ name: "a.pdf" }] };
el.uploadFiles(inp.files).then(() => {});
await new Promise((r) => setTimeout(r, 10));
const ok = infos.find((x) => x[0] === "Kontoauszug geprüft");
if (!ok || !ok[1].includes("Jetzt importieren") || !ok[1].includes("Lücke") || !ok[1].includes("a.pdf")) { bad++; console.log("Upload-Erfolg falsch dargestellt", infos); }
el._hass.fetchWithAuth = async () => ({ json: async () => ({ ok: false, problems: ["a.pdf: Saldo weicht um +5.00 EUR ab"], statements: [] }) });
await el.uploadFiles([{ name: "a.pdf" }]);
const rej = infos.find((x) => x[0].startsWith("Kontoauszug abgelehnt"));
if (!rej || !rej[1].includes("Saldo weicht")) { bad++; console.log("Upload-Ablehnung falsch dargestellt"); }
// CSV-Upload: Vorschau mit Spaltenzuordnung, Neu prüfen, Importdatei erstellen; gemischte Auswahl wird abgelehnt
const toasts = [];
el.toast = (m, isErr) => toasts.push([m, !!isErr]);
const csvAnalysis = { columns: ["Buchungstag", "Betrag", "Verwendungszweck"], fields: { date: 0, amount: 1, purpose: [2, 2] }, options: { date_order: "dmy", invert: false }, encoding: "cp1252", delimiter: ";",
  mapping_source: "auto", preview: [["02.01.26", "-13,70", "Einkauf"]], count: 3, von: "2026-01-02", bis: "2026-01-20", summe: 1751.74, problems: [], signature: ["buchungstag"] };
const csvResp = { ok: true, preview: true, can_import: true, statements: [{ datei: "x.csv" }], analysis: csvAnalysis, field_labels: { date: "Buchungsdatum", amount: "Betrag (mit Vorzeichen)", purpose: "Verwendungszweck" }, field_order: ["date", "amount", "purpose"] };
const bodies = [];
el._hass.fetchWithAuth = async (url, opt) => { bodies.push(opt.body.parts); return { json: async () => (opt.body.parts.some((p) => p[0] === "preview") ? csvResp : { ok: true, statements: [{ datei: "x.csv", von: "2026-01-02", bis: "2026-01-20", anzahl: 3, saldo_ok: null, anschluss_ok: null }], hinweise: [], problems: [] }) }; };
await el.uploadFiles([{ name: "x.csv" }]);
const csvDlg = infos.find((x) => x[0] === "CSV-Import: Spalten zuordnen");
if (!csvDlg || !["csv-go", "csv-recheck", "Buchungsdatum", "1: Buchungstag", "Spalten 3 + 3", "cp1252", "Einkauf"].every((s) => csvDlg[1].includes(s))) { bad++; console.log("CSV-Dialog unvollständig", csvDlg && csvDlg[1].slice(0, 400)); }
if (!bodies[0].some((p) => p[0] === "preview" && p[1] === "1")) { bad++; console.log("CSV: erste Anfrage muss Vorschau sein"); }
const fakeSel = (field, value, multi) => ({ value, dataset: { field, multi } });
const fakeOv = { remove() {}, querySelectorAll: (s) => (s === "select[data-field]" ? [fakeSel("date", "0"), fakeSel("amount", "1"), fakeSel("purpose", "multi", "[2,2]"), fakeSel("iban", "")] : []),
  querySelector: (s) => (s.includes("date_order") ? { value: "mdy" } : { checked: true }) };
shadow.querySelectorAll = (s) => (s === ".overlay" ? [fakeOv] : []);
await el.do_csv_go();
const sentMap = JSON.parse(bodies[bodies.length - 1].find((p) => p[0] === "mapping")[1]);
if (JSON.stringify(sentMap) !== JSON.stringify({ fields: { date: 0, amount: 1, purpose: [2, 2] }, options: { date_order: "mdy", invert: true } })) { bad++; console.log("CSV: Zuordnung falsch gesendet", JSON.stringify(sentMap)); }
if (bodies[bodies.length - 1].some((p) => p[0] === "preview")) { bad++; console.log("CSV: Import darf keine Vorschau sein"); }
const csvDone = infos.filter((x) => x[0] === "Kontoauszug geprüft").pop();
if (!csvDone || !csvDone[1].includes("nicht geprüft")) { bad++; console.log("CSV-Ergebnis zeigt Saldo nicht als 'nicht geprüft'"); }
await el.uploadFiles([{ name: "a.pdf" }, { name: "b.csv" }]);
if (!toasts.some((t) => t[1] && t[0].includes("nur PDF"))) { bad++; console.log("Gemischte Auswahl wurde nicht abgelehnt"); }
shadow.querySelectorAll = () => [];
// Blättern durch die Monate
const calls = [];
const origWS = el._hass.callWS;
el._hass.callWS = async (m) => { calls.push(m); return origWS(m); };
for (const [start, fn, want] of [["2026-01", "do_month_prev", "2025-12"], ["2026-12", "do_month_next", "2027-01"], ["2026-05", "do_month_next", "2026-06"]]) {
  el._month = start; await el[fn]();
  if (el._month !== want) { bad++; console.log("Blättern falsch:", start, fn, "->", el._month, "erwartet", want); }
}
await el.do_month_now();
if (el._month !== new Date().toISOString().slice(0, 4) + "-" + String(new Date().getMonth() + 1).padStart(2, "0")) { bad++; console.log("Aktueller Monat falsch:", el._month); }
if (!calls.some((c) => c.type === "finanzcheck/data" && c.month === "2027-01")) { bad++; console.log("Beim Blättern wurde der Monat nicht neu geladen"); }
el._tab = "month"; el.render();
if (!shadow.innerHTML.includes("Vormonat") || !shadow.innerHTML.includes("Nächster Monat")) { bad++; console.log("Pfeile fehlen im Monat-Reiter"); }
el._tab = "bookings"; el.render();
if (!shadow.innerHTML.includes("Vormonat") || !shadow.innerHTML.includes("Nächster Monat")) { bad++; console.log("Pfeile fehlen im Umsätze-Reiter"); }
console.log("Blättern getestet:", calls.length, "Ladevorgänge");
console.log("Upload getestet:", infos.length, "Meldungen");
console.log(bad || forms.length !== 3 ? "SMOKE-TEST FEHLGESCHLAGEN" : "SMOKE-TEST OK");
process.exit(bad || forms.length !== 3 ? 1 : 0);
