// Rauchtest für Phase 6a (T-129 Posten zweigeteilt, T-125 Regeln verständlich) mit DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/phase6a_smoke.mjs <panel.js> <daten.json>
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

// ---- T-129: Posten zweigeteilt (erfundene Posten)
data.categories.c_empty = { name: "Leere Kategorie", direction: "expense" };
data.categories.c_old = { name: "Altlasten", direction: "expense" };
const mk = (name, cat, extra = {}, more = {}) => ({ name, category: cat, direction: "expense", rhythm: { every: 1 }, start: "2026-01", due_day: 3, extra, amounts: [{ from: "2026-01", amount: 12.5 }], archived: false, ...more });
Object.assign(data.items, {
  t_mit: mk("Tarif Mit Umsatz", "c_vers", { Wer: "Anna" }),
  t_ohne: mk("Tarif Ohne Umsatz", "c_vers", { Vertragsnummer: "VN-4711" }),
  t_alt: mk("Altvertrag Zeitung", "c_old"),
  t_arch: mk("Archivierter Posten", "c_old", {}, { archived: true }),
  t_arch_mit: mk("Archivierter mit Umsatz", "c_old", {}, { archived: true }),
});
data.items_active = ["i_geh", "t_mit", "t_arch_mit"];
const h2s = (h) => [...h.matchAll(/<h2[^>]*>([\s\S]*?)<\/h2>/g)].map((m) => m[1].replace(/<[^>]*>/g, "").trim());
const tableOf = (h, name) => { const i = h.indexOf("<h2>" + name); return i < 0 ? "" : h.slice(i, h.indexOf("</table>", i)); };
el._tab = "items"; el.render();
{
  const h = shadow.innerHTML;
  must(/Mit Zuordnung \(\d+\)/.test(h), "Überschrift oben mit Anzahl");
  const iTop = h.indexOf("Mit Zuordnung"), iLow = h.indexOf('class="ilow"');
  must(iTop > -1 && iLow > iTop, "Abschnitte in Reihenfolge");
  const top = h.slice(iTop, iLow), low = h.slice(iLow);
  must(top.includes("Tarif Mit Umsatz") && top.includes("Gehalt Anna"), "oben: Posten mit Umsatz und Ist automatisch");
  must(!top.includes("Tarif Ohne Umsatz") && !top.includes("Barmenia Zahn"), "oben: nichts ohne Zuordnung");
  must(!low.includes("Tarif Ohne Umsatz") && !low.includes("Tarif Mit Umsatz"), "unten: eingeklappt, keine Zeilen");
  must(/Noch ohne Umsätze \(\d+\)/.test(low) && low.includes("▸"), "unten: Anzahl und Pfeil zu");
  const n = Number(/Noch ohne Umsätze \((\d+)\)/.exec(low)[1]);
  const expectLow = Object.entries(data.items).filter(([id, it]) => !it.archived && !data.items_active.includes(id)).length;
  must(n === expectLow, `Anzahl unten ${n} = ${expectLow}`);
  must(!top.includes("Archivierter"), "Archivierte ohne Haken verborgen");
  must(!top.includes("Leere Kategorie") && !h.includes("Leere Kategorie"), "leere Kategorie bei zugeklapptem Abschnitt nicht sichtbar");
}
el.do_items_low();
{
  const h = shadow.innerHTML, low = h.slice(h.indexOf('class="ilow"'));
  must(low.includes("▾") && low.includes("Tarif Ohne Umsatz") && low.includes("Altvertrag Zeitung") && low.includes("Barmenia Zahn"), "aufgeklappt: Zeilen mit gleichen Knöpfen");
  must(low.includes("Leere Kategorie"), "leere Kategorie unten sichtbar");
  must(/data-act="item-edit"[^>]*data-id="t_ohne"/.test(low) && low.includes('data-act="item-amount"') && low.includes('data-act="item-arch"'), "Knöpfe auch im unteren Abschnitt");
  must(!low.includes("Tarif Mit Umsatz"), "Posten mit Umsatz nicht unten");
}
// Zustand wird je Sitzung gemerkt: Reiterwechsel und zurück
el._tab = "month"; el.render(); el._tab = "items"; el.render();
must(shadow.innerHTML.includes("▾"), "Zustand aufgeklappt bleibt beim Reiterwechsel");
el.do_items_low(); must(shadow.innerHTML.includes("▸"), "wieder zuklappen");
// Archivierte: nur mit Haken, ebenfalls zweigeteilt
el._showArchived = true; el.render();
{
  const h = shadow.innerHTML, iLow = h.indexOf('class="ilow"'), top = h.slice(0, iLow);
  must(top.includes("Archivierter mit Umsatz") && !top.includes("Archivierter Posten"), "Archivierte: mit Umsatz oben");
  el.do_items_low(); const low = shadow.innerHTML.slice(shadow.innerHTML.indexOf('class="ilow"'));
  must(low.includes("Archivierter Posten"), "Archivierte: ohne Umsatz unten"); el.do_items_low();
}
el._showArchived = false;
// Suche über beide Abschnitte, Treffer unten klappt auf
el._onChange({ target: { dataset: { act: "items-q" }, value: "ohne umsatz", tagName: "INPUT" } });
{
  const h = shadow.innerHTML;
  must(h.includes("Tarif Ohne Umsatz") && !h.includes("Altvertrag Zeitung") && h.includes("▾"), "Suche: Treffer unten, Abschnitt klappt auf");
  must(/Noch ohne Umsätze \(1\)/.test(h), "Suche: Anzahl zählt Treffer");
  must(h.includes("Tarif Mit Umsatz") === false, "Suche: oben kein Treffer");
}
el._onChange({ target: { dataset: { act: "items-q" }, value: "ANNA", tagName: "INPUT" } });
must(shadow.innerHTML.includes("Tarif Mit Umsatz"), "Suche: Feld Wer, groß/klein egal, oben");
el._onChange({ target: { dataset: { act: "items-q" }, value: "vn-4711", tagName: "INPUT" } });
must(shadow.innerHTML.includes("Tarif Ohne Umsatz"), "Suche: Vertragsnummer");
el._onChange({ target: { dataset: { act: "items-q" }, value: "altlasten", tagName: "INPUT" } });
must(shadow.innerHTML.includes("Altvertrag Zeitung"), "Suche: Kategoriename trifft alle Posten");
el._onChange({ target: { dataset: { act: "items-q" }, value: "gibtesnicht", tagName: "INPUT" } });
must(shadow.innerHTML.includes("Kein Treffer"), "Suche ohne Treffer: Hinweis");
el._onChange({ target: { dataset: { act: "items-q" }, value: "", tagName: "INPUT" } });
must(shadow.innerHTML.includes("▸"), "Suche leer: Abschnitt wieder zu");
// Englisch
{
  const en = vm.runInContext("LANG = 'en'; 0", ctx); el.render();
  const h = shadow.innerHTML;
  must(h.includes("With assignments (") && h.includes("Still without transactions ("), "EN: Überschriften: " + h2s(h).join("|"));
  vm.runInContext("LANG = 'de'", ctx);
}

