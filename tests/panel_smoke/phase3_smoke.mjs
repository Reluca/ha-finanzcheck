// Rauchtest für Phase 3 von v0.19.0 (T-124: Regeln mit Suchen in, UND, Ausschluss, Richtung) mit DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/phase3_smoke.mjs <panel.js> <daten.json>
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


// ---- Regeltabelle: Spalten links, Richtung sichtbar, neue Felder in eigenen Spalten, Altregel ohne Felder = beides / ohne UND / ohne Ausschluss
el._tab = "tools"; el.render();
{
  const h = shadow.innerHTML, ths = [...h.matchAll(/<th class="([^"]*)"[^>]*>([^<]*)/g)].map((m) => m[2]);
  const i0 = ths.indexOf("Richtung");  // davor: Nr. und In Worten (T-125)
  must(i0 > -1 && ths.slice(i0, i0 + 7).join("|") === "Richtung|Wenn der Text enthält|Suchen in|UND enthält|Enthält nicht|Kategorie|Posten", "Regeltabelle: Spaltenfolge " + ths.join("|"));
  must(ths.indexOf("gilt für") === -1, "Regeltabelle: alte Spalte 'gilt für' entfällt");
  const tb = h.slice(h.indexOf('data-tw="rules"')), body = tb.slice(tb.indexOf("<tbody>"), tb.indexOf("</tbody>"));
  const rows = body.split("</tr>").filter((r) => r.includes("<td"));
  const nrule = Object.values(data.rules).filter((r) => !r.archived).length;
  must(rows.length === nrule, `Regeltabelle: ${rows.length} Zeilen für ${nrule} Regeln`);
  const cells = (r) => [...r.matchAll(/<td class="([^"]*)"[^>]*>([\s\S]*?)<\/td>/g)].map((m) => m[2]);
  const nth = ths.length - ths.indexOf("Nr.") ; // Spalten der Regeltabelle
  const c1 = cells(rows[0]), c2 = cells(rows[1]);
  must(c1.length === 10 && c2.length === 10, "Regeltabelle: zehn Zellen je Zeile (mit Klartext) " + c1.length);
  must(c1[2].includes("↓ Ausgaben"), "Altregel: Richtung Ausgaben sichtbar: " + c1[2]);
  must(c1[4] === "Gegenseite und Verwendungszweck" && c1[5] === "" && c1[6] === "", "Altregel: beides, kein UND, kein Ausschluss: " + c1.slice(4, 7).join("|"));
  must(c2[3].includes("paypal") && c2[4] === "nur Gegenseite", "Regel 2: Suchtext und Bereich");
  must(c2[5].includes("tierbedarf|futter") && c2[5].includes("Verwendungszweck"), "Regel 2: UND-Text mit Bereich: " + c2[5]);
  must(c2[6].includes("retoure") && !c2[6].includes("chip"), "Regel 2: Ausschluss ohne Bereichsmarke bei beides: " + c2[6]);
  must(/cut/.test(rows[1]) && /title="[^"]*tierbedarf/.test(rows[1]), "Regel 2: gekürzte Zelle mit Tooltip");
}
// Richtungstexte
must(ruleLabels().dir[""] === "↕ Alle" && ruleLabels().dir.out === "↓ Ausgaben" && ruleLabels().dir.in === "↑ Einnahmen", "Richtungstexte");
function ruleLabels() { return { dir: { "": vm.runInContext('ruleDirLabel("")', ctx), out: vm.runInContext('ruleDirLabel("out")', ctx), in: vm.runInContext('ruleDirLabel("in")', ctx) } }; }

