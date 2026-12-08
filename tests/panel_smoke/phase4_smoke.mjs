// Rauchtest für Phase 4 von v0.19.0 (T-119 Monatsstatus, T-115/T-116 Steuerjahr) mit DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/phase4_smoke.mjs <panel.js> <daten.json>  (daneben liegt <daten.json>.tax.json aus make_data.py)
import fs from "node:fs";
import vm from "node:vm";

const [, , panelPath, dataPath] = process.argv;
const data = JSON.parse(fs.readFileSync(dataPath, "utf-8"));
const taxRep = JSON.parse(fs.readFileSync(dataPath + ".tax.json", "utf-8"));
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
  Blob: class { constructor(p, o) { this.p = p; this.o = o; } }, Uint8Array, atob: (s) => Buffer.from(s, "base64").toString("binary"),
  confirm: () => true, FormData: class { constructor() { this.parts = []; } append(k, v, n) { this.parts.push([k, v, n]); } },
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(panelPath, "utf-8"), ctx);
if (!Cls) throw new Error("Panel nicht registriert");

let bad = 0;
const must = (c, m) => { if (!c) { bad++; console.log("FEHLER:", m); } };
const calls = [];
const el = new Cls();
el._hass = { callWS: async (m) => { calls.push(m); if (m.type === "finanzcheck/data") return data; if (m.service === "get_tax_report") return { response: taxRep };
  if (m.service === "export_tax_year") return { response: m.data.format === "pdf" ? { rows: 3, filename: "x.pdf", pdf: Buffer.from("%PDF-1.4 test").toString("base64") } : { rows: 3, filename: "x.csv", csv: "a;b" } }; return {}; } };
