// Rauchtest für Phase 6b (T-138 Kontostand-Standard, T-137 Tabelle groß, T-136 Wertpapierabrechnung) mit DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/phase6b_smoke.mjs <panel.js> <daten.json>
import fs from "node:fs";
import vm from "node:vm";

const [, , panelPath, dataPath] = process.argv;
const data = JSON.parse(fs.readFileSync(dataPath, "utf-8"));
let Cls = null;
const store = {};
let storageBroken = false;
const localStorage = {
  getItem(k) { if (storageBroken) throw new Error("gesperrt"); return k in store ? store[k] : null; },
  setItem(k, v) { if (storageBroken) throw new Error("gesperrt"); store[k] = String(v); },
  removeItem(k) { if (storageBroken) throw new Error("gesperrt"); delete store[k]; },
};
let tws = [], overlays = [];
const shadow = {
  innerHTML: "", listeners: {}, addEventListener(t, f) { this.listeners[t] = f; },
  appendChild(o) { overlays.push(o); }, querySelector() { return null; },
  querySelectorAll(sel) { return sel === ".tw" ? tws : sel === ".overlay" ? overlays : []; },
};
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const mkClassList = (init) => { const s = new Set(init); return { contains: (c) => s.has(c), toggle: (c, on) => { if (on === undefined ? !s.has(c) : on) s.add(c); else s.delete(c); return s.has(c); }, add: (c) => s.add(c), has: (c) => s.has(c) }; };
const ctx = {
  HTMLElement, customElements: { get: () => undefined, define: (_n, c) => { Cls = c; } }, Intl, console, setTimeout, TextDecoder, localStorage,
  document: {
    body: { appendChild() {} }, addEventListener() {}, removeEventListener() {},
    createElement: () => {
      const o = { className: "", attrs: {}, l: {}, removed: false, appendChild() {}, remove() { this.removed = true; }, click() {}, setAttribute(k, v) { this.attrs[k] = v; }, hasAttribute(k) { return k in this.attrs; },
        set innerHTML(v) { this._h = v; this.modal = { classList: mkClassList(/modal [a-z ]*big/.test(v) ? ["modal", "big"] : ["modal"]) }; }, get innerHTML() { return this._h; }, addEventListener(t, f) { this.l[t] = f; },
        querySelector: (sel) => (sel === ".modal" ? o.modal : null), querySelectorAll: () => [] };
      o.modal = { classList: mkClassList(["modal", "imp"]) };
      return o;
    },
  },
  URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} },
  confirm: () => true, FormData: class { constructor() { this.parts = []; } append(k, v, n) { this.parts.push([k, v, n]); } },
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(panelPath, "utf-8"), ctx);
if (!Cls) throw new Error("Panel nicht registriert");

let bad = 0;
const must = (c, m) => { if (!c) { bad++; console.log("FEHLER:", m); } };
const el = new Cls();
el._hass = { callWS: async (m) => (m.type === "finanzcheck/data" ? data : {}) };
await el.load();