// ---- Formular: Felder und Vorbelegung (neu, bearbeiten, Altregel)
const forms = [], sent = [];
const keepForm = el.openForm, keepCall = el.call;
el.openForm = (o) => forms.push(o); el.call = async (s, d) => { sent.push([s, d]); return {}; };
el.do_rule_new(); {
  const f = forms.pop(), names = f.fields.map((x) => x.n);
  must(names.join(",") === "pattern,pattern_in,and_pattern,and_in,not_pattern,not_in,sign,category,item", "Formular: Felder " + names);
  must(f.fields[1].v === "both" && f.fields[3].v === "both" && f.fields[5].v === "both" && f.fields[6].v === "", "Formular neu: Standard beides, Richtung alle");
  must(f.fields[6].l.startsWith("RICHTUNG") && f.fields[6].o.length === 3, "Formular: Richtung deutlich beschriftet");
  await f.onSubmit({ pattern: "paypal", pattern_in: "counterparty", and_pattern: "tier|futter", and_in: "purpose", not_pattern: "retoure", not_in: "both", sign: "out", category: "c_food", item: "" });
  must(sent.length === 1 && sent[0][0] === "add_rule", "add_rule gesendet");
  const d = sent[0][1];
  must(d.pattern_in === "counterparty" && d.and_pattern === "tier|futter" && d.and_in === "purpose" && d.not_pattern === "retoure" && d.not_in === "both" && d.sign === "out", "add_rule mit allen Feldern: " + JSON.stringify(d));
  sent.length = 0;
  await f.onSubmit({ pattern: "aldi", category: "c_food", sign: "" });
  must(sent[0][1].pattern_in === "both" && !("and_pattern" in sent[0][1]) && !("not_pattern" in sent[0][1]) && !("sign" in sent[0][1]), "add_rule ohne Zusatz: nur Standardbereich: " + JSON.stringify(sent[0][1]));
  sent.length = 0;
  await f.onSubmit({ pattern: "aldi", and_pattern: " | ", not_pattern: "|", category: "c_food", sign: "" });
  must(!("and_pattern" in sent[0][1]) && !("not_pattern" in sent[0][1]), "nur | als Zusatz zählt nicht");
  let err = ""; try { await f.onSubmit({ pattern: "|", category: "c_food" }); } catch (e) { err = e.message; }
  must(err.includes("Suchtext"), "Leerer Suchtext abgelehnt");
}
{
  const [rid1, rid2] = Object.keys(data.rules);
  sent.length = 0; el.do_rule_edit(rid1); let f = forms.pop();
  must(f.fields[1].v === "both" && f.fields[2].v === "" && f.fields[4].v === "" && f.fields[6].v === "out", "Altregel im Formular: Standardwerte, Richtung Ausgaben");
  await f.onSubmit({ pattern: "aldi", category: "c_food", sign: "out" });
  const d = sent[0][1]; must(sent[0][0] === "update_rule" && d.pattern_in === "both" && d.and_pattern === null && d.not_pattern === null && d.sign === "out", "update_rule Altregel unverändert im Verhalten: " + JSON.stringify(d));
  sent.length = 0; el.do_rule_edit(rid2); f = forms.pop();
  must(f.fields[0].v === "paypal" && f.fields[1].v === "counterparty" && f.fields[2].v === "tierbedarf|futter" && f.fields[3].v === "purpose" && f.fields[4].v === "retoure" && f.fields[5].v === "both", "Regel 2 im Formular vorbelegt");
  await f.onSubmit({ pattern: "paypal", pattern_in: "counterparty", and_pattern: "", and_in: "purpose", not_pattern: "", not_in: "both", category: "c_food", sign: "out" });
  must(sent[0][1].and_pattern === null && sent[0][1].not_pattern === null, "Zusatz und Ausschluss lassen sich entfernen");
}
// Regel aus Umsatz: Standardbereich, Richtung aus dem Betrag
{
  const bid = Object.keys(data.bookings).find((k) => data.bookings[k].counterparty);
  el.do_booking_rule(bid); const f = forms.pop();
  must(f.fields[1].v === "both" && (f.fields[6].v === "out" || f.fields[6].v === "in"), "Regel aus Umsatz: beides, Richtung aus dem Betrag");
}
el.openForm = keepForm; el.call = keepCall;
if (bad) { console.log(bad + " Fehler"); process.exit(1); }
console.log("PHASE3-RAUCHTEST OK");