await el.load();
const cellsOf = (h) => [...h.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((m) => m[1]);

// ---- T-119 Monatsstatus: alle sechs Zustände mit Farbe UND Text/Symbol, Summenaufteilung, Filter
{
  const real = data.month_status;
  must(real && Object.keys(real.rows).length === data.month_summary.items.length, "Daten: Status je Posten im Panel-Datensatz");
  el._tab = "month"; el.render();
  let h = shadow.innerHTML;
  must(h.includes("<th") && h.includes("Status") && h.includes("Nur offene anzeigen"), "Monat: Statusspalte und Filter");
  must(/st st-auto"><span aria-hidden="true">⟳<\/span> Automatisch/.test(h), "Monat: automatischer Posten gekennzeichnet");
  must(/st st-booked"><span aria-hidden="true">✓<\/span> Gebucht/.test(h), "Monat: gebuchter Posten mit Haken");
  const ths = [...h.matchAll(/<th class="([^"]*)"[^>]*>([^<]*)/g)].map((m) => m[2]);
  must(ths.includes("Davon gebucht") && ths.includes("Noch erwartet") && ths.includes("Überfällig"), "Monat: Summentabelle mit Aufteilung " + ths.join("|"));
  // synthetische Mischung aller Zustände
  const mk = (id, status, extra = {}) => ({ id, name: id, category: Object.keys(data.categories)[0], direction: "expense", due_day: 5, plan: 100, actual: null, actual_auto: false, actual_source: null, ...extra });
  const items = [mk("a", "booked", { actual: 100, actual_source: "bank" }), mk("b", "partial", { actual: 60, actual_source: "manual" }), mk("c", "expected"), mk("d", "overdue"), mk("e", "auto", { actual: 100, actual_auto: true, actual_source: "auto" }), mk("f", "missed")];
  const stat = { a: { status: "booked", rest: 0, days: 0, open: false }, b: { status: "partial", rest: 40, days: 3, open_kind: "overdue", open: true }, c: { status: "expected", rest: 100, days: 0, open: true },
    d: { status: "overdue", rest: 100, days: 12, open: true }, e: { status: "auto", rest: 0, days: 0, open: false }, f: { status: "missed", rest: 100, days: 0, open: true } };
  el._data.month_summary = { month: "2026-11", totals: { expense: { plan: 600, actual: 260 } }, items };
  el._data.month_status = { month: "2026-11", rows: stat, counts: { booked: 1, partial: 1, expected: 1, overdue: 1, auto: 1, missed: 1 }, totals: { expense: { booked: 160, auto: 100, expected: 100, overdue: 140, missed: 100 } } };
  el.render(); h = shadow.innerHTML;
  for (const [k, txt] of [["booked", "Gebucht"], ["partial", "Teilweise, Rest 40,00"], ["expected", "Erwartet"], ["overdue", "Überfällig seit 12 Tagen"], ["auto", "Automatisch"], ["missed", "Nicht gebucht"]])
    must(new RegExp(`st st-${k}"><span aria-hidden="true">[^<]+</span> ${txt}`).test(h), "Status " + k + " mit Symbol und Text: " + txt);
  must(h.includes('<i class="exp">') && (h.match(/<i class="exp">/g) || []).length === 2, "Plan kursiv bei Erwartet und Nicht gebucht");
  must(h.includes("überfällig seit 3 Tagen"), "Teilweise und überfällig: Hinweis");
  must(h.includes("Nicht gebucht</th>"), "Spalte Nicht gebucht nur bei vergangenen offenen Posten");
  const sumRow = cellsOf(h.slice(0, h.indexOf('class="stlegend"'))).map((c) => c.replace(/<[^>]*>/g, "").replace(/\s+/g, " ").trim());
  must(sumRow.length >= 8 && /160/.test(sumRow[3]) && /100/.test(sumRow[4]) && /100/.test(sumRow[5]) && /140/.test(sumRow[6]) && /100/.test(sumRow[7]), "Summenaufteilung: " + sumRow.join("|"));
  must(h.includes("stlegend") && (h.match(/class="st st-/g) || []).length >= 12, "Legende mit Zählern");
  const rowsBefore = (h.match(/data-act="actual"/g) || []).length;
  el._onChange({ target: { dataset: { act: "month-open" }, checked: true } });
  h = shadow.innerHTML;
  must(rowsBefore === 6 && (h.match(/data-act="actual"/g) || []).length === 4, "Nur offene anzeigen blendet gebuchte und automatische aus");
  must(h.includes("2 gebuchte oder automatische Posten ausgeblendet") && /name="?|checked/.test(h), "Hinweis auf ausgeblendete Posten");
  el._onChange({ target: { dataset: { act: "month-open" }, checked: false } }); el._data.month_status = real; el._data.month_summary = data.month_summary;
  // Farbe nicht allein: CSS hat Rahmen und Hintergrund aus derselben Farbe, Text bleibt Textfarbe (hell/dunkel lesbar)
  must(/\.st\{[^}]*border:1px solid var\(--stc\)[^}]*color:var\(--primary-text-color\)/.test(shadow.innerHTML), "CSS: Textfarbe des Themas, Farbe nur Rahmen/Hintergrund");
}

// ---- T-115 Steuerjahr: Reiter, Summen, Hinweise, Export, Formulare
{
  calls.length = 0; el._taxYear = 2026; el._tab = "tax"; el._tax = null;
  await el.taxFetch(); el.render();
  let h = shadow.innerHTML;
  must(calls.some((c) => c.service === "get_tax_report" && c.data.year === 2026), "Steuerjahr: Auswertung abgerufen");
  must(h.includes("Steuerjahr</h2>") || h.includes("<h2>Steuerjahr"), "Steuerjahr: Überschrift");
  const total = h.match(/<tr class="sum"[^>]*>([\s\S]*?)<\/tr>/);
  must(total && total[1].includes("Gesamt") && total[1].includes(String(taxRep.count)), "Steuerjahr: Summenzeile");
  must(taxRep.types.every((g) => h.includes(`<h3>${g.name}</h3>`)), "Steuerjahr: je Steuerart ein Abschnitt");
  must(h.includes("Spendenverein Muster") && h.includes("Steuerberatung Muster GmbH"), "Steuerjahr: Hinweise (Vorjahr ohne Zahlung, Kandidat)");
  must(h.includes("Beleg im Ordner Steuer 2026"), "Steuerjahr: Beleghinweis in der Auswertung");
  must(/50 %/.test(h) && h.includes("Absetzbar"), "Steuerjahr: Anteil und absetzbarer Betrag");
  must(h.includes("Als PDF exportieren") && h.includes("Als CSV exportieren") && h.includes("Steuerarten …") && h.includes("Zuordnungen …"), "Steuerjahr: Knöpfe");
  el._tab = "bookings"; el._bfilter = "all"; el._month = "2026-11"; el.render(); h = shadow.innerHTML;
  must(h.includes("Steuer: Spenden") && h.includes("Steuer: Kranken- und Pflegeversicherung"), "Umsätze: Chip mit Steuerart (Einzelmarkierung und Zuordnung)");
  must(h.includes("Steuer: Werbungskosten und Arbeitsmittel 50 %"), "Umsätze: Chip mit Anteil");
  must(!h.includes("steuerrelevant</span>"), "Umsätze: altes Kennzeichen entfällt");
}
{
  // Export: PDF und CSV
  calls.length = 0;
  const made = []; const keepA = ctx.document.createElement;
  ctx.document.createElement = (tag) => { const o = keepA(tag); if (tag === "a") { Object.defineProperty(o, "download", { set(v) { made.push(v); }, get() { return ""; } }); } return o; };
  await el.do_tax_export("pdf"); await el.do_tax_export("csv");
  ctx.document.createElement = keepA;
  must(calls[0].data.format === "pdf" && calls[0].data.year === 2026 && calls[1].data.format === "csv", "Export: Aufrufe mit Format");
  must(made.join() === "x.pdf,x.csv", "Export: beide Dateien angeboten " + made.join());
}
{
  const forms = [], sent = [];
  const keepForm = el.openForm, keepCall = el.call;
  el.openForm = (o) => forms.push(o); el.call = async (s, d) => { sent.push([s, d]); return {}; };
  const bid = Object.keys(data.bookings).find((k) => data.bookings[k].tax_type === "donation");
  el.do_booking_tax(bid); let f = forms.pop();
  must(f.fields.map((x) => x.n).join() === "sel,share,note" && f.fields[0].v === "t:donation" && f.fields[2].v === "Beleg im Ordner Steuer 2026", "Formular: Felder und Vorbelegung");
  must(f.fields[0].o.length === 2 + data.tax.types.length && f.fields[0].o[0][0] === "auto" && f.fields[0].o[1][0] === "off", "Formular: Automatisch, Keine, alle Steuerarten");
  await f.onSubmit({ sel: "t:health", share: "30", note: "Ordner 1" });
  must(sent[0][0] === "set_booking_tax" && JSON.stringify(sent[0][1]) === JSON.stringify({ id: bid, mode: "type", type: "health", share: 30, note: "Ordner 1" }), "Formular: Aufruf Einzelmarkierung " + JSON.stringify(sent[0]));
  sent.length = 0; await f.onSubmit({ sel: "off", share: "", note: "" });
  must(JSON.stringify(sent[0][1]) === JSON.stringify({ id: bid, mode: "off", share: null, note: "" }), "Formular: keine Steuerart, Anteil leer = null " + JSON.stringify(sent[0][1]));
  sent.length = 0; await f.onSubmit({ sel: "auto", share: "", note: "" });
  must(sent[0][1].mode === "auto", "Formular: zurück zur Zuordnung");
  // Kandidat markieren
  sent.length = 0; el.do_tax_mark("b1", { dataset: { type: "advice" } });
  must(sent[0][0] === "set_booking_tax" && sent[0][1].type === "advice" && sent[0][1].mode === "type", "Kandidat markieren");
  // Steuerarten
  sent.length = 0; el.do_tax_type_new(); f = forms.pop(); await f.onSubmit({ name: "Eigene Art" });
  must(sent[0][0] === "save_tax_type" && sent[0][1].name === "Eigene Art" && !("id" in sent[0][1]), "Steuerart anlegen");
  sent.length = 0; el.do_tax_type_edit("health"); f = forms.pop(); await f.onSubmit({ name: "KV" });
  must(sent[0][1].id === "health" && sent[0][1].name === "KV", "Steuerart umbenennen");
  sent.length = 0; await el.do_tax_type_del("church");
  must(sent[0][0] === "delete_tax_type" && sent[0][1].id === "church", "Steuerart löschen");
  // Zuordnung
  sent.length = 0; el.do_tax_link_new(); f = forms.pop();
  must(f.fields.map((x) => x.n).join() === "kind,item,category,type,share" && f.fields[3].v === "" && f.fields[4].v === 100, "Zuordnung neu: Felder, Anteil 100");
  await f.onSubmit({ kind: "item", item: "i_barm", category: "", type: "health", share: "50" });
  must(JSON.stringify(sent[0]) === JSON.stringify(["set_tax_link", { kind: "item", target: "i_barm", type: "health", share: 50 }]), "Zuordnung Posten " + JSON.stringify(sent[0]));
  sent.length = 0; await f.onSubmit({ kind: "category", item: "", category: "c_food", type: "donation", share: "" });
  must(sent[0][1].kind === "category" && sent[0][1].target === "c_food" && sent[0][1].share === 100, "Zuordnung Kategorie, Anteil leer = 100");
  let err = ""; try { await f.onSubmit({ kind: "item", item: "", category: "", type: "health", share: "100" }); } catch (e) { err = e.message; }
  must(err.includes("Posten"), "Zuordnung ohne Ziel abgelehnt");
  sent.length = 0; el.do_tax_link_edit("item:i_barm"); f = forms.pop();
  must(f.fields.map((x) => x.n).join() === "type,share" && f.fields[0].v === "health" && f.fields[1].v === 100, "Zuordnung ändern: Steuerart und Anteil vorbelegt");
  await f.onSubmit({ type: "work", share: "25" });
  must(JSON.stringify(sent[0][1]) === JSON.stringify({ kind: "item", target: "i_barm", type: "work", share: 25 }), "Zuordnung ändern: Aufruf");
  sent.length = 0; await el.do_tax_link_del("category:c_sonst");
  must(sent[0][1].kind === "category" && sent[0][1].type === "" , "Zuordnung entfernen");
  // Dialoge
  el.do_tax_types(); el.do_tax_links();
  el.openForm = keepForm; el.call = keepCall;
  // Jahresanalyse verweist auf das Steuerjahr
  calls.length = 0; el.do_year_tax("2025");
  must(el._tab === "tax" && el._taxYear === 2025, "Jahresanalyse: Steuerjahr öffnen");
}
if (bad) { console.log(bad + " Fehler"); process.exit(1); }
console.log("PHASE4-RAUCHTEST OK");