// ---- T-138: Kontostand setzen ist im Probelauf standardmäßig Ja, wenn Endsalden mit Konto vorliegen
{
  let shown = null; const keepInfo = el.showInfo, keepCall = el.call;
  el.showInfo = (t, html, right, cls) => { shown = { t, html, right: right || "", cls }; return { classList: { add() {} }, querySelectorAll: () => [], scrollTop: 0 }; };
  const base = { neu: 3, duplikate: 0, konto_ergaenzt: 0, konten: [{ datei: "a.pdf", anzahl: 3, account: "a1", how: "gewaehlt" }], ohne_konto: [], vorschlaege: [], moegliche: [], moegliche_dubletten: 0 };
  const stand = [{ account: "a1", konto: "Giro", date: "2026-01-31", value: 100, prev: 90 }];
  const start = (dry) => { el._up = { statements: [{ datei: "a.pdf", von: "2026-01-01", bis: "2026-01-31", anzahl: 3 }] }; el._impAcc = {}; el._impSel = new Set(); el._impSetBal = null; el._sugCat = {}; el.call = async () => dry; return el.renderImportDry(); };
  await start({ ...base, staende: stand, staende_zu_setzen: 1 });
  must(el._impSetBal === true && /<option value="1" selected>Ja/.test(shown.html), "mit Endsaldo und Konto: Kontostand setzen steht auf Ja");
  must(shown.html.includes("Neuer Stand") && shown.html.includes("Bisher am selben Tag"), "Tabelle der Stände sichtbar");
  // Nutzer wählt Nein: bleibt bei Neuzeichnen
  el._impSetBal = false; await el.renderImportDry();
  must(el._impSetBal === false && /<option value="0" selected>Nein/.test(shown.html), "Wahl Nein bleibt erhalten");
  // CSV ohne Endsaldo: Nein, keine Tabelle, kein Zwang
  await start({ ...base, staende: [], staende_zu_setzen: 0 });
  must(el._impSetBal !== true && /<option value="0" selected>Nein/.test(shown.html) && !shown.html.includes("Neuer Stand"), "ohne Endsaldo: Nein, keine Tabelle");
  // Konto wird erst später gewählt: Standard greift beim nächsten Neuzeichnen
  await start({ ...base, konten: [{ datei: "a.pdf", anzahl: 3, account: "", how: "" }], ohne_konto: ["a.pdf"], staende: [], staende_zu_setzen: 0 });
  must(el._impSetBal !== true, "ohne Konto noch kein Stand: Nein");
  el.call = async () => ({ ...base, staende: stand, staende_zu_setzen: 1 }); await el.renderImportDry();
  must(el._impSetBal === true, "nach Kontowahl mit Stand: Ja");
  // Importaufruf nimmt die Wahl
  const sent = []; el.call = async (s, d) => { sent.push([s, d]); return { neu: 3, staende: [{}], dateien: ["a.pdf"] }; };
  const keepAsk = ctx.confirm; ctx.confirm = () => true; await el.do_bimport_real(""); ctx.confirm = keepAsk;
  must(sent.length === 1 && sent[0][1].set_balances === true, "Import sendet set_balances true: " + JSON.stringify(sent));
  el.showInfo = keepInfo; el.call = keepCall;
}