// ======================= T-125: Regeln verständlich machen =======================
const run = (code) => vm.runInContext(code, ctx);
const calls = [];
const wsAnswers = {};
el._hass = { callWS: async (m) => { if (m.type === "finanzcheck/data") return data; calls.push(m); const a = wsAnswers[m.service]; if (a instanceof Error) throw a; return a !== undefined ? { response: typeof a === "function" ? a(m.data) : a } : {}; } };
await el.load();
const sent125 = () => calls.filter((c) => c.service);
const cat = (id) => data.categories[id].name;

// ---- Klartext je Regelart (DE)
const S = (r, c = "", i = "") => run(`ruleSentence(${JSON.stringify(r)}, ${JSON.stringify(c)}, ${JSON.stringify(i)})`);
must(S({ pattern: "edeka", sign: "out" }, "Lebensmittel") === "Gilt für Ausgaben, wenn der Text aus Gegenseite und Verwendungszweck „edeka“ enthält. Ergebnis: Kategorie Lebensmittel.", "Klartext einfach: " + S({ pattern: "edeka", sign: "out" }, "Lebensmittel"));
must(S({ pattern: "edeka|rewe", pattern_in: "counterparty", sign: "in" }, "A") === "Gilt für Einnahmen, wenn die Gegenseite „edeka“ oder „rewe“ enthält. Ergebnis: Kategorie A.", "Klartext ODER, nur Gegenseite, Einnahmen");
must(S({ pattern: "paypal", pattern_in: "counterparty", and_pattern: "fressnapf", and_in: "purpose" }, "Haustier") === "Gilt für Ausgaben und Einnahmen, wenn die Gegenseite „paypal“ enthält und der Verwendungszweck „fressnapf“ enthält. Ergebnis: Kategorie Haustier.", "Klartext UND: " + S({ pattern: "paypal", pattern_in: "counterparty", and_pattern: "fressnapf", and_in: "purpose" }, "Haustier"));
must(S({ pattern: "edeka", not_pattern: "tankstelle", not_in: "purpose", sign: "out" }, "X") === "Gilt für Ausgaben, wenn der Text aus Gegenseite und Verwendungszweck „edeka“ enthält und der Verwendungszweck nicht „tankstelle“ enthält. Ergebnis: Kategorie X.", "Klartext Ausschluss (Beispiel aus T-125)");
must(S({ pattern: "a", and_pattern: "b", and_in: "counterparty", not_pattern: "c|d", not_in: "purpose", fallback: true }, "K", "Posten P") === "Gilt für Ausgaben und Einnahmen, wenn der Text aus Gegenseite und Verwendungszweck „a“ enthält und die Gegenseite „b“ enthält und der Verwendungszweck nicht „c“ oder „d“ enthält. Ergebnis: Kategorie K, Fixposten Posten P. Nur wenn kein Fixposten passt.", "Klartext alles zusammen: " + S({ pattern: "a", and_pattern: "b", and_in: "counterparty", not_pattern: "c|d", not_in: "purpose", fallback: true }, "K", "Posten P"));
must(S({ pattern: "x" }, "", "") .endsWith("Ergebnis: keine Zuordnung."), "Klartext ohne Ergebnis");
must(S({ pattern: "x", pattern_in: "unbekannt" }, "K").includes("der Text aus Gegenseite und Verwendungszweck"), "unbekannter Bereich = beides");
must(S({ pattern: "<b>x</b>" }, "K").includes("<b>x</b>"), "Rohtext im Satz (Maskierung erst beim Einsetzen)");
must(run("ruleSentenceHtml({ pattern: '<b>x</b>' }, 'K', '')").includes("&lt;b&gt;x&lt;/b&gt;"), "Satz wird maskiert");

