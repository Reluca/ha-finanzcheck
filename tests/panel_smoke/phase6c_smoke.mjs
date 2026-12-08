// Rauchtest für Phase 6c (T-141 Reiterreihenfolge, T-142 Sammelabbuchungen und Vertragsnummer, T-140 Vertragsende) mit DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/phase6c_smoke.mjs <panel.js> <daten.json>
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


// ---- T-141: Reiter Steuerjahr steht hinter Konten; Hinweis-Tabellen sind vergrößerbar
{
  el._tab = "overview"; el.render();
  const order = [...shadow.innerHTML.matchAll(/class="tab[^"]*" data-act="tab" data-tab="([^"]+)"/g)].map((m) => m[1]);
  must(order.join(",") === "overview,month,bookings,items,depot,accounts,tax,import,tools", "Reihenfolge der Reiter: " + order.join(","));
}

// ---- T-142: Sammelabbuchung, Vertragsnummer in Liste und Suche, Vorschau-Dialog, Steuerjahr-Spalte
{
  const D = el.D, ids = Object.keys(D.bookings);
  const col1 = ids.find((k) => D.bookings[k].collective?.ok), col2 = ids.find((k) => D.bookings[k].collective && !D.bookings[k].collective.ok), ctr1 = ids.find((k) => (D.bookings[k].contracts || []).includes("5.5555555.55"));
  must(col1 && col2 && ctr1, "Testdaten: Sammelabbuchung, falsche Summe, einzelne Vertragsnummer");
  must(D.bookings[col1].collective.n === 2 && D.bookings[col1].contracts.join("|") === "1.2345678.90|3.9876543.21", "Server liefert Anzahl und Nummern: " + JSON.stringify(D.bookings[col1].collective));
  el._tab = "bookings"; el._bfilter = "all"; el._bacc = ""; el._month = D.bookings[col1].date.slice(0, 7); el._bq = ""; el.render();
  let h = shadow.innerHTML;
  must(h.includes("Sammelabbuchung: 2 Verträge") && h.includes(`data-act="booking-collective" data-id="${col1}"`), "Liste: Hinweis und Knopf für die Sammelabbuchung");
  must(h.includes("Nicht aufgeteilt: Summe passt nicht") && !h.includes(`data-act="booking-collective" data-id="${col2}"`), "falsche Summe: Hinweis, kein Knopf");
  must(h.includes("Vertrag: 5.5555555.55") && h.includes("Vertrag: 1.2345678.90, 3.9876543.21"), "Liste: Vertragsnummer als Marke");
  must(h.includes('data-act="bq"'), "Suchfeld vorhanden");
  const nRows = () => (shadow.innerHTML.match(/data-act="booking-edit"/g) || []).length;
  const all = nRows();
  el._bq = "5.5555555"; el.render(); must(nRows() === 1 && shadow.innerHTML.includes("Vertrag: 5.5555555.55"), "Suche nach Vertragsnummer (mit Punkten): " + nRows());
  el._bq = "555555555"; el.render(); must(nRows() === 1, "Suche nach Vertragsnummer ohne Punkte: " + nRows());
  el._bq = "98765"; el.render(); must(nRows() === 2, "Suche trifft nur im Verwendungszweck/Nummern der Sammelabbuchungen: " + nRows());
  el._bq = "zzzqqq"; el.render(); must(nRows() === 0, "Suche ohne Treffer");
  el._bq = "xx"; el.render(); must(nRows() === 0, "kurzer Suchtext ohne Zeichentreffer");
  el._bq = ""; el.render(); must(nRows() === all && all >= 3, "ohne Suche alle Umsätze");

  // Vorschau-Dialog
  const cat0 = Object.keys(D.categories)[0], item0 = Object.keys(D.items)[0];
  const parts = [{ contract: "1.2345678.90", period: "11/2026", amount: -319.69, item: item0, category: cat0, note: "1.2345678.90 11/2026" },
    { contract: "3.9876543.21", period: "11/2026", amount: -1438.01, item: null, category: null, note: "3.9876543.21 11/2026" }];
  const keepW = el._hass.callWS, keepCall = el.call, keepToast = el.toast;
  const asked = []; el._hass.callWS = async (m) => { asked.push(m); return { response: { parts, total: -1757.7, n: 2 } }; };
  const before = overlays.length;
  await el.do_booking_collective(col1);
  must(asked.length === 1 && asked[0].service === "get_collective_split" && asked[0].data.id === col1, "Vorschlag wird vom Dienst geholt");
  const ov = overlays[overlays.length - 1];
  must(overlays.length === before + 1 && ov._h.includes("Sammelabbuchung aufteilen") && ov._h.includes("Vorschau") && ov._h.includes("Vertrag 1.2345678.90") && ov._h.includes("Vertrag 3.9876543.21"), "Dialog zeigt Vorschau mit Vertragsnummern");
  must(/data-spl="save" disabled/.test(ov._h) && /Rest: 0 /.test(ov._h), "Speichern gesperrt, solange eine Kategorie fehlt (Summe stimmt schon): " + (ov._h.match(/Rest:[^<]*/) || [""])[0]);
  const sent = []; el.call = async (svc, d) => { sent.push([svc, d]); return {}; }; let msg = ""; el.toast = (m) => { msg = m; };
  ov.l.change({ target: { dataset: { spl: "cat", i: "1" }, tagName: "SELECT", value: cat0 } });
  await ov.l.click({ target: { dataset: { spl: "save" }, tagName: "BUTTON", disabled: false } }); await new Promise((r) => setTimeout(r, 5));
  must(sent.length === 1 && sent[0][0] === "split_booking" && sent[0][1].collective === true, "Speichern ruft split_booking mit collective: " + JSON.stringify(sent));
  const sp = sent[0][1].parts;
  must(sp.length === 2 && sp[0].item === item0 && sp[0].contract === "1.2345678.90" && sp[1].contract === "3.9876543.21" && !("item" in sp[1]), "Teile mit Posten und Vertragsnummer");
  must(Math.round((sp[0].amount + sp[1].amount) * 100) === Math.round(D.bookings[col1].amount * 100) && sp[0].amount === -319.69 && sp[1].amount === -1438.01, "Summe der Teile = Umsatz, Vorzeichen Ausgabe");
  // Fehlerfall: Dienst meldet, dass die Summe nicht passt; kein Dialog
  el._hass.callWS = async () => { throw new Error("Nicht aufgeteilt: Summe passt nicht"); }; const n2 = overlays.length; msg = "";
  await el.do_booking_collective(col2);
  must(overlays.length === n2 && /Nicht aufgeteilt/.test(msg), "Fehlerfall: Meldung statt Dialog: " + msg);
  // normales Aufteilen schickt kein collective
  el.call = async (svc, d) => { sent.push([svc, d]); return {}; }; sent.length = 0;
  el.do_booking_split(ids.find((k) => !D.bookings[k].collective && !D.bookings[k].item && D.bookings[k].kind !== "transfer"));
  const ov2 = overlays[overlays.length - 1]; must(ov2._h.includes("Umsatz aufteilen") && !ov2._h.includes("Vorschau"), "normales Aufteilen unverändert");
  el._hass.callWS = keepW; el.call = keepCall; el.toast = keepToast;

  // Steuerjahr: Spalte Vertragsnummer
  D.tax = { types: [{ id: "t1", name: "Test" }] }; el._taxYear = 2025;
  el._tax = { year: 2025, types: [{ id: "t1", name: "Test", count: 1, gross: 10, deductible: 10, share: 100,
    entries: [{ date: "2025-03-01", counterparty: "Gegen", purpose: "Zweck", gross: 10, share: 100, deductible: 10, note: "", source: "item", booking: "b1", contract: "1.2345678.90" }] }], count: 1, gross: 10, deductible: 10, candidates: [], candidates_total: 0, missing: [] };
  el._tab = "tax"; el.render();
  must(shadow.innerHTML.includes("Vertragsnummer") && shadow.innerHTML.includes("1.2345678.90"), "Steuerjahr: Spalte Vertragsnummer");
}

// ---- T-140: abgelaufenes Vertragsende: Hinweis im Reiter Posten und im Hinweis-Fenster, Beenden, Ignorieren, Automatik, Datumsfeld
{
  const D = el.D, ce = D.contract_expired || [], fit = Object.keys(D.items).find((k) => D.items[k].name === "Fitness Muster");
  must(ce.length === 1 && ce[0].item === fit && ce[0].end_month === "2026-09" && ce[0].contract_end === "2026-09-15", "Server liefert den abgelaufenen Vertrag (auch aus TT.MM.JJJJ): " + JSON.stringify(ce));
  el._tab = "items"; el.render();
  let h = shadow.innerHTML;
  must(h.includes("Vertrag abgelaufen: Posten beenden?") && h.includes(`data-act="ce-end" data-id="${fit}"`) && h.includes(`data-act="ce-ignore" data-id="${fit}"`) && h.includes("Zum Vertragsende beenden") && h.includes("09/2026"), "Reiter Posten: Hinweis mit beiden Knöpfen");
  must(h.includes('data-act="ce-auto"') && !/data-act="ce-auto" checked/.test(h), "Schalter Automatik vorhanden und standardmäßig aus");
  D.contract_expired = []; el.render(); must(!shadow.innerHTML.includes("Vertrag abgelaufen: Posten beenden?"), "ohne Hinweis keine Zeile"); D.contract_expired = ce;

  const keepCall = el.call, keepAsk = ctx.confirm, keepToast = el.toast, sent = []; let q = "";
  el.call = async (svc, d) => { sent.push([svc, d]); return {}; }; el.toast = () => {};
  ctx.confirm = (m) => { q = m; return false; }; await el.do_ce_end(fit);
  must(sent.length === 0 && /09\/2026/.test(q) && /Plan endet/.test(q) && /Einmalzahlung/.test(q), "Beenden: Rückfrage nennt Monat und Folgen, Nein ruft nichts auf: " + q.slice(0, 80));
  ctx.confirm = () => true; await el.do_ce_end(fit);
  must(sent.length === 1 && sent[0][0] === "end_item_at_contract_end" && sent[0][1].id === fit, "Ja ruft end_item_at_contract_end: " + JSON.stringify(sent));
  await el.do_ce_ignore(fit);
  must(sent.length === 2 && sent[1][0] === "ignore_contract_end" && sent[1][1].id === fit, "Ignorieren ruft ignore_contract_end");
  await el._onChange({ target: { dataset: { act: "ce-auto" }, tagName: "INPUT", checked: true } }); await new Promise((r) => setTimeout(r, 5));
  must(sent.length === 3 && sent[2][0] === "set_contract_end_auto" && sent[2][1].enabled === true, "Automatik an: " + JSON.stringify(sent[2]));
  D.contract_end_auto = true; el.render(); must(/data-act="ce-auto" checked/.test(shadow.innerHTML), "Schalter zeigt eingeschaltet");
  D.contract_end_auto = false;

  // Hinweis-Fenster (Erkennen & Hinweise)
  let shown = null; const keepInfo = el.showInfo, keepW = el._hass.callWS;
  el.showInfo = (t, html) => { shown = { t, html }; return { classList: { add() {} }, querySelectorAll: () => [], scrollTop: 0 }; };
  el._hass.callWS = async (m) => ({ response: m.service === "get_item_alerts" ? { hinweise: [{ kind: "contract_expired", item: fit, name: "Fitness Muster", contract_end: "2026-09-15", end_month: "2026-09" }] } : { vorschlaege: [] } });
  await el.do_recurring_open();
  must(shown && shown.html.includes("Vertrag abgelaufen") && shown.html.includes("Posten beenden?") && shown.html.includes("Zum Vertragsende beenden") && shown.html.includes("Ignorieren"), "Hinweis-Fenster zeigt den Eintrag mit Knöpfen");
  el.showInfo = keepInfo; el._hass.callWS = keepW; el.call = keepCall; ctx.confirm = keepAsk; el.toast = keepToast;

  // Datumsfeld im Postenformular: TT.MM.JJJJ wird zu JJJJ-MM-TT, Unlesbares wird erklärt
  const fld = (it) => el.itemFields(it, false).find((f) => f.n === "cend");
  must(fld({ name: "x", extra: { contract_end: "15.09.2026" } }).v === "2026-09-15" && fld({ name: "x", extra: { contract_end: "2026-09-15" } }).v === "2026-09-15", "Datumsfeld: beide Formate");
  must(fld({ name: "x", extra: { contract_end: "5.9.2026" } }).v === "2026-09-05" && fld({ name: "x", extra: {} }).v === "", "Datumsfeld: einstellige Teile, leer");
  const bad1 = fld({ name: "x", extra: { contract_end: "31.02.2026" } }); must(bad1.v === "" && /nicht lesbar/.test(bad1.h) && /31\.02\.2026/.test(bad1.h), "unlesbarer Text bleibt sichtbar");
  const end = el.itemFields({ name: "x", extra: { contract_end_auto: "2026-09-15" }, end: "2026-09" }, false).find((f) => f.n === "end");
  must(/Automatisch zum Vertragsende gesetzt/.test(end.h), "Ende automatisch gesetzt: Hinweis im Formular");
}

console.log(bad ? `PHASE6C-RAUCHTEST FEHLGESCHLAGEN (${bad})` : "PHASE6C-RAUCHTEST OK");
process.exit(bad ? 1 : 0);