// ---- T-137: Tabelle groß anzeigen in den datenreichen Reiter-Tabellen
{
  const D = el.D;
  const tabIds = (tab) => { el._tab = tab; el.render(); return [...shadow.innerHTML.matchAll(/data-tw="([^"]+)"/g)].map((m) => m[1]); };
  const need = (tab, ids, label) => { const got = tabIds(tab); for (const i of ids) must(got.includes(i), `${label}: Knopf groß für "${i}" fehlt (vorhanden: ${got.join(",")})`); return got; };
  need("month", ["month_sum", "month_items"], "Monat");
  must(shadow.innerHTML.includes('data-act="actual"'), "Monat: Ist-Felder im Reiter vorhanden");
  need("bookings", ["bookings", "income_src", "by_cat"], "Umsätze");
  // Depot: mit Beispieldaten für Watchlist, Buchungen und Pläne
  D.plans = D.plans || {};
  const got = need("depot", ["depots", "positions", "transactions", "plans"], "Depot");
  must(new Set(got).size === got.length, "Depot: Kennungen eindeutig " + got.join(","));
  D.portfolio.positions.push({ id: "w_test", name: "Watch Test", watch: true, units: 0, currency: "EUR", depot: Object.keys(D.depots)[0] });
  need("depot", ["watchlist"], "Depot (Watchlist)");
  D.portfolio.positions.pop();
  // Steuerjahr: Auswertung (Einzelbuchungen je Steuerart, Vorschläge, Hinweise)
  D.tax = { types: [{ id: "t1", name: "Test" }, { id: "t2", name: "Zwei" }] };
  el._taxYear = 2025;
  const e1 = { date: "2025-03-01", counterparty: "Gegen", purpose: "Zweck", gross: 10, share: 100, deductible: 10, note: "", source: "manual", booking: "b1" };
  el._tax = { year: 2025, types: [{ id: "t1", name: "Test", count: 1, gross: 10, deductible: 10, share: 100, entries: [e1] }, { id: "t2", name: "Zwei", count: 1, gross: 10, deductible: 10, share: 100, entries: [e1] }],
    count: 2, gross: 20, deductible: 20, candidates: [{ date: "2025-04-01", counterparty: "X", purpose: "Y", gross: 5, suggest: "t1", booking: "b2" }], candidates_total: 1, missing: [{ type_name: "Test", name: "N", last_date: "2024-05-01", gross: 5 }] };
  const tg = need("tax", ["tax_t1", "tax_t2", "tax_cand", "tax_miss"], "Steuerjahr");
  must(!tg.includes("tax_sum") && tg.length === 4, "Steuerjahr: Übersicht (5 Spalten, wenige Zeilen) bewusst ohne Knopf " + tg.join(","));
  // Importprotokoll
  D.import_log = [{ id: "l1", time: "2026-01-01T10:00", added: 1, stats: {}, files: [{ name: "a.pdf" }], balances: 0 }];
  must(["import", "tools", "overview"].some((t) => tabIds(t).includes("import_log")), "Importprotokoll: Knopf groß");
  // Vollbild verändert keine Eingaben: nur Klassen werden umgeschaltet, kein Neuzeichnen
  el._tab = "month"; el.render();
  const before = shadow.innerHTML, btnEl = { textContent: "" };
  tws = [{ dataset: { tw: "month_items" }, classList: mkClassList([]), querySelector: () => btnEl }];
  el.do_tw_big("month_items");
  must(el._twFull === "month_items" && tws[0].classList.has("full") && shadow.innerHTML === before, "Monat: Vollbild ohne Neuzeichnen (Eingaben bleiben)");
  // Nach einem Neuzeichnen (z. B. nach dem Speichern eines Ist-Betrags) bleibt die Tabelle groß; Reiterwechsel stellt zurück
  el.render(); must(el._twFull === "month_items", "Vollbild bleibt nach Neuzeichnen im selben Reiter");
  el._tab = "depot"; el.render(); must(el._twFull === null, "Reiterwechsel stellt die große Tabelle zurück");
  tws = [];
}

// ---- T-136: Wertpapierabrechnung (PDF) importieren
{
  const eurTxt = (v) => vm.runInContext(`eur(${v})`, ctx);
  el._tab = "depot"; el.render();
  must(shadow.innerHTML.includes('data-act="depot-upload"') && shadow.innerHTML.includes("Wertpapierabrechnung importieren …"), "Depot: Abkürzung Wertpapierabrechnung importieren");
  // T-145: derselbe Ablauf auch im Reiter Import, unter dem Kontoauszug-Import und vor dem Importprotokoll; nur eine Aktion im Code
  el._tab = "import"; el.render();
  {
    const h = shadow.innerHTML, a = h.indexOf("<h2>Kontoauszug importieren</h2>"), b = h.indexOf("<h2>Wertpapierabrechnung importieren</h2>"), c = h.indexOf("<h2>Kurse importieren</h2>");
    must(a >= 0 && b > a && c > b, "Import: Abschnitt Wertpapierabrechnung unter Kontoauszug und vor Kurse");
    const section = h.slice(b, c);
    must(section.includes('data-act="depot-upload"') && section.includes("Wertpapierabrechnung (PDF) hochladen") && /Quartalsauszug/.test(section) && /nichts importiert/.test(section) && /Probelauf/.test(section) && /Rückgängig/.test(section), "Import: Knopf und Hinweistext");
    const src = fs.readFileSync(panelPath, "utf-8");
    must((src.match(/do_depot_upload\(\) \{/g) || []).length === 1 && (src.match(/async depotUploadFiles\(/g) || []).length === 1 && (src.match(/data-act="depot-upload"/g) || []).length === 0, "nur ein Ablauf im Code, beide Knöpfe nutzen die Aktion depot-upload");
  }
  el._tab = "depot"; el.render();
  let shown = null, closed = null;
  const keepInfo = el.showInfo, keepCall = el.call, keepAsk = ctx.confirm;
  el.showInfo = (t, html, right, cls, onClose) => { shown = { t, html, right: right || "", cls, onClose }; return { classList: { add() {} }, querySelectorAll: () => [], scrollTop: 0 }; };
  const row = (status, extra = {}) => ({ status, datei: "a.pdf", depot_nr: "11112222", depot_name: "Muster Depot", ud: "01", isin: "DE0005140008", name: "Beispiel Welt Fonds", position_name: "Beispiel Welt Fonds", date: "2026-03-12",
    art: "Anlage", side: "buy", units: 10, price: 50, amount: 500, surcharge: null, fee_included: 0, note: "Kauf", reason: "", ...extra });
  const dry = { dry_run: true, neu: 2, vorhanden: 1, doppelt: 1, depot_unbekannt: 0, position_fehlt: 0, positionen_neu: 1, wiederanlagen: 1, verkaeufe: 0, hinweise: ["Hinweis Test"],
    tabelle: [row("neu", { position_new: true }), row("neu", { art: "Wiederanlage", tax_info: { steuern: 90.86 }, fee_included: 4.68 }), row("vorhanden", { reason: "gleiche Buchung vorhanden" }), row("doppelt", { reason: "doppelt" })],
    abgleich: [{ depot_name: "Muster Depot", ud: "01", isin: "DE0005140008", name: "Beispiel Welt Fonds", date: "2026-03-12", laut_abrechnung: 10, in_finanzcheck: 10, ok: true },
      { depot_name: "Muster Depot", ud: "02", isin: "US0378331005", name: "Beispiel Anleihen Fonds", date: "2026-03-12", laut_abrechnung: 8, in_finanzcheck: 6, ok: false }] };
  // Upload: Anfrage geht an depot_upload (nicht an den Kontoauszug-Upload), Probelauf folgt
  const reqs = [];
  el._hass.fetchWithAuth = async (url, opts) => { reqs.push([url, opts.method]); return { json: async () => ({ ok: true, documents: [{ datei: "a.pdf" }], skipped: [{ datei: "q.pdf", grund: "Das ist ein Auszug" }], doppelt: [{ datei: "a (1).pdf", gleich: "a.pdf" }] }) }; };
  const sent = []; el.call = async (s, d) => { sent.push([s, d]); return dry; };
  await el.depotUploadFiles([{ name: "a.pdf" }, { name: "q.pdf" }, { name: "a (1).pdf" }]);
  must(reqs.length === 1 && reqs[0][0] === "/api/finanzcheck/depot_upload" && reqs[0][1] === "POST", "Upload an depot_upload: " + JSON.stringify(reqs));
  must(sent.length === 1 && sent[0][0] === "import_depot_statements" && sent[0][1].dry_run === true && sent[0][1].create_positions === true, "Probelauf ruft import_depot_statements: " + JSON.stringify(sent));
  const h = shown.html;
  must(shown.t === "Wertpapierabrechnung geprüft" && h.includes("2 neue Buchungen (davon 1 Wiederanlagen, 0 Verkäufe).") && h.includes("1 schon vorhanden, 1 doppelt in den Dateien, 1 neue Positionen."), "Probelauf: Zusammenfassung");
  const ths = [...h.matchAll(/<th class="([^"]*)"[^>]*>([^<]*)/g)].map((m) => m[2]);
  for (const c of ["Datum", "Status", "Depot", "UD", "Position", "Art", "Stück", "Kurs", "Betrag", "Gebühr (Aufschlag)", "Steuer", "Hinweis"]) must(ths.includes(c), "Spalte " + c);
  must(h.includes("neue Position") && h.includes("schon vorhanden") && h.includes("doppelt in den Dateien") && h.includes("Wiederanlage") && h.includes(eurTxt(90.86)), "Zeilen: Status, neue Position, Wiederanlage, Steuer");
  must(h.includes("Hinweis Test") && h.includes("q.pdf") && h.includes("a (1).pdf hat denselben Inhalt wie a.pdf"), "Hinweise, nicht gelesene und doppelte Dateien");
  must(h.includes("Abweichung") && h.includes("stimmt") && h.includes("Abgleich mit dem Bestand laut Abrechnung"), "Abgleich mit Abweichung");
  must(shown.right.includes('data-act="depot-import-real"') && typeof shown.onClose === "function", "Importknopf und Schließen-Handler");
  // Schließen ohne Import verwirft die wartende Datei (DELETE)
  reqs.length = 0; shown.onClose(); await new Promise((r) => setTimeout(r, 5));
  must(reqs.length === 1 && reqs[0][1] === "DELETE" && reqs[0][0] === "/api/finanzcheck/depot_upload", "Schließen verwirft: " + JSON.stringify(reqs));
  reqs.length = 0; shown.onClose(); await new Promise((r) => setTimeout(r, 5));
  must(reqs.length === 0, "kein zweites Verwerfen");
  // Unbekannte Positionen: Nein wird an den Dienst gegeben
  el._dp = { skipped: [], doppelt: [], create: true }; el._dpOwn = true; sent.length = 0;
  el._onChange({ target: { dataset: { act: "imp-dp-create" }, tagName: "SELECT", value: "0" } }); await new Promise((r) => setTimeout(r, 5));
  must(el._dp.create === false && sent.length === 1 && sent[0][1].create_positions === false && /<option value="0" selected>Nein/.test(shown.html), "Positionen anlegen = Nein");
  // Import: Rückfrage, dry_run false, Erfolgsfenster mit Abweichung
  sent.length = 0; let q = ""; ctx.confirm = (m) => { q = m; return true; };
  el.call = async (s, d) => { sent.push([s, d]); return { ...dry, dry_run: false, protokoll_id: "x1" }; };
  await el.do_depot_import_real();
  must(/2 Buchungen/.test(q) && /Rückgängig/.test(q), "Rückfrage: " + q);
  must(sent.length === 1 && sent[0][1].dry_run === false && sent[0][1].create_positions === false, "Import ruft mit dry_run false: " + JSON.stringify(sent));
  must(shown.t === "Import erfolgreich" && shown.cls === "cmp" && shown.html.includes("2 neue Buchungen importiert.") && shown.html.includes("1 neue Positionen angelegt.") && shown.html.includes("weichen vom Bestand"), "Erfolgsfenster");
  must(el._dpOwn === false, "nach dem Import wird nicht mehr verworfen");
  // abgelehnter Upload: nichts gespeichert, Meldung mit Grund
  el._hass.fetchWithAuth = async () => ({ json: async () => ({ ok: false, skipped: [{ datei: "q.pdf", grund: "Das ist ein Auszug" }] }) });
  await el.depotUploadFiles([{ name: "q.pdf" }]);
  must(shown.t === "Wertpapierabrechnung abgelehnt (nichts gespeichert)" && shown.html.includes("q.pdf") && shown.html.includes("Das ist ein Auszug"), "Ablehnung mit Grund");
  let toast = ""; const keepToast = el.toast; el.toast = (m) => { toast = m; };
  await el.depotUploadFiles([{ name: "x.csv" }]);
  must(/nur PDF/.test(toast), "CSV wird hier abgelehnt: " + toast); el.toast = keepToast;
  // Importprotokoll: Eintrag der Art Depot (Zeile, Details, Rückgängig-Text)
  el.D.import_log = [{ id: "d1", kind: "depot", time: "2026-12-08T10:00", added: 5, stats: { vorhanden: 2, doppelt: 1, positionen_neu: 1, wiederanlagen: 2, verkaeufe: 1 }, files: [{ name: "x.pdf", format: "pdf", layout: "depot", anzahl: 5 }], merged: 0, balances: 0 }];
  el._tab = "import"; el.render();
  const logHtml = el.importLogHtml();
  must(logHtml.includes('<span class="chip">Depot</span>') && logHtml.includes("x.pdf") && logHtml.includes('data-act="import-undo"'), "Importprotokoll: Depot-Eintrag mit Rückgängig");
  el.do_import_log_view("d1");
  must(shown.html.includes("Wertpapierabrechnung") && shown.html.includes("Neu importiert (Buchungen)") && shown.html.includes("PDF (Wertpapierabrechnung)"), "Protokoll-Details Depot");
  el.call = async () => ({ entfernt: 5, positionen_entfernt: 1, positionen_behalten: 0, depot: 1, dry_run: true });
  await el.do_import_undo("d1");
  must(shown.html.includes("Es werden 5 Buchungen dieses Imports entfernt und 1 dabei angelegte Positionen.") && !shown.html.includes("Lückenprüfung"), "Rückgängig-Vorschau Depot: " + shown.html.slice(0, 120));
  el.showInfo = keepInfo; el.call = keepCall; ctx.confirm = keepAsk;
}

console.log(bad ? `PHASE6B-RAUCHTEST FEHLGESCHLAGEN (${bad})` : "PHASE6B-RAUCHTEST OK");
process.exit(bad ? 1 : 0);