// ---- Regeltabelle: Klartext, Kennzeichnung "greift nie" / "kein Treffer", Reihenfolgehinweis
wsAnswers.get_rule_overview = { rules: { r1: { hits: 3, wins: 3, by: null, status: "ok" }, r2: { hits: 2, wins: 0, by: { id: "r1", nr: 1, pattern: "aldi", count: 2 }, status: "never" } } };
calls.length = 0;
el._rulesInfo = null; el._tab = "tools"; el.render();
await new Promise((r) => setTimeout(r, 20));
{
  const h = shadow.innerHTML;
  must(sent125().some((c) => c.service === "get_rule_overview"), "Regelübersicht wird geholt");
  must(h.includes("In Worten") && h.includes("Gilt für Ausgaben, wenn der Text aus Gegenseite und Verwendungszweck „aldi“ enthält."), "Klartext in der Regeltabelle");
  must(h.includes("greift nie") && h.includes("verdeckt von Regel Nr. 1 („aldi“)"), "Regel 2 als „greift nie“ gekennzeichnet, mit Nennung der verdeckenden Regel");
  must((h.match(/greift nie/g) || []).length >= 2, "Hinweistext nennt „greift nie“");
  must(h.includes("neue Regeln stehen ganz unten") && h.includes("Warum?"), "Hinweis zur Reihenfolge und zu Warum?");
  const n0 = calls.length; el.render(); await new Promise((r) => setTimeout(r, 5));
  must(calls.length === n0, "keine erneute Abfrage ohne neue Daten (kein Schleifenaufruf)");
}
wsAnswers.get_rule_overview = { rules: { r1: { hits: 0, wins: 0, by: null, status: "nohit" } } };
el._rulesInfo = null; el.render(); await new Promise((r) => setTimeout(r, 20));
must(shadow.innerHTML.includes("kein Treffer"), "Regel ohne Treffer gekennzeichnet");
wsAnswers.get_rule_overview = new Error("kaputt");
el._rulesInfo = null; el.render(); await new Promise((r) => setTimeout(r, 20));
must(shadow.innerHTML.includes("In Worten") && !shadow.innerHTML.includes("greift nie</span>"), "Fehler der Übersicht stört die Tabelle nicht");
wsAnswers.get_rule_overview = { rules: {} };

