// Rauchtest für T-151: Das Neuzeichnen nach der Regelübersicht wischt weder ein offenes Fenster noch einen Hinweis weg (DOM-Attrappe, kein echter Browser).
// Aufruf: node tests/panel_smoke/t151_smoke.mjs <panel.js>
import fs from "node:fs";
import vm from "node:vm";

const [, , panelPath] = process.argv;
let Cls = null;
let overlays = [], toasts = [];
const shadow = {
  innerHTML: "", addEventListener() {}, appendChild() {},
  querySelector(sel) { return sel === ".overlay, .toast" ? (overlays[0] || toasts[0] || null) : null; },
  querySelectorAll(sel) { return sel === ".overlay" ? overlays : []; },
};
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const ctx = {
  HTMLElement, customElements: { get: () => undefined, define: (_n, c) => { Cls = c; } }, Intl, console, setTimeout, TextDecoder,
  localStorage: { getItem: () => null, setItem() {}, removeItem() {} },
  document: { body: { appendChild() {} }, addEventListener() {}, removeEventListener() {}, createElement: () => ({ className: "", attrs: {}, appendChild() {}, remove() {}, setAttribute() {}, hasAttribute: () => false, addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] }) },
  URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} }, confirm: () => true, FormData: class {},
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(panelPath, "utf-8"), ctx);
if (!Cls) throw new Error("Panel nicht registriert");

let bad = 0;
const must = (c, m) => { if (!c) { bad++; console.log("FEHLER:", m); } };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// 1) kein Fenster offen: sofort neu zeichnen
{
  const el = new Cls(); let n = 0; el.render = () => { n++; }; el._tab = "tools"; overlays = []; toasts = [];
  el.rulesInfoRedraw(); must(n === 1, "ohne offenes Fenster wird sofort neu gezeichnet: " + n);
}
// 2) anderer Reiter oder Fehler: nicht zeichnen
{
  const el = new Cls(); let n = 0; el.render = () => { n++; }; el._tab = "month"; overlays = []; toasts = [];
  el.rulesInfoRedraw(); must(n === 0, "anderer Reiter: kein Neuzeichnen");
  el._tab = "tools"; el._error = "x"; el.rulesInfoRedraw(); must(n === 0, "bei Fehler: kein Neuzeichnen");
}
// 3) offenes Fenster (Vorschau): nicht zeichnen, erst nach dem Schließen
{
  const el = new Cls(); let n = 0; el.render = () => { n++; }; el._tab = "tools"; overlays = [{}]; toasts = [];
  el.rulesInfoRedraw(); await wait(200); must(n === 0, "offenes Fenster bleibt stehen: " + n);
  overlays = []; await wait(700); must(n === 1, "nach dem Schließen wird einmal neu gezeichnet: " + n);
}
// 4) Hinweis (Toast) sichtbar: ebenso warten
{
  const el = new Cls(); let n = 0; el.render = () => { n++; }; el._tab = "tools"; overlays = []; toasts = [{}];
  el.rulesInfoRedraw(); await wait(200); must(n === 0, "Hinweis bleibt stehen: " + n);
  toasts = []; await wait(700); must(n === 1, "nach dem Hinweis wird neu gezeichnet: " + n);
}
// 5) rulesInfoLoad: späte Antwort bei offenem Fenster zeichnet nicht dazwischen
{
  const el = new Cls(); let n = 0; el.render = () => { n++; }; el._tab = "tools"; overlays = []; toasts = [];
  el._hass = { callWS: async () => { await wait(100); return { rules: { a: { hits: 1 } } }; } };
  const p = el.rulesInfoLoad(); overlays = [{}]; await p; await wait(100);
  must(n === 0, "Vorschau geöffnet während die Regelübersicht lädt: kein Neuzeichnen " + n);
  must(el._rulesInfo && el._rulesInfo.a, "Regelübersicht wurde übernommen");
  overlays = []; await wait(700); must(n === 1, "danach einmal neu gezeichnet: " + n);
}

if (bad) { console.log(bad + " Fehler"); process.exit(1); }
console.log("t151_smoke: OK");
