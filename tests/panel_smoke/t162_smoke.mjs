// Rauchtest für T-162 (Amazon-Warengruppen und gelernte Artikelregeln) mit DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/t162_smoke.mjs <panel.js> <daten.json>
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

// ---- T-162: Dialog "Warengruppen zuordnen"
{
  let shown = null; const calls = [];
  el.showInfo = (t, html, right) => { shown = { t, html, right }; return { classList: { add() {} }, querySelectorAll: () => [], scrollTop: 0 }; };
  el.toast = () => {};
  const cat = Object.keys(el.D.categories)[0];
  el.call = async (svc, data) => {
    calls.push([svc, data]);
    if (svc === "amazon_groups") return { gruppen: [{ gruppe: "Kitchen", artikel: 12, umsaetze: 5, kategorie: "", vorschlag: cat }, { gruppe: "Apparel", artikel: 3, umsaetze: 2, kategorie: cat, vorschlag: "" }, { gruppe: "Misc", artikel: 1, umsaetze: 0, kategorie: "", vorschlag: "" }] };
    if (svc === "amazon_learn") return { vorschlaege: [{ pattern: "nasenspray", category: cat, treffer: 3, gesamt: 3, offen: 2, beispiele: ["Nasenspray A", "Nasenspray B"] }] };
    return { gespeichert: 1, angelegt: 1, dry_run: true, bestellungen_neu: 0, bestellungen_gesamt: 3, umsaetze: 1, zugeordnet: 1, sicher: 1, unsicher: 0, ohne_bestellung: 0, kategorie_geaendert: 1, aufgeteilt: 0, gesperrt: 0, beispiele: [], artikel_ohne_regel: [], artikel_ohne_regel_anzahl: 0 };
  };
  await el.do_amazon_groups();
  must(shown && shown.t === "Amazon-Warengruppen zuordnen" && shown.html.includes("Kitchen") && shown.html.includes('data-grp="0"') && !shown.html.includes('data-grp="1"') && !shown.html.includes("Apparel") && !shown.html.includes("Misc"), "Gruppen-Dialog zeigt nur offene Warengruppen");
  must(shown.right.includes("amazon-groups-toggle"), "Knopf zum Einblenden zugeordneter Gruppen");
  must(new RegExp(`<option value="${cat}" selected`).test(shown.html), "Vorschlag ist vorbelegt");
  must(shown.html.includes("Vorschlag</span>"), "Hinweis Vorschlag");
  const selects = [{ value: cat, getAttribute: () => "0" }];
  const fakeOv = { remove() {}, querySelectorAll: (sel) => (sel === "select[data-grp]" ? selects : []) };
  overlays.length = 0; overlays.push(fakeOv);
  calls.length = 0; await el.do_amazon_groups_save();
  must(calls[0][0] === "set_amazon_groups" && calls[0][1].groups.Kitchen === cat && !("Apparel" in calls[0][1].groups), "Speichern schickt je Gruppe die Kategorie: " + JSON.stringify(calls[0]));
  must(calls.some((c) => c[0] === "import_amazon" && c[1].dry_run === true), "danach Probelauf der Zuordnung");
  overlays.length = 0; overlays.push({ remove() {} });
  shown = null; await el.do_amazon_groups_toggle();
  must(shown && shown.html.includes("Apparel") && shown.html.includes('data-grp="1"'), "Umschalter zeigt auch zugeordnete Gruppen");
  overlays.length = 0; overlays.push({ remove() {} });
  await el.do_amazon_groups_toggle();
  shown = null; await el.do_amazon_learn();
  must(shown && shown.t === "Amazon-Artikelregeln vorschlagen" && shown.html.includes("nasenspray") && shown.html.includes("3 von 3") && shown.html.includes('data-al="0"'), "Vorschlagsdialog");
  const boxes = [{ checked: true, getAttribute: () => "0" }];
  overlays.length = 0; overlays.push({ remove() {}, querySelectorAll: (sel) => (sel === "input[data-al]" ? boxes : []) });
  calls.length = 0; await el.do_amazon_learn_save();
  must(calls[0][0] === "add_amazon_rules" && calls[0][1].rules[0].pattern === "nasenspray" && calls[0][1].rules[0].category === cat, "Regeln anlegen: " + JSON.stringify(calls[0]));
  boxes[0].checked = false; calls.length = 0; await el.do_amazon_learn_save();
  must(calls.length === 0, "ohne Auswahl keine Regel");
  // leere Liste
  el.call = async (svc) => (svc === "amazon_groups" ? { gruppen: [] } : { vorschlaege: [] });
  shown = null; await el.do_amazon_groups(); must(shown && shown.html.includes("Noch keine Warengruppen"), "leerer Zustand Gruppen");
  shown = null; await el.do_amazon_learn(); must(shown && shown.html.includes("Keine Vorschläge") && !shown.right, "leerer Zustand Vorschläge");
}

if (bad) { console.log("T-162-RAUCHTEST FEHLGESCHLAGEN (" + bad + ")"); process.exit(1); }
console.log("T-162-RAUCHTEST OK");