// ---- Formular: Vorschau und breites Fenster
{
  const forms125 = [];
  const keep = el.openForm; el.openForm = (o) => forms125.push(o);
  el.do_rule_new(); const f = forms125.pop();
  must(typeof f.preview === "function" && f.wide === true, "Regelformular hat Vorschau und ist breit");
  el.do_rule_edit("r2"); const g = forms125.pop();
  calls.length = 0; wsAnswers.preview_rule = { total: 0, empty: false, examples: [], shadow_by: [] };
  await g.preview({ pattern: "paypal", pattern_in: "counterparty", and_pattern: "tierbedarf", and_in: "purpose", not_pattern: "", not_in: "both", sign: "out", category: "c_food", item: "" });
  const c = sent125().find((x) => x.service === "preview_rule");
  must(c && c.data.id === "r2" && c.data.pattern === "paypal" && c.data.and_pattern === "tierbedarf" && c.data.and_in === "purpose" && !("not_pattern" in c.data) && c.data.sign === "out" && c.data.category === "c_food" && c.data.limit === 8, "preview_rule bekommt Entwurf und Regel-ID: " + JSON.stringify(c && c.data));
  await f.preview({ pattern: "x", pattern_in: "both", sign: "", category: "", item: "" });
  const c2 = sent125().filter((x) => x.service === "preview_rule").pop();
  must(!("id" in c2.data) && !("sign" in c2.data) && !("category" in c2.data), "neue Regel: ohne ID, Richtung und Kategorie");
  el.openForm = keep;
}
const PV = async (v, rid, resp) => { wsAnswers.preview_rule = resp; return await el.rulePreviewHtml({ pattern: "edeka", pattern_in: "both", sign: "out", category: "c_food", item: "", ...v }, rid); };
{
  let h = await PV({ pattern: "" }, null, {});
  must(h.includes("So liest sich die Regel") && h.includes("Gib einen Suchtext ein"), "ohne Suchtext: nur Satz und Hinweis");
  const ex = (state, extra = {}) => ({ id: "x", date: "2026-11-05", counterparty: "ALDI SE U. CO. KG", amount: -52.3, purpose: "", state, by: null, other: false, now: { category: "c_food", item: null, rule: "Standard Lebensmittel", locked: false }, ...extra });
  h = await PV({}, null, { total: 12, changes: 5, same: 3, locked: 1, shadowed: 3, applies: 8, other: 0, released: 0, examples: [ex("change"), ex("same"), ex("locked", { now: { category: "c_vers", item: null, rule: "", locked: true } }), ex("shadowed", { by: { id: "r1", nr: 1, pattern: "aldi" } })], truncated: true, limit: 4, shadow_by: [], never: false, no_hit: false, warn_many: false, warn_broad: false, all: 100 });
  must(h.includes("Diese Regel würde 12 Umsätze treffen:"), "Kopfzeile mit Anzahl");
  must(h.includes("5 würden bei „Regeln neu anwenden“ neu zugeordnet") && h.includes("3 sind schon so zugeordnet") && h.includes("1 von Hand gesetzt (bleiben unverändert)") && h.includes("3 von einer früheren Regel oder einem Fixposten abgedeckt"), "Aufschlüsselung");
  must(h.includes("wird neu zugeordnet") && h.includes("schon so zugeordnet") && h.includes("von Hand gesetzt, bleibt") && h.includes("verdeckt von Regel Nr. 1 („aldi“)"), "Wirkung je Beispiel");
  must(h.includes("von Hand: Versicherungen") && h.includes("Lebensmittel"), "bisherige Zuordnung je Beispiel");
  must(h.includes("Gezeigt werden die 4 neuesten von 12 Treffern."), "Hinweis auf begrenzte Beispiele");
  must(!h.includes("rwarn"), "keine Warnung ohne Anlass");
  h = await PV({}, null, { total: 1, changes: 1, same: 0, locked: 0, shadowed: 0, applies: 1, other: 0, released: 0, examples: [ex("change")], truncated: false, shadow_by: [], never: false, no_hit: false, warn_many: false, warn_broad: false, all: 100 });
  must(h.includes("Diese Regel würde 1 Umsatz treffen:") && !h.includes("Gezeigt werden"), "ein Treffer");
  h = await PV({}, null, { total: 0, changes: 0, same: 0, locked: 0, shadowed: 0, applies: 0, other: 0, released: 0, examples: [], shadow_by: [], never: false, no_hit: true, warn_many: false, warn_broad: false, all: 100 });
  must(h.includes("trifft bisher keinen vorhandenen Umsatz") && !h.includes("<table"), "kein Treffer");
  h = await PV({}, null, { total: 9, changes: 7, same: 0, locked: 2, shadowed: 0, applies: 7, other: 8, released: 0, examples: [], shadow_by: [], never: false, no_hit: false, warn_many: true, warn_broad: false, all: 100 });
  must(h.includes("rwarn") && h.includes("Achtung: 8 Treffer sind bisher von Hand oder durch eine andere Regel oder einen Fixposten anders zugeordnet."), "Warnung: viele anders zugeordnet");
  h = await PV({}, null, { total: 250, changes: 250, same: 0, locked: 0, shadowed: 0, applies: 250, other: 0, released: 0, examples: [], shadow_by: [], never: false, no_hit: false, warn_many: false, warn_broad: true, all: 400 });
  must(h.includes("Die Regel trifft sehr viele Umsätze (250 von 400)"), "Warnung: sehr breit");
  h = await PV({}, null, { total: 4, changes: 0, same: 0, locked: 0, shadowed: 4, applies: 0, other: 0, released: 0, examples: [ex("shadowed", { by: { id: "r1", nr: 3, pattern: "edeka|rewe" } })], shadow_by: [{ id: "r1", nr: 3, pattern: "edeka|rewe", count: 4 }], never: true, no_hit: false, warn_many: false, warn_broad: false, all: 10 });
  must(h.includes("Diese Regel würde nie greifen") && h.includes("Regel Nr. 3 („edeka“ „rewe“)") && h.includes("rückst du sie nach oben"), "Warnung: Regel wird nie erreicht, mit Nennung: " + h.slice(h.indexOf("rwarn"), h.indexOf("rwarn") + 300));
  h = await PV({}, null, { total: 4, changes: 0, same: 0, locked: 0, shadowed: 4, applies: 0, other: 0, released: 0, examples: [], shadow_by: [{ item: "i_barm", name: "Barmenia Zahn", count: 4 }], never: true, no_hit: false, warn_many: false, warn_broad: false, all: 10 });
  must(h.includes("Fixposten Barmenia Zahn"), "nie erreicht wegen Fixposten");
  h = await PV({}, "r2", { total: 3, changes: 1, same: 0, locked: 0, shadowed: 0, applies: 1, other: 0, released: 2, examples: [], shadow_by: [], never: false, no_hit: false, warn_many: false, warn_broad: false, all: 10 });
  must(h.includes("2 Umsätze, die bisher durch diese Regel zugeordnet sind"), "Bearbeiten: freiwerdende Umsätze");
  h = await PV({}, null, new Error("weg"));
  must(h.includes("konnte nicht berechnet werden"), "Fehler bei der Vorschau");
}

// ---- Erklärung am Umsatz
{
  el._month = "2026-11"; el._tab = "bookings"; el.render();
  const h = shadow.innerHTML;
  must(h.includes('data-act="booking-why"'), "Herkunft hat „Warum?“");
  const infos = [], keepInfo = el.showInfo;
  el.showInfo = (title, html, right, cls) => infos.push({ title, html, right, cls });
  const why = async (resp, id = "bk1") => { wsAnswers.explain_booking = resp; infos.length = 0; await el.do_booking_why(id); return infos[0]; };
  const rule = { id: "r2", nr: 2, pattern: "paypal", pattern_in: "counterparty", and_pattern: "tierbedarf|futter", and_in: "purpose", not_pattern: "retoure", not_in: "both", sign: "out", category: "c_food", item: null, fallback: false };
  let w = await why({ locked: false, source: "rule", rule, matched: { main: [{ term: "paypal", in: ["counterparty"] }], and: [{ term: "futter", in: ["purpose"] }] }, matches_stored: true });
  must(w && w.title === "Warum diese Zuordnung?", "Fenster Warum");
  must(w.html.includes("Zugeordnet durch deine Regel Nr. 2:") && w.html.includes("Gilt für Ausgaben, wenn die Gegenseite „paypal“ enthält und der Verwendungszweck „tierbedarf“ oder „futter“ enthält und der Text aus Gegenseite und Verwendungszweck nicht „retoure“ enthält. Ergebnis: Kategorie Lebensmittel."), "Erklärung: Regel mit Klartext");
  must(w.html.includes("Getroffener Text: „paypal“ in der Gegenseite") && w.html.includes("Zusätzlich (UND) gefunden: „futter“ im Verwendungszweck"), "Erklärung: getroffener Text");
  must(w.right.includes('data-act="rule-goto"') && w.right.includes('data-id="r2"') && w.right.includes("rule-edit-close"), "Knöpfe: Zur Regel, Regel bearbeiten");
  must(!w.html.includes("weicht von dieser Rechnung ab"), "stimmt mit gespeicherter Zuordnung überein");
  w = await why({ locked: true, source: "rule", rule, matched: { main: [{ term: "paypal", in: ["counterparty"] }], and: [] }, matches_stored: false });
  must(w.html.includes("von Hand gesetzt") && w.html.includes("Heute würde deine Regel Nr. 2 greifen:") && !w.html.includes("weicht von dieser Rechnung ab"), "von Hand gesetzt: Regel nur als Hinweis");
  w = await why({ locked: false, source: "rule", rule, matched: { main: [{ term: "paypal", in: ["both"] }], and: [] }, matches_stored: false });
  must(w.html.includes("weicht von dieser Rechnung ab") && w.html.includes("im Text (Gegenseite zusammen mit Verwendungszweck)"), "Abweichung wird gemeldet");
  w = await why({ locked: false, source: "item", item: { id: "i_barm", name: "Barmenia Zahn", how: "contract", value: "000000123p00" }, matches_stored: true });
  must(w.html.includes("Zugeordnet zum Fixposten Barmenia Zahn.") && w.html.includes("Die Vertragsnummer 000000123p00 des Postens steht im Text.") && w.html.includes("Keine deiner Regeln trifft den Umsatz") && !w.right, "Erklärung: Posten über Vertragsnummer");
  w = await why({ locked: false, source: "item", item: { id: "i_x", name: "Wasser Stadtwerke", how: "words", words: ["stadtwerke"], amount: 41, plan: 40, close: true }, matches_stored: true });
  must(w.html.includes("Wörter aus dem Postennamen stehen im Text: stadtwerke.") && w.html.includes("Der Betrag 41,00") && w.html.includes("passt zum Plan (40,00"), "Erklärung: Posten über Wörter und Betrag: " + w.html);
  w = await why({ locked: false, source: "item", item: { id: "i_x", name: "Netflix", how: "name", value: "netflix" }, matches_stored: true });
  must(w.html.includes("Der Name des Postens (netflix) steht im Text."), "Erklärung: Posten über Namen");
  w = await why({ locked: false, source: "default", default: "Lebensmittel", matches_stored: null });
  must(w.html.includes("Eingebaute Standardregel: Lebensmittel."), "Erklärung: Standardregel");
  w = await why({ locked: false, source: "transfer", matches_stored: null });
  must(w.html.includes("eigenen Konto"), "Erklärung: Umbuchung");
  w = await why({ locked: false, source: "none", matches_stored: null });
  must(w.html.includes("Es greift keine Regel"), "Erklärung: keine Regel");
  w = await why({ locked: true, source: "none", matches_stored: null });
  must(w.html.includes("von Hand gesetzt") && !w.html.includes("Es greift keine Regel"), "Erklärung: nur von Hand");
  // Sprung zur Regel und Bearbeiten
  const removed = []; shadow.querySelectorAll = (sel) => (sel === ".overlay" ? [{ remove() { removed.push(1); } }] : []);
  el.do_rule_goto("r2");
  must(el._tab === "tools" && el._hiRule === "r2" && removed.length === 1, "Sprung zur Regel wechselt den Reiter");
  must(/<tr class="hi" data-rule="r2">/.test(shadow.innerHTML), "Regelzeile hervorgehoben");
  const forms2 = []; const k2 = el.openForm; el.openForm = (o) => forms2.push(o);
  el.do_rule_edit_close("r2"); must(forms2.length === 1 && forms2[0].title === "Regel bearbeiten", "Regel bearbeiten aus der Erklärung");
  el.openForm = k2; el.showInfo = keepInfo;
  shadow.querySelectorAll = (sel) => (sel === ".tw" ? tws : sel === ".overlay" ? overlays : []);
}

// ---- Englisch: alle neuen Texte übersetzt (nichts bleibt Deutsch)
{
  ctx.__fcTrack = true;
  run("MISSED.clear(); LANG = 'en'");
  const infos = [], keepInfo = el.showInfo; el.showInfo = (title, html, right, cls) => infos.push({ title, html, right, cls });
  const ex = (state, extra = {}) => ({ id: "x", date: "2026-11-05", counterparty: "ALDI SE U. CO. KG", amount: -52.3, purpose: "", state, by: null, other: false, now: { category: "c_food", item: null, rule: "", locked: false }, ...extra });
  wsAnswers.get_rule_overview = { rules: { r1: { hits: 3, wins: 3, by: null, status: "ok" }, r2: { hits: 2, wins: 0, by: { id: "r1", nr: 1, pattern: "aldi", count: 2 }, status: "never" } } };
  el._rulesInfo = null; el._tab = "tools"; el.render(); await new Promise((r) => setTimeout(r, 20));
  let h = shadow.innerHTML;
  must(h.includes("In words") && h.includes("never applies") && h.includes("covered by rule no. 1 (“aldi”)") && h.includes("Applies to expenses if the text of counterparty and purpose combined contains “aldi”. Result: category Lebensmittel."), "EN Regeltabelle: " + h.slice(h.indexOf("In words"), h.indexOf("In words") + 400));
  h = vm.runInContext("trHtml", ctx)(await PV({}, "r2", { total: 12, changes: 5, same: 3, locked: 1, shadowed: 3, applies: 8, other: 8, released: 2, examples: [ex("change"), ex("same"), ex("locked", { now: { category: "c_vers", item: null, rule: "", locked: true } }), ex("shadowed", { by: { id: "r1", nr: 1, pattern: "aldi" } })], truncated: true, limit: 4, shadow_by: [{ id: "r1", nr: 1, pattern: "aldi", count: 3 }], never: true, no_hit: false, warn_many: true, warn_broad: true, all: 20 }));
  for (const t of ["This rule would hit 12 transactions:", "5 would be reassigned", "Warning: 8 hits", "would never apply", "covered by rule no. 1", "Showing the 4 newest of 12 hits.", "How the rule reads:"]) must(h.includes(t), "EN Trefferliste: fehlt " + t);
  const rule = { id: "r2", nr: 2, pattern: "paypal", pattern_in: "counterparty", and_pattern: "futter", and_in: "purpose", not_pattern: "", not_in: "both", sign: "out", category: "c_food", item: null, fallback: false };
  for (const resp of [{ locked: false, source: "rule", rule, matched: { main: [{ term: "paypal", in: ["counterparty"] }], and: [{ term: "futter", in: ["purpose"] }] }, matches_stored: false },
    { locked: true, source: "item", item: { id: "i", name: "N", how: "words", words: ["a"], amount: 4, plan: null, close: false }, matches_stored: false },
    { locked: false, source: "item", item: { id: "i", name: "N", how: "contract", value: "x" }, matches_stored: true }, { locked: false, source: "default", default: "Lebensmittel" }, { locked: false, source: "transfer" }, { locked: false, source: "none" }]) {
    wsAnswers.explain_booking = resp; infos.length = 0; await el.do_booking_why("bk1");
  }
  wsAnswers.explain_booking = { locked: false, source: "rule", rule, matched: { main: [{ term: "paypal", in: ["counterparty"] }], and: [] }, matches_stored: true };
  infos.length = 0; await el.do_booking_why("bk1");
  const wh = vm.runInContext("trHtml", ctx)(infos[0].html);
  must(wh.includes("Assigned by your rule no. 2:") && wh.includes("Text that matched: “paypal” in the counterparty") && wh.includes("It applies because it comes before"), "EN Erklärung: " + wh);
  el._tab = "bookings"; el.render();
  const dataStrings = []; (function walk(v) { if (typeof v === "string") dataStrings.push(v.trim()); else if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === "object") Object.values(v).forEach(walk); })(data);
  const missed = [...run("[...MISSED]")].filter((m) => !dataStrings.some((d) => d && m.includes(d)));  // Nutzerdaten sind kein Oberflächentext
  must(missed.length === 0, "EN: Texte ohne Übersetzung: " + JSON.stringify(missed));
  run("LANG = 'de'"); ctx.__fcTrack = false; el.showInfo = keepInfo;
}

if (bad) { console.log(bad + " Fehler"); process.exit(1); }
console.log("PHASE6A-RAUCHTEST OK");
