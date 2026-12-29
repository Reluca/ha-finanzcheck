// Rauchtest der Panel-Oberfläche mit einer DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/smoke.mjs <panel.js> <daten.json>
import fs from "node:fs";
import vm from "node:vm";

const [, , panelPath, dataPath, emptyPath] = process.argv;
const data = JSON.parse(fs.readFileSync(dataPath, "utf-8"));
let Cls = null;
const inputs = {};
const shadow = {
  innerHTML: "", listeners: {}, addEventListener(t, f) { this.listeners[t] = f; }, appendChild() {},
  querySelector(sel) { const id = sel.replace("#", ""); return inputs[id] || null; }, querySelectorAll() { return []; },
};
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const ctx = {
  HTMLElement, customElements: { get: () => undefined, define: (_n, c) => { Cls = c; } }, Intl, console, setTimeout, TextDecoder,
  document: { body: { appendChild() {} }, createElement: () => ({ className: "", appendChild() {}, remove() {}, click() {}, set innerHTML(v) { this._h = v; }, addEventListener() {}, querySelector() { return null; } }) },
  URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} },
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
for (const tab of ["overview", "month", "bookings", "tax", "items", "depot", "accounts", "import", "tools"]) {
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
// T-066: Dialog "Umsatz aufteilen" (Zustand, Rest, Verteilen, Speichern, Aufheben)
{
  const cs = Object.keys(el.D.categories);
  const bb = el.D.bookings[bid], sgn = bb.amount < 0 ? -1 : 1, saveAmount = bb.amount;
  const st = el.splNew(bid), H = (ds, v) => el.splHandle(st, ds, v);
  const must = (c, m) => { if (!c) { bad++; console.log("Aufteilen:", m); } };
  must(st.rows.length === 2 && st.total === Math.round(Math.abs(saveAmount) * 100) && !st.had, "Startzustand");
  must(el.splRest(st) === st.total && el.splCheck(st) !== "", "Rest = Betrag, Speichern gesperrt");
  must(/data-spl="save" disabled/.test(el.splHtml(st)) && el.splHtml(st).includes("Rest:"), "Speichern-Knopf gesperrt, Rest sichtbar");
  must(H({ spl: "add" }) === "render" && st.rows.length === 3, "Zeile hinzufügen");
  H({ spl: "even" });  // Restcents der Reihe nach an die ersten Zeilen
  const cents = st.rows.map((r) => Math.round(Number(r.amt) * 100));
  must(cents.reduce((x, y) => x + y, 0) === st.total && Math.max(...cents) - Math.min(...cents) <= 1 && cents[0] >= cents[2], "Gleichmäßig verteilen " + cents);
  must(el.splRest(st) === 0, "Rest 0 nach Verteilen");
  let err = ""; try { H({ spl: "save" }); } catch (e) { err = e.message; }
  must(/Kategorie/.test(err), "ohne Kategorien nicht speicherbar: " + err);
  st.rows.forEach((r, i) => H({ spl: "cat", i }, cs[i % cs.length]));
  must(H({ spl: "save" }) === "save", "mit Kategorien speicherbar");
  const parts = el.splParts(st);
  must(parts.length === 3 && Math.round(parts.reduce((x, p) => x + p.amount, 0) * 100) === Math.round(saveAmount * 100) && parts.every((p) => Math.sign(p.amount) === sgn), "Teile mit Vorzeichen des Umsatzes");
  H({ spl: "amt", i: 0 }, "0"); err = ""; try { H({ spl: "save" }); } catch (e) { err = e.message; }
  must(/ungleich 0/.test(err), "Betrag 0 abgelehnt");
  H({ spl: "amt", i: 0 }, ""); H({ spl: "amt", i: 1 }, ""); H({ spl: "amt", i: 2 }, "");
  H({ spl: "amt", i: 0 }, "1,50"); H({ spl: "rest", i: 1 });  // Rest auf Zeile 2
  must(el.splRest(st) === st.total - 150 - Math.round(Number(st.rows[1].amt) * 100) && Number(st.rows[1].amt) === (st.total - 150) / 100, "Rest auf diese Zeile: " + st.rows[1].amt);
  H({ spl: "del", i: 2 }); err = ""; try { H({ spl: "del", i: 0 }); } catch (e) { err = e.message; }
  must(st.rows.length === 2 && /mindestens 2/.test(err), "Zeilen entfernen, aber nicht unter 2");
  while (st.rows.length < 20) H({ spl: "add" }); err = ""; try { H({ spl: "add" }); } catch (e) { err = e.message; }
  must(/20/.test(err), "höchstens 20 Zeilen");
  must(H({ spl: "close" }) === "cancel" && H({ spl: "unsplit" }) === "unsplit", "Schließen / Aufheben");
  // Umsatzliste: aufgeteilt (n), nicht "offen", Knopf "Aufteilung"
  const keep = el.D.bookings[bid];
  el.D.bookings[bid] = { ...keep, category: null, locked: true, rule: "aufgeteilt", splits: [{ id: "s1", amount: saveAmount / 2, category: cs[0], note: "a" }, { id: "s2", amount: saveAmount / 2, category: cs[1], note: "" }] };
  const st2 = el.splNew(bid);
  must(st2.had && st2.rows.length === 2 && el.splRest(st2) === 0 && el.splCheck(st2) === "" && /Aufteilung aufheben/.test(el.splHtml(st2)), "vorhandene Aufteilung geladen");
  el._tab = "bookings"; el._bfilter = "all"; el._month = el.D.bookings[bid].date.slice(0, 7); el.render();
  const lst = shadow.innerHTML;
  must(lst.includes("aufgeteilt (2)") && lst.includes('data-act="booking-split"'), "Liste zeigt aufgeteilt (2) und den Knopf");
  el._bfilter = "open"; el.render();
  must(!shadow.innerHTML.includes("aufgeteilt (2)"), "aufgeteilter Umsatz zählt nicht als offen");
  el._bfilter = "all"; el.D.bookings[bid] = keep; el.render();
  el.do_booking_split(bid);  // Dialog baut sich ohne Fehler auf
}
// T-072: Neue Position mit Anfangsbestand
{
  sent.length = 0; el.posForm(null);
  const pf = forms.pop(), base = { name: "Fonds X", isin: "", depot: "", ud: "", group: "", hist_pnl: "", cur_price: "", cur_date: "2026-12-05" };
  if (!["units", "buy_price", "buy_date"].every((n) => pf.fields.some((f) => f.n === n))) { bad++; console.log("Felder Bestand/Kaufkurs/Kaufdatum fehlen"); }
  await pf.onSubmit({ ...base, units: "", buy_price: "", buy_date: "2026-12-05" });
  if (sent[0][1].units !== undefined) { bad++; console.log("ohne Bestand darf units nicht gesendet werden"); }
  sent.length = 0;
  await pf.onSubmit({ ...base, units: "12,5".replace(",", "."), buy_price: "80", buy_date: "2026-11-01" });
  const ap = sent.find((x) => x[0] === "add_position");
  if (!ap || ap[1].units !== 12.5 || ap[1].buy_price !== 80 || ap[1].buy_date !== "2026-11-01") { bad++; console.log("Bestand nicht korrekt gesendet", JSON.stringify(ap)); }
  let err = null; try { await pf.onSubmit({ ...base, units: "5", buy_price: "", buy_date: "2026-11-01" }); } catch (e) { err = e; }
  if (!err) { bad++; console.log("Bestand ohne Kaufkurs muss abgelehnt werden"); }
}
const anyItem = Object.keys(data.items || {})[0];
if (anyItem) {  // T-071: Fixposten im Schnellformular wird mitgesendet
  inputs.q_amount = { value: "3000" }; inputs.q_item = { value: anyItem }; await el.do_booking_quick(); inputs.q_item = { value: "" };
  const withItem = sent.filter((x) => x[0] === "add_booking").pop(); // Fixposten gesendet
  if (!withItem || withItem[1].item !== anyItem) { console.log("FEHLER: Fixposten fehlt im add_booking"); bad++; }
  if (quick[1].item) { console.log("FEHLER: item ohne Auswahl gesendet"); bad++; }
}
// Aktueller Kurs/Gesamtwert bei Position und Kurs setzen (T-062)
{
  const eq = (a, b, msg) => { if (a !== b && !(typeof a === "number" && typeof b === "number" && Math.abs(a - b) < 1e-9)) { bad++; console.log("T-062:", msg, "->", a, "statt", b); } };
  const throwsMsg = (fn) => { try { fn(); return ""; } catch (e) { return e.message; } };
  eq(el.currentPrice("", "", 5), null, "leer = kein aktueller Kurs");
  eq(el.currentPrice("12,5", "", 0), 12.5, "Kurs mit Komma");
  eq(el.currentPrice("", "1000", 8), 125, "Gesamtwert durch Stück");
  eq(el.currentPrice("", "100", 3), 33.333333, "Gesamtwert gerundet");
  if (!throwsMsg(() => el.currentPrice("1", "2", 3)).includes("nicht beides")) { bad++; console.log("T-062: Kurs und Wert zugleich muss abgelehnt werden"); }
  if (!throwsMsg(() => el.currentPrice("", "100", 0)).includes("Stückzahl")) { bad++; console.log("T-062: Gesamtwert ohne Stück muss abgelehnt werden"); }
  if (!throwsMsg(() => el.currentPrice("abc", "", 1)).includes("aktuellen Kurs")) { bad++; console.log("T-062: ungültiger Kurs muss abgelehnt werden"); }
  // Assistent: Reihenfolge der Aufrufe
  const keepCall = el.call, keepWiz = el.wizForm, wf = [];
  el.wizForm = (step, o) => wf.push(o);
  const dep = Object.keys(data.depots)[0];
  el._wiz = {}; el.wiz_positions();
  const calls = [];
  el.call = async (svc, d) => { calls.push([svc, d]); return { id: "p9" }; };
  const base = { depot: dep, name: "Beispiel-Fonds", isin: "", units: "10", price: "50", date: "2026-11-01", hist_pnl: "", cur_price: "", cur_value: "", cur_date: "2026-12-04" };
  const run = async (over) => { calls.length = 0; await wf[0].onSubmit({ ...base, ...over }); return calls.filter((c) => c[0] === "set_price").map((c) => `${c[1].date}=${c[1].price}`); };
  eq((await run({})).join(), "2026-11-01=50", "ohne aktuellen Wert gilt der Einstandskurs");
  eq((await run({ cur_price: "55" })).join(), "2026-11-01=50,2026-12-04=55", "aktueller Kurs später: Einstandskurs und aktueller Kurs");
  eq((await run({ cur_value: "600" })).join(), "2026-11-01=50,2026-12-04=60", "Gesamtwert 600 bei 10 Stück = 60");
  eq((await run({ cur_price: "55", cur_date: "2026-11-01" })).join(), "2026-11-01=55", "gleicher Tag: nur der aktuelle Kurs");
  let err = ""; try { await run({ cur_price: "55", cur_date: "2026-10-01" }); } catch (e) { err = e.message; }
  if (!err.includes("vor dem Stichtag") || calls.some((c) => c[0] === "add_position")) { bad++; console.log("T-062: Datum vor dem Stichtag muss vor dem Anlegen abgelehnt werden"); }
  // Neue Position (normales Formular) und Kurs setzen
  const fs3 = []; const keepOpen = el.openForm; el.openForm = (f) => fs3.push(f);
  el.do_pos_new();
  const names = fs3[0].fields.map((f) => f.n);
  if (!names.includes("cur_price") || !names.includes("cur_date")) { bad++; console.log("T-062: Neue Position ohne Feld für den aktuellen Kurs"); }
  calls.length = 0; await fs3[0].onSubmit({ name: "X", isin: "", depot: dep, ud: "", group: "", hist_pnl: "", cur_price: "7,5", cur_date: "2026-12-04" });
  eq(JSON.stringify(calls.map((c) => c[0])), JSON.stringify(["add_position", "set_price"]), "Neue Position: Kurs wird nach dem Anlegen gesetzt");
  calls.length = 0; await fs3[0].onSubmit({ name: "X", isin: "", depot: dep, ud: "", group: "", hist_pnl: "", cur_price: "", cur_date: "2026-12-04" });
  eq(JSON.stringify(calls.map((c) => c[0])), JSON.stringify(["add_position"]), "Neue Position ohne Kurs: kein set_price");
  fs3.length = 0;
  const held = data.portfolio.positions.find((x) => x.units > 0), pid = held.id;
  el.do_price_set(pid);
  const pf = fs3[0];
  if (!pf.fields.some((f) => f.n === "value")) { bad++; console.log("T-062: Kurs setzen ohne Feld für den Gesamtwert"); }
  calls.length = 0; await pf.onSubmit({ date: "2026-12-04", price: "", value: String(held.units * 2) });
  eq(calls[0][1].price, 2, "Kurs setzen: Gesamtwert durch Stück");
  let e2 = ""; try { await pf.onSubmit({ date: "2026-12-04", price: "", value: "" }); } catch (e) { e2 = e.message; }
  if (!e2.includes("Kurs oder den Gesamtwert")) { bad++; console.log("T-062: leere Eingabe bei Kurs setzen muss abgelehnt werden"); }
  el.call = keepCall; el.wizForm = keepWiz; el.openForm = keepOpen; el._wiz = null;
}
// Sortierung der Umsatz-Tabelle (Spaltenköpfe) und "+ Neue Kategorie …"
{
  const dates = () => [...shadow.innerHTML.matchAll(/<td class="">(\d\d\.\d\d\.\d{4})<\/td>/g)].map((m) => m[1].split(".").reverse().join("-"));
  el._tab = "bookings"; el._bfilter = "all"; el._bsort = undefined; el.render();
  const d1 = dates();
  if (d1.length < 2 || d1.join() !== [...d1].sort().reverse().join()) { bad++; console.log("Sortierung: Standard sollte Datum absteigend sein"); }
  if (!shadow.innerHTML.includes('data-act="bsort" data-id="date"') || !shadow.innerHTML.includes("Datum ▼")) { bad++; console.log("Sortierung: Spaltenkopf Datum fehlt oder ohne Pfeil"); }
  el.do_bsort("date");
  const d2 = dates();
  if (d2.join() !== [...d2].sort().join() || !shadow.innerHTML.includes("Datum ▲")) { bad++; console.log("Sortierung: zweiter Klick sollte aufsteigend sortieren"); }
  for (const k of ["who", "purpose", "amount", "cat", "src", "date"]) { el.do_bsort(k); el.do_bsort(k);
    if (["undefined", "NaN", "[object"].some((x) => shadow.innerHTML.includes(x))) { bad++; console.log("Sortierung", k, "PROBLEM"); } }
  el._bsort = undefined; el.render();
  const amounts = (dir) => { el._bsort = { key: "amount", dir }; el.render();
    return [...shadow.innerHTML.matchAll(/<span class="(?:pos|neg|)">([^<]*€)<\/span><\/td><td class="">/g)].length; };
  if (amounts("asc") < 1) { bad++; console.log("Sortierung nach Betrag liefert keine Zeilen"); }
  el._bsort = undefined; el.render();
  if ((shadow.innerHTML.match(/\+ Neue Kategorie …/g) || []).length < 2) { bad++; console.log("Umsätze: '+ Neue Kategorie …' fehlt in der Auswahl"); }
  // Formulare enthalten den Eintrag
  const fs2 = []; const keep = el.openForm; el.openForm = (f) => fs2.push(f);
  el.do_booking_edit(bid); el.do_booking_rule(bid); el.do_item_new();
  const withNew = fs2.filter((f) => f.fields.some((x) => x.n === "category" && x.o.some((o) => o[0] === "__new__"))).length;
  if (withNew !== 3) { bad++; console.log("Formulare mit '+ Neue Kategorie …':", withNew, "statt 3"); }
  // Neue Kategorie anlegen: wird ausgewählt, Abbrechen stellt zurück
  fs2.length = 0;
  const sel = { value: "__new__", dataset: { prev: "c_food" }, options: [{ value: "c_food" }, { value: "__new__" }] };
  el.newCategoryInline(sel, { direction: "income" });
  const f0 = fs2[0];
  if (f0.title !== "Neue Kategorie" || f0.fields.find((x) => x.n === "direction").v !== "income") { bad++; console.log("Neue Kategorie: Dialog falsch"); }
  f0.onCancel();
  if (sel.value !== "c_food") { bad++; console.log("Abbrechen stellt die Auswahl nicht zurück"); }
  const callsBefore = sent.length, realWS = el._hass.callWS; let loaded = 0;
  el._hass.callWS = async (m) => { if (m.type === "finanzcheck/data") loaded++; sent.push(m); return { id: "c_neu" }; };
  el.newCategoryInline(sel, { direction: "expense" });
  await fs2[1].onSubmit({ name: "Hobby", direction: "expense", icon: "", auto: false });
  const addCall = sent.slice(callsBefore).find((m) => m.service === "add_category");
  if (!addCall || addCall.data.name !== "Hobby" || sel.value !== "c_neu" || !data.categories.c_neu || loaded !== 0) { bad++; console.log("Neue Kategorie: nicht angelegt/ausgewählt oder Ansicht unnötig neu geladen"); }
  delete data.categories.c_neu; el._hass.callWS = realWS; el.openForm = keep;
}
// Währung und Sprache aus Home Assistant: CHF/englisch, danach zurück auf EUR/deutsch
{
  data.currency = "CHF"; el._hass.locale = { language: "en" };
  await el.load(); el._tab = "overview"; el.render();
  const hc = shadow.innerHTML;
  if (!/CHF/.test(hc) || hc.includes("€")) { bad++; console.log("Währung CHF wird nicht angezeigt"); }
  el._tab = "bookings"; el._month = "2026-11"; el.render();
  if (!/(0?[1-9]|1[0-2])\/\d\d\/2026/.test(shadow.innerHTML)) { bad++; console.log("Datum folgt nicht der englischen Sprache", (shadow.innerHTML.match(/<td class="">[^<]*<\/td>/g) || []).slice(0, 3), el._month); }
  if (!el.itemFields(null, true).some((f) => f.l.includes("CHF"))) { bad++; console.log("Formularbeschriftung nennt die Währung nicht"); }
  data.currency = "EUR"; el._hass.locale = { language: "de" }; await el.load(); el._tab = "overview"; el.render();
  if (!shadow.innerHTML.includes("€") || shadow.innerHTML.includes("CHF")) { bad++; console.log("Rückkehr zu EUR/deutsch fehlgeschlagen"); }
}
// Einrichtungshilfe: Willkommen (leer), Checkliste, Demo-Banner, Aktionen
{
  const saved = data.onboarding;
  const steps = [{ key: "categories", label: "Kategorien anlegen", done: true, tab: "items" }, { key: "accounts", label: "Konten eintragen", done: false, tab: "accounts" }];
  const show = (o, tab = "overview") => { data.onboarding = o; el._tab = tab; el.render(); return shadow.innerHTML; };
  let h2 = show({ empty: false, demo: false, dismissed: false, steps, starter_count: 25 });
  if (!h2.includes("Erste Schritte") || !h2.includes("Konten eintragen") || !h2.includes('data-act="goto"')) { bad++; console.log("Checkliste fehlt"); }
  h2 = show({ empty: false, demo: false, dismissed: true, steps, starter_count: 25 });
  if (h2.includes("Erste Schritte")) { bad++; console.log("Checkliste trotz Ausblenden sichtbar"); }
  h2 = show({ empty: false, demo: false, dismissed: false, steps: steps.map((x) => ({ ...x, done: true })), starter_count: 25 });
  if (h2.includes("Erste Schritte")) { bad++; console.log("Checkliste trotz Erledigt sichtbar"); }
  h2 = show({ empty: true, demo: false, dismissed: false, steps, starter_count: 25 });
  for (const must of ["Willkommen bei FinanzCheck", 'data-act="starter-pack"', 'data-act="demo-on"', 'data-act="onb-dismiss"', "25 gängige"]) if (!h2.includes(must)) { bad++; console.log("Willkommen: fehlt", must); }
  h2 = show({ empty: false, demo: true, dismissed: false, steps, starter_count: 25 }, "bookings");
  if (!h2.includes("Demo-Daten aktiv") || !h2.includes('data-act="demo-off"')) { bad++; console.log("Demo-Banner fehlt (auf allen Reitern)"); }
  h2 = show({ empty: false, demo: true, dismissed: true, steps, starter_count: 25 }, "tools");
  if (!h2.includes("Einrichtung") || !h2.includes("Demo-Daten entfernen") || h2.includes("Demo-Daten laden")) { bad++; console.log("Einrichtung (Demo an) falsch"); }
  h2 = show({ empty: false, demo: false, dismissed: true, steps, starter_count: 25 }, "tools");
  if (!h2.includes("Demo-Daten laden") || !h2.includes('data-act="onb-show"')) { bad++; console.log("Einrichtung (Checkliste ausgeblendet) falsch"); }
  // Aktionen senden die richtigen Dienste
  const calls = []; const keepCall = el.call;
  el.call = async (s2, d2) => { calls.push([s2, d2]); return { angelegt: 4, vorhanden: 1 }; };
  await el.do_starter_pack(); await el.do_demo_on(); await el.do_demo_off(); await el.do_onb_dismiss(); await el.do_onb_show();
  const want = JSON.stringify([["apply_starter_pack", { language: "de" }], ["set_demo_data", { enabled: true, language: "de" }], ["set_demo_data", { enabled: false }],
    ["dismiss_onboarding", { dismissed: true }], ["dismiss_onboarding", { dismissed: false }]]);
  if (JSON.stringify(calls) !== want) { bad++; console.log("Einrichtungs-Aktionen falsch:", JSON.stringify(calls)); }
  el.call = keepCall; data.onboarding = saved; el._tab = "overview"; el.render();
  // Leere Installation: alle Reiter rendern ohne Fehler
  if (emptyPath) {
    const keepData = el._data; el._data = JSON.parse(fs.readFileSync(emptyPath, "utf-8"));
    if (!el._data.onboarding.empty) { bad++; console.log("Leere Daten sind nicht als leer erkannt"); }
    for (const tab of ["overview", "month", "bookings", "tax", "items", "depot", "accounts", "import", "tools"]) {
      el._tab = tab; el.render();
      const hh = shadow.innerHTML;
      const pr = ["undefined", "NaN", "[object"].filter((x) => hh.includes(x));
      if (pr.length) { bad++; console.log("Leere Installation,", tab, "PROBLEM:", pr.join(",")); }
    }
    el._tab = "overview"; el.render();
    if (!shadow.innerHTML.includes("Willkommen bei FinanzCheck")) { bad++; console.log("Willkommenskarte fehlt bei leerer Installation"); }
    el._data = keepData; el._tab = "overview"; el.render();
  } else console.log("(ohne Datei für leere Installation)");
}
// Geführte Einrichtung: kompletter Durchlauf, Überspringen, Abbruch, ungültige Eingaben
{
  const forms3 = []; const keepOpen = el.openForm, keepCall = el.call, keepInfo = el.showInfo, keepUp = el.do_upload_pdf, keepToast = el.toast;
  const calls = []; let infoShown = null, uploaded = 0, id = 0;
  el.openForm = (f) => forms3.push(f);
  el.call = async (srv, d) => { calls.push([srv, d]); return { id: "new" + (++id), report: { x: "3 neue Kurse" }, angelegt: 2 }; };
  el.showInfo = (t, h, r) => { infoShown = [t, h + (r || "")]; }; el.do_upload_pdf = () => { uploaded++; }; el.toast = () => {};
  const titles = () => forms3.map((f) => f.title.replace(/^Einrichtung, /, ""));
  const D = el._data; const savedOn = D.onboarding;
  D.onboarding = { empty: false, demo: false, dismissed: false, steps: [{ key: "a", label: "Konten", done: true, tab: "accounts" }], starter_count: 25 };
  el.do_wizard();
  // Kategorien existieren: Schritt 1 wird übersprungen, es beginnt bei den Konten
  if (!forms3[0] || !forms3[0].title.includes("Schritt 2 von 6: Konten")) { bad++; console.log("Assistent: Start bei Konten erwartet, ist", titles()); }
  const f = () => forms3[forms3.length - 1];
  // Konto: ungültiger Stand wird vor dem Dienstaufruf abgelehnt
  let err = null; try { await f().onSubmit({ name: "Giro", kind: "Girokonto", bank: "", owner: "", number: "", balance: "", date: "2026-11-30" }); } catch (e) { err = e; }
  if (!err || calls.length) { bad++; console.log("Assistent: leerer Stand hätte abgelehnt werden müssen"); }
  // Konto mit "noch eins": dasselbe Formular erscheint erneut
  await f().onSubmit({ name: "Giro", kind: "Girokonto", bank: "B", owner: "A", number: "", balance: "1234,5".replace(",", "."), date: "2026-11-30", more: true });
  const acc = calls.find((c) => c[0] === "add_account");
  if (!acc || acc[1].balance !== 1234.5 || acc[1].name !== "Giro" || "number" in acc[1]) { bad++; console.log("Assistent: add_account falsch", JSON.stringify(acc)); }
  if (!f().title.includes("Schritt 2 von 6")) { bad++; console.log("Assistent: 'noch ein Konto' zeigt nicht wieder Konten:", f().title); }
  // Konten fertig -> Depot
  await f().onSubmit({ name: "Tagesgeld", kind: "Tagesgeld", bank: "", owner: "", number: "", balance: "500", date: "2026-11-30" });
  if (!f().title.includes("Schritt 3 von 6: Depot")) { bad++; console.log("Assistent: nach Konten sollte Depot folgen:", f().title); }
  // Depot überspringen, solange kein Depot da ist -> Positionen werden übersprungen; hier gibt es Demo-Depot d1, also Positionen
  const depotForm = f();
  await depotForm.onSubmit({ name: "Depot A", owners: "Anna, Ben", bank: "", number: "" });
  const dep = calls.find((c) => c[0] === "add_depot");
  if (!dep || JSON.stringify(dep[1].owners) !== '["Anna","Ben"]') { bad++; console.log("Assistent: add_depot falsch", JSON.stringify(dep)); }
  if (!f().title.includes("Schritt 4 von 6")) { bad++; console.log("Assistent: nach Depot sollten Positionen folgen:", f().title); }
  // Position: ungültige Stückzahl, dann gültig mit ISIN -> Position, Kauf, Kurs, Kursabruf
  calls.length = 0; err = null;
  try { await f().onSubmit({ depot: "d1", name: "Welt-ETF", isin: "", units: "0", price: "10", date: "2026-11-30", hist_pnl: "" }); } catch (e) { err = e; }
  if (!err || calls.length) { bad++; console.log("Assistent: Stückzahl 0 hätte abgelehnt werden müssen"); }
  data.online_prices = true; // Kursabruf im Assistenten nur bei eingeschalteter Online-Kursabfrage (T-015)
  await f().onSubmit({ depot: "d1", name: "Welt-ETF", isin: "IE0000000001", units: "12.5", price: "88.1", date: "2026-11-30", hist_pnl: "-40" });
  const names = calls.map((c) => c[0]).join(",");
  if (names !== "add_position,add_transaction,set_price,refresh_prices") { bad++; console.log("Assistent: Reihenfolge der Dienste falsch:", names); }
  const tx = calls.find((c) => c[0] === "add_transaction")[1];
  if (tx.position !== "new" + (id - 3) || tx.side !== "buy" || tx.units !== 12.5 || tx.price !== 88.1 || calls[0][1].hist_pnl !== -40 || calls[0][1].isin !== "IE0000000001") { bad++; console.log("Assistent: Position/Kauf falsch", JSON.stringify(calls.slice(0, 2))); }
  // Positionen weiter -> Posten; Posten ohne Kategorie abgelehnt, mit Kategorie angelegt
  if (!f().title.includes("Schritt 5 von 6: Feste Posten")) { bad++; console.log("Assistent: nach Positionen sollten Posten folgen:", f().title); }
  calls.length = 0; err = null;
  try { await f().onSubmit({ name: "Miete", category: "", amount: "800", amount_from: "2026-11", due_day: "1", rtype: "monthly" }); } catch (e) { err = e; }
  if (!err || calls.length) { bad++; console.log("Assistent: Posten ohne Kategorie hätte abgelehnt werden müssen"); }
  await f().onSubmit({ name: "Miete", category: "c_food", amount: "800", amount_from: "2026-11", due_day: "1", rtype: "monthly" });
  const itm = calls.find((c) => c[0] === "add_item");
  if (!itm || itm[1].amount !== 800 || itm[1].due_day !== 1 || JSON.stringify(itm[1].rhythm) !== '{"every":1}') { bad++; console.log("Assistent: add_item falsch", JSON.stringify(itm)); }
  // Umsätze: Hochladen startet den Upload (kein Abschlussfenster davor)
  if (!f().title.includes("Schritt 6 von 6: Kontoumsätze")) { bad++; console.log("Assistent: letzter Schritt sollten Umsätze sein:", f().title); }
  await f().onSubmit({}); 
  if (uploaded !== 1 || infoShown) { bad++; console.log("Assistent: Upload erwartet, statt dessen", uploaded, infoShown && infoShown[0]); }
  // Überspringen führt weiter, Beenden zeigt die Zusammenfassung
  forms3.length = 0; el.do_wizard();
  f().onCancel();   // Konten überspringen
  if (!f().title.includes("Schritt 3 von 6")) { bad++; console.log("Assistent: Überspringen sollte zum nächsten Schritt führen:", f().title); }
  f().extra[0].fn();
  if (!infoShown || infoShown[0] !== "Assistent beendet") { bad++; console.log("Assistent: 'beenden' zeigt keine Zusammenfassung"); }
  if (!f().modal || f().cancelLabel !== "Überspringen") { bad++; console.log("Assistent: Formular muss modal sein und 'Überspringen' heißen"); }
  // Leere Kategorien: Schritt 1 fragt nach dem Starterpaket
  forms3.length = 0; const cats = D.categories; D.categories = {}; calls.length = 0; el.do_wizard();
  if (!f().title.includes("Schritt 1 von 6: Kategorien")) { bad++; console.log("Assistent: ohne Kategorien sollte Schritt 1 erscheinen:", f().title); }
  await f().onSubmit({ starter: true });
  if (calls[0]?.[0] !== "apply_starter_pack" || calls[0][1].language !== "de") { bad++; console.log("Assistent: Starterpaket nicht angefordert"); }
  D.categories = cats;
  // Mit aktiver Demo startet der Assistent nicht
  forms3.length = 0; D.onboarding = { ...D.onboarding, demo: true }; el.do_wizard();
  if (forms3.length) { bad++; console.log("Assistent darf bei aktiver Demo nicht starten"); }
  D.onboarding = savedOn; el.openForm = keepOpen; el.call = keepCall; el.showInfo = keepInfo; el.do_upload_pdf = keepUp; el.toast = keepToast;
}
// T-047/T-048: Reiter Einstellungen enthält Import und Regeln; Regelvorschau und Regelformular (neu/bearbeiten)
{
  el._tab = "tools"; el.render(); const h = shadow.innerHTML;
  for (const t of ["data-act=\"rule-new\"", "Wartung", "Regeln neu anwenden", "Online-Kursabfrage"]) if (!h.includes(t)) { bad++; console.log("Einstellungen: fehlt", t); }
  if (h.includes('data-act="upload-pdf"') || h.includes("Kurse jetzt abrufen")) { bad++; console.log("Einstellungen: Import gehört in den Reiter Import"); }
  el._tab = "import"; el.render(); const hi = shadow.innerHTML;
  for (const t of ["Kontoauszug hochladen", "Kurse jetzt abrufen", 'data-act="price-csv-pick"', "Importprotokoll"]) if (!hi.includes(t)) { bad++; console.log("Import: fehlt", t); }
  if (/data-act="rule-edit"/.test(h) !== (Object.keys(data.rules || {}).length > 0)) { bad++; console.log("Einstellungen: Bearbeiten-Knopf je Regel"); }
  el._tab = "bookings"; el.render();
  if (shadow.innerHTML.includes("Eigene Regeln") || shadow.innerHTML.includes('data-act="upload-pdf"')) { bad++; console.log("Umsätze: Import und Regeln gehören in die Einstellungen"); }
  const forms4 = [], sent4 = []; const kOpen = el.openForm, kCall = el.call;
  el.openForm = (o) => forms4.push(o); el.call = async (s2, d2) => { sent4.push([s2, d2]); return { geaendert: 0 }; };
  el.do_rule_new(); const f0 = forms4.pop();
  let err0 = ""; try { await f0.onSubmit({ pattern: " | ", category: "c_food", item: "", sign: "" }); } catch (e) { err0 = e.message; }
  if (!err0.includes("Suchtext")) { bad++; console.log("Regel: leeres Muster nicht abgelehnt"); }
  err0 = ""; try { await f0.onSubmit({ pattern: "x", category: "", item: "", sign: "" }); } catch (e) { err0 = e.message; }
  if (!err0.includes("Kategorie")) { bad++; console.log("Regel: fehlendes Ziel nicht abgelehnt"); }
  await f0.onSubmit({ pattern: "a|b", category: "c_food", item: "", sign: "out" });
  if (sent4.length !== 1 || sent4[0][0] !== "add_rule" || sent4[0][1].pattern !== "a|b") { bad++; console.log("Regel neu: darf nur speichern, nicht anwenden", JSON.stringify(sent4)); }
  const rid = Object.keys(data.rules || {})[0];
  if (rid) {
    sent4.length = 0; el.do_rule_edit(rid); const f1 = forms4.pop();
    if (f1.fields[0].v !== data.rules[rid].pattern) { bad++; console.log("Regel bearbeiten: Muster nicht vorbelegt"); }
    await f1.onSubmit({ pattern: "neu", category: "", item: "i1", sign: "" });
    if (sent4.length !== 1 || sent4[0][0] !== "update_rule" || sent4[0][1].id !== rid || sent4[0][1].sign !== null || sent4[0][1].category !== null) { bad++; console.log("Regel bearbeiten: darf nur speichern", JSON.stringify(sent4)); }
  }
  // T-051: Regeln neu anwenden = Probelauf, Fenster mit Auswahl, nur Gewähltes ändern
  {
    const cat1 = Object.keys(data.categories)[0], cat2 = Object.keys(data.categories)[1];
    const plan = { geprueft: 7, aenderungen: [
      { id: "p1", date: "2026-11-20", counterparty: "Edeka Mitte", purpose: "Einkauf", amount: -12.5, von: { category: cat1, item: null, kind: "normal", account: null }, nach: { category: cat2, item: null, kind: "normal", account: null, category_name: null }, rule: "Regel edeka" },
      { id: "p2", date: "2026-11-19", counterparty: "Neu GmbH", purpose: "", amount: 99, von: { category: null, item: null, kind: "normal", account: null }, nach: { category: null, item: null, kind: "normal", account: null, category_name: "Brandneue Kategorie" }, rule: "Standard" }] };
    sent4.length = 0; let shown = null; const keepInfo2 = el.showInfo;
    el.call = async (s2, d2) => { sent4.push([s2, d2]); return s2 === "apply_rules" && d2.dry_run ? plan : { geaendert: (d2.ids || []).length }; };
    el.showInfo = (t, html, right) => { shown = { t, html: html + (right || "") }; return { querySelectorAll: () => [], querySelector: () => null, addEventListener() {}, remove() {} }; };
    await el.runRulesPlan({});
    if (sent4[0]?.[0] !== "apply_rules" || sent4[0][1].dry_run !== true || sent4.length !== 1) { bad++; console.log("Regeln anwenden: erst Probelauf", JSON.stringify(sent4)); }
    const h5 = shown?.html || "";
    if (!shown || (h5.match(/data-pick="/g) || []).length !== 2 || (h5.match(/data-pick="[^"]*" checked/g) || []).length !== 2) { bad++; console.log("Regeln anwenden: alle Zeilen mit Häkchen erwartet"); }
    for (const t of [data.categories[cat1].name.replace(/&/g, "&amp;"), data.categories[cat2].name.replace(/&/g, "&amp;"), "Brandneue Kategorie", "Edeka Mitte", "Aktuell", "Wird geändert zu", "Ausgewählte ändern"]) if (!h5.includes(t)) { bad++; console.log("Regeln anwenden: fehlt im Fenster:", t); }
    sent4.length = 0; if (await el.applyRulesTo([])) { bad++; console.log("Regeln anwenden: ohne Auswahl nichts senden"); }
    if (sent4.length) { bad++; console.log("Regeln anwenden: leere Auswahl darf nichts aufrufen"); }
    await el.applyRulesTo(["p2"]);
    if (JSON.stringify(sent4[0]) !== JSON.stringify(["apply_rules", { ids: ["p2"] }])) { bad++; console.log("Regeln anwenden: nur gewählte IDs", JSON.stringify(sent4)); }
    // Zeitraum-Vorlagen (T-050), Stichtag Donnerstag 3.12.2026: Grenzen inklusive, Woche Mo-So
    const rp = (k, t) => JSON.stringify(el.rangePreset(k, t || "2026-12-03"));
    const exp = [["all", "{}"], ["today", '{"date_from":"2026-12-03","date_to":"2026-12-03"}'], ["yesterday", '{"date_from":"2026-12-02","date_to":"2026-12-02"}'],
      ["week", '{"date_from":"2026-11-30","date_to":"2026-12-06"}'], ["lastweek", '{"date_from":"2026-11-23","date_to":"2026-11-29"}'], ["month", '{"date_from":"2026-12-01","date_to":"2026-12-31"}'],
      ["lastmonth", '{"date_from":"2026-11-01","date_to":"2026-11-30"}'], ["year", '{"date_from":"2026-01-01","date_to":"2026-12-31"}'], ["lastyear", '{"date_from":"2025-01-01","date_to":"2025-12-31"}']];
    for (const [k, w] of exp) if (rp(k) !== w) { bad++; console.log("Vorlage falsch", k, rp(k), "erwartet", w); }
    if (rp("lastmonth", "2026-01-15") !== '{"date_from":"2025-12-01","date_to":"2025-12-31"}' || rp("month", "2028-02-10") !== '{"date_from":"2028-02-01","date_to":"2028-02-29"}' || rp("week", "2026-11-29") !== '{"date_from":"2026-11-23","date_to":"2026-11-29"}') { bad++; console.log("Vorlagen: Jahreswechsel/Schaltjahr/Sonntag falsch"); }
    // Zeitraum-Dialog: schmal mit "Zeitraum: Aktuelles Jahr" + "Zeitraum ändern"; Vorlagen gelten sofort; nur Benutzerdefiniert zeigt zwei Kalender
    const days = (st2) => (el.rpHtml(st2).match(/data-rp="day"/g) || []).length;
    const st = el.rpNew(); const h = (ds, v) => el.rpHandle(st, ds, v);
    const yr = new Date().getFullYear();
    if (st.kind !== "year" || st.open || st.from !== `${yr}-01-01` || st.to !== `${yr}-12-31`) { bad++; console.log("Dialog: Standard ist Aktuelles Jahr, Liste zu", JSON.stringify(st)); }
    let hh = el.rpHtml(st);
    if (days(st) !== 0 || !hh.includes("Zeitraum:") || !hh.includes("Aktuelles Jahr") || !hh.includes("Zeitraum ändern") || !hh.includes("Ausführen") || !hh.includes("Abbrechen") || hh.includes("Übernehmen") || hh.includes('data-rp="preset"')) { bad++; console.log("Dialog: Startansicht (kein Kalender, keine Liste, Ausführen/Abbrechen) falsch"); }
    if (!hh.includes(`01.01.${yr}`.replace(/^/, "") ) && !/01\.01\.\d{4}|1\/1\/\d{4}|01\/01\/\d{4}/.test(hh)) { bad++; console.log("Dialog: Datum des Zeitraums fehlt"); }
    h({ rp: "toggle" });
    hh = el.rpHtml(st);
    const presetKeys = (hh.match(/data-k="([a-z]+)"/g) || []).map((x) => x.slice(8, -1));
    if (!st.open || presetKeys.join(",") !== "today,yesterday,week,lastweek,month,lastmonth,year,lastyear,all,custom" || days(st) !== 0 || !/class="b on" data-rp="preset" data-k="year"/.test(hh)) { bad++; console.log("Dialog: Liste aufklappen falsch", presetKeys.join(",")); }
    h({ rp: "preset", k: "lastmonth" });
    if (st.kind !== "lastmonth" || st.open || el.rpHtml(st).includes('data-rp="preset"') || days(st) !== 0 || !st.from || st.from > st.to) { bad++; console.log("Dialog: Vorlage gilt sofort und klappt zu", JSON.stringify(st)); }
    h({ rp: "toggle" }); h({ rp: "toggle" });
    if (st.open) { bad++; console.log("Dialog: Zeitraum ändern öffnet/schließt die Liste"); }
    h({ rp: "preset", k: "all" });
    if (JSON.stringify(el.rpResult(st)) !== "{}" || !el.rpHtml(st).includes("Alle Umsätze")) { bad++; console.log("Dialog: Alle Umsätze = kein Zeitraum"); }
    h({ rp: "preset", k: "custom" });
    if (st.kind !== "custom" || !st.open || !st.editing || days(st) !== 84) { bad++; console.log("Dialog: Benutzerdefiniert zeigt Liste und zwei Kalender (84 Tage)", days(st)); }
    hh = el.rpHtml(st);
    if (!hh.includes("Start:") || !hh.includes("Ende:") || !hh.includes("Vorlagen") || !hh.includes('data-rp="accept"') || !hh.includes("Übernehmen") || hh.includes("Ausführen")) { bad++; console.log("Dialog: Benutzerdefiniert: Start/Ende/Vorlagen/Übernehmen fehlen"); }
    // Kalender (Benutzerdefiniert): Start/Ende klicken, Ende nie vor Start
    h({ rp: "day", side: "s", d: "2026-11-10" }); h({ rp: "day", side: "e", d: "2026-11-20" });
    if (st.kind !== "custom" || st.from !== "2026-11-10" || st.to !== "2026-11-20") { bad++; console.log("Kalender: Start/Ende falsch", JSON.stringify(st)); }
    h({ rp: "day", side: "s", d: "2026-11-25" });
    if (st.from !== "2026-11-25" || st.to !== "2026-11-25") { bad++; console.log("Kalender: Ende muss mit nach hinten", JSON.stringify(st)); }
    h({ rp: "day", side: "e", d: "2026-11-02" });
    if (st.from !== "2026-11-02" || st.to !== "2026-11-02") { bad++; console.log("Kalender: Start muss mit nach vorn", JSON.stringify(st)); }
    const m0 = st.v.s.slice(); h({ rp: "nav", side: "s", dir: "-1" }); const v0 = JSON.stringify(st.v.s); h({ rp: "nav", side: "s", dir: "1" });
    const prev = m0[1] === 0 ? [m0[0] - 1, 11] : [m0[0], m0[1] - 1];
    if (v0 !== JSON.stringify(prev) || JSON.stringify(st.v.s) !== JSON.stringify(m0)) { bad++; console.log("Kalender: Monatswechsel falsch", v0, JSON.stringify(st.v.s)); }
    h({ rp: "nav", side: "e", dir: "-12" }); h({ rp: "month", side: "e" }, "0"); h({ rp: "year", side: "e" }, "2024");
    if (JSON.stringify(st.v.e) !== JSON.stringify([2024, 0])) { bad++; console.log("Kalender: Monat/Jahr wählen falsch", JSON.stringify(st.v.e)); }
    st.from = null; let thrown = false; try { el.rpResult(st); } catch (e) { thrown = true; }
    if (!thrown) { bad++; console.log("Kalender: ohne Start/Ende nicht ausführen"); }
    thrown = false; try { h({ rp: "accept" }); } catch (e) { thrown = true; }
    if (!thrown || !st.editing) { bad++; console.log("Übernehmen ohne Start/Ende muss abgelehnt werden und die Kalender offen lassen"); }
    h({ rp: "day", side: "s", d: "2026-11-03" }); h({ rp: "day", side: "e", d: "2026-11-09" });
    if (h({ rp: "accept" }) !== "render" || st.editing || st.open || st.kind !== "custom" || st.from !== "2026-11-03" || st.to !== "2026-11-09") { bad++; console.log("Übernehmen: Kalender zu, Zeitraum bleibt", JSON.stringify(st)); }
    hh = el.rpHtml(st);
    if (days(st) !== 0 || hh.includes('data-rp="accept"') || !hh.includes("Benutzerdefiniert") || !hh.includes("Ausführen") || !hh.includes("Zeitraum ändern") || hh.includes('data-rp="preset"')) { bad++; console.log("Nach Übernehmen: schmal, Zeitraum oben, Ausführen"); }
    if (JSON.stringify(el.rpResult(st)) !== JSON.stringify({ date_from: "2026-11-03", date_to: "2026-11-09" })) { bad++; console.log("Nach Übernehmen: falscher Zeitraum"); }
    h({ rp: "toggle" }); h({ rp: "preset", k: "custom" });
    if (!st.editing || days(st) !== 84 || st.from !== "2026-11-03") { bad++; console.log("Benutzerdefiniert erneut: Kalender mit dem bisherigen Zeitraum"); }
    const ev0 = { kind: "custom", open: true, editing: true, from: "2026-12-01", to: "2026-12-03", v: { s: [2026, 11], e: [2026, 11] } };
    const h2 = el.rpHtml(ev0);
    const dcl = (side, d) => ((h2.match(new RegExp(`class="([^"]*)" data-rp="day" data-side="${side}" data-d="${d}"`)) || [])[1] || "").split(" ");
    if (!dcl("s", "2026-12-01").includes("s") || !dcl("s", "2026-12-02").includes("in") || dcl("s", "2026-12-02").includes("s") || !dcl("e", "2026-12-03").includes("e") || dcl("s", "2026-12-04").includes("in")) { bad++; console.log("Kalender: Markierung Start/Bereich/Ende falsch"); }
    if (!h2.includes(">49<")) { bad++; console.log("Kalender: Kalenderwoche fehlt"); }
    // do_rules_apply öffnet den Kalender-Dialog und übernimmt den Zeitraum
    sent4.length = 0; el.call = async (s2, d2) => { sent4.push([s2, d2]); return { geprueft: 0, aenderungen: [] }; };
    await el.runRulesPlan(el.rpResult(el.rpNew()));  // Standard: Aktuelles Jahr
    if (sent4[0]?.[0] !== "apply_rules" || sent4[0][1].dry_run !== true || sent4[0][1].date_from.slice(5) !== "01-01") { bad++; console.log("Zeitraum: Aktuelles Jahr sendet falsch", JSON.stringify(sent4)); }
    // keine Änderungen: Meldung statt Fenster
    shown = null; const toasts = []; const keepToast2 = el.toast; el.toast = (m) => toasts.push(m);
    el.call = async () => ({ geprueft: 3, aenderungen: [] }); await el.runRulesPlan({});
    if (shown || !toasts.some((m) => m.includes("nichts ändern"))) { bad++; console.log("Regeln anwenden: ohne Änderungen nur Meldung erwartet"); }
    el.toast = keepToast2; el.showInfo = keepInfo2;
  }
  el.openForm = kOpen; el.call = kCall;
}
// Schalter "Standardregeln für deutsche Händler"
{
  el._tab = "tools"; data.default_rules = true; el.render();
  if (!/data-act="default-rules" checked/.test(shadow.innerHTML)) { bad++; console.log("Schalter Standardregeln fehlt oder nicht aktiv"); }
  data.default_rules = false; el.render();
  if (/data-act="default-rules" checked/.test(shadow.innerHTML)) { bad++; console.log("Schalter Standardregeln sollte aus sein"); }
  const sent2 = []; const keepCall2 = el.call; el.call = async (s2, d2) => { sent2.push([s2, d2]); return {}; };
  el._onChange({ target: { dataset: { act: "default-rules" }, checked: false, tagName: "INPUT", value: "on" } });
  await new Promise((r) => setTimeout(r, 1));
  if (JSON.stringify(sent2[0]) !== JSON.stringify(["set_default_rules", { enabled: false }])) { bad++; console.log("Schalter sendet falsch", JSON.stringify(sent2)); }
  el.call = keepCall2; data.default_rules = true;
}
// Datenexport (T-016): Schaltfläche vorhanden, Klick lädt /api/finanzcheck/export mit Anmeldung und startet einen Download
{
  el.render();
  if (!/data-act="export"/.test(shadow.innerHTML)) { bad++; console.log("Schaltfläche Datenexport fehlt"); }
  const urls = [];
  const keepHass = el._hass, keepToastE = el.toast;
  el._hass = { ...el._hass, fetchWithAuth: async (u) => { urls.push(u); return { ok: true, status: 200, blob: async () => ({}) }; } };
  el.toast = () => {};
  let clicked = 0;
  const keepCreateE = ctx.document.createElement;
  ctx.document.createElement = (tag) => { const n = keepCreateE.call(ctx.document, tag); if (tag === "a") n.click = () => { clicked++; }; return n; };
  try { await el.do_export(); } catch (e) { bad++; console.log("do_export wirft", e.message); }
  if (urls[0] !== "/api/finanzcheck/export") { bad++; console.log("Export ruft falsche Adresse", JSON.stringify(urls)); }
  if (clicked !== 1) { bad++; console.log("Export startet keinen Download", clicked); }
  ctx.document.createElement = keepCreateE; el._hass = keepHass; el.toast = keepToastE;
}
// Schalter "Online-Kursabfrage" (T-015): aus -> nicht angehakt; Klick sendet set_online_prices; "Kurse jetzt abrufen" ruft bei aus nichts auf
{
  data.online_prices = false; el.render();
  if (/data-act="online-prices" checked/.test(shadow.innerHTML)) { bad++; console.log("Schalter Online-Kursabfrage sollte aus sein"); }
  data.online_prices = true; el.render();
  if (!/data-act="online-prices" checked/.test(shadow.innerHTML)) { bad++; console.log("Schalter Online-Kursabfrage fehlt oder nicht aktiv"); }
  const sent3 = []; const keepCall3 = el.call; el.call = async (s3, d3) => { sent3.push([s3, d3]); return {}; };
  el._onChange({ target: { dataset: { act: "online-prices" }, checked: false, tagName: "INPUT", value: "on" } });
  await new Promise((r) => setTimeout(r, 1));
  if (JSON.stringify(sent3[0]) !== JSON.stringify(["set_online_prices", { enabled: false }])) { bad++; console.log("Schalter Online-Kursabfrage sendet falsch", JSON.stringify(sent3)); }
  data.online_prices = false; sent3.length = 0;
  await el.do_refresh();
  if (sent3.length) { bad++; console.log("Kurse abrufen ruft bei ausgeschalteter Online-Kursabfrage einen Dienst auf", JSON.stringify(sent3)); }
  el.call = keepCall3; data.online_prices = true; el.render();
}
// CSV-Kursimport an der Position: Datei wählen, Probelauf, Spalten prüfen, importieren
{
  const forms5 = [], calls5 = [];
  const keepOpen = el.openForm, keepCall = el.call, keepToast = el.toast, keepCreate = ctx.document.createElement;
  el.openForm = (f) => forms5.push(f);
  el.toast = () => {};
  el.call = async (srv, d) => { calls5.push([srv, d]); return d.dry_run
    ? { ok: true, headers: ["Datum", "Rücknahmepreis", "Ausgabepreis"], date_col: 0, price_col: 1, count: 3, first: "2026-11-26", last: "2026-11-30", skipped: 1, neu: 2, geaendert: 1, beispiele: [["2026-11-30", 512.34]] }
    : { neu: 2, geaendert: 1, first: "2026-11-26", last: "2026-11-30" }; };
  let changeFn = null, clicked = false;
  ctx.document.createElement = () => ({ type: "", accept: "", files: [], addEventListener: (_e, fn) => { changeFn = fn; }, click: () => { clicked = true; } });
  const posId = Object.keys(data.positions)[0];
  el.do_price_csv(posId);
  if (!clicked || !changeFn) { bad++; console.log("CSV-Kurse: Dateiauswahl wurde nicht geöffnet"); }
  const bytes = new TextEncoder().encode("Datum;Rücknahmepreis;Ausgabepreis\n30.11.2026;512,34;537,01\n");
  const file = { name: "kurse.csv", size: bytes.length, arrayBuffer: async () => bytes.buffer };
  await el.priceCsvFile(posId, file);
  const dry = calls5[0];
  if (!dry || dry[0] !== "import_prices" || dry[1].dry_run !== true || dry[1].position !== posId || !dry[1].csv.includes("Rücknahmepreis")) { bad++; console.log("CSV-Kurse: Probelauf falsch", JSON.stringify(dry && [dry[0], { ...dry[1], csv: "…" }])); }
  const f5 = forms5[0];
  if (!f5 || !f5.title.startsWith("Kurse importieren") || !f5.note.includes("3 Kurse") || !f5.note.includes("2 neu") || f5.submit !== "Importieren") { bad++; console.log("CSV-Kurse: Dialog falsch", f5 && f5.note); }
  if (f5 && (f5.fields[0].o.length !== 3 || f5.fields[1].v !== "1")) { bad++; console.log("CSV-Kurse: Spaltenauswahl falsch"); }
  await f5.onSubmit({ date_col: "0", price_col: "1", date_order: "dmy" });
  const real = calls5[1];
  if (!real || real[1].dry_run !== false || real[1].date_col !== 0 || real[1].price_col !== 1 || real[1].date_order !== "dmy") { bad++; console.log("CSV-Kurse: Import falsch", JSON.stringify(real && { ...real[1], csv: "…" })); }
  // Windows-1252-Datei (ü als Einzelbyte 0xFC) wird richtig gelesen
  calls5.length = 0; forms5.length = 0;
  const cp = Uint8Array.from([...new TextEncoder().encode("Datum;R"), 0xfc, ...new TextEncoder().encode("cknahmepreis\n30.11.2026;1,5\n")]);
  await el.priceCsvFile(posId, { name: "alt.csv", size: cp.length, arrayBuffer: async () => cp.buffer });
  if (!calls5[0] || !calls5[0][1].csv.includes("Rücknahmepreis")) { bad++; console.log("CSV-Kurse: Windows-Kodierung nicht erkannt"); }
  // zu große Datei wird abgelehnt, ohne den Server zu belasten
  calls5.length = 0;
  await el.priceCsvFile(posId, { name: "gross.csv", size: 9_000_000, arrayBuffer: async () => new ArrayBuffer(0) });
  if (calls5.length) { bad++; console.log("CSV-Kurse: zu große Datei hätte abgelehnt werden müssen"); }
  // Button an der Position
  el._tab = "depot"; el.render();
  if (!shadow.innerHTML.includes('data-act="price-csv"')) { bad++; console.log("CSV-Kurse: Button an der Position fehlt"); }
  el.openForm = keepOpen; el.call = keepCall; el.toast = keepToast; ctx.document.createElement = keepCreate;
}
// Kontoauszug-Upload (Erfolg und Ablehnung)
let changeFn = null, clicked = false;
ctx.document.createElement = () => ({ type: "", accept: "", multiple: false, files: [], addEventListener: (_e, fn) => { changeFn = fn; }, click: () => { clicked = true; } });
const infos = [];
const closers = [];
el.showInfo = (title, html, right, _cls, onClose) => { infos.push([title, html + (right || "")]); closers.push([title, onClose]); };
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
// T-114: Upload ersetzt (replace=1), Schließen des Importfensters ohne Import verwirft die wartende Importdatei (DELETE), von Hand abgelegte Datei bleibt
{
  const reqs = [];
  el._hass.fetchWithAuth = async (url, opt) => { reqs.push(opt); return { json: async () => ({ ok: true, statements: [{ datei: "b.pdf", von: "2026-10-30", bis: "2026-11-27", anzahl: 3, saldo_ok: true, anschluss_ok: true }], hinweise: [], problems: [] }) }; };
  closers.length = 0;
  await el.uploadFiles([{ name: "b.pdf" }]);
  if (!reqs[0] || reqs[0].method !== "POST" || !reqs[0].body.parts.some((p) => p[0] === "replace" && p[1] === "1")) { bad++; console.log("T-114: Upload muss replace=1 senden"); }
  const win = closers.filter((c) => c[0] === "Kontoauszug geprüft").pop();
  if (!win || typeof win[1] !== "function") { bad++; console.log("T-114: Importfenster hat keine Schließen-Aktion"); }
  else {
    await win[1]();
    if (reqs.filter((r) => r.method === "DELETE").length !== 1) { bad++; console.log("T-114: Schließen muss die wartende Importdatei verwerfen (DELETE)"); }
    await win[1]();
    if (reqs.filter((r) => r.method === "DELETE").length !== 1) { bad++; console.log("T-114: Verwerfen darf nur einmal gesendet werden"); }
  }
  reqs.length = 0; closers.length = 0;
  await el.do_bimport_dry();  // Probelauf einer von Hand abgelegten Importdatei: Schließen löscht sie nicht
  const manual = closers.filter((c) => c[0] === "Kontoauszug geprüft").pop();
  if (manual && manual[1]) await manual[1]();
  if (reqs.some((r) => r.method === "DELETE")) { bad++; console.log("T-114: von Hand abgelegte Importdatei darf nicht verworfen werden"); }
}
// T-113: Lücke in der Kette erscheint als Hinweis im Ergebnis des Imports
if (!el.gapsHtml([{ datei: "mar.pdf", von: "2026-01-30", bis: "2026-02-27" }]).includes("Lücke zwischen 30.01.2026 und 27.02.2026") || el.gapsHtml([]) !== "") { bad++; console.log("T-113: Lückenhinweis falsch"); }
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
if (!bodies.every((b) => b.some((p) => p[0] === "replace" && p[1] === "1"))) { bad++; console.log("T-114: CSV-Uploads müssen replace=1 senden"); }
const csvDone = infos.filter((x) => x[0] === "Kontoauszug geprüft").pop();
if (!csvDone || !csvDone[1].includes("nicht geprüft")) { bad++; console.log("CSV-Ergebnis zeigt Saldo nicht als 'nicht geprüft'"); }
await el.uploadFiles([{ name: "a.pdf" }, { name: "b.csv" }]);
if (!toasts.some((t) => t[1] && t[0].includes("nur PDF"))) { bad++; console.log("Gemischte Auswahl wurde nicht abgelehnt"); }
shadow.querySelectorAll = () => [];
// T-269: Bankabruf im Reiter Import nur mit Add-on
{
  const keepHass = el._hass, keepInfo = el.showInfo, sentF = [], shown = [];
  el._tab = "import"; el.render();
  if (shadow.innerHTML.includes('data-act="bank-fetch"')) { bad++; console.log("Bankabruf ohne Add-on sichtbar"); }
  el._hass = { ...keepHass, services: { finanzcheck_fints: { fetch: { fields: { notify: {} } } } }, callWS: async (m) => {
    sentF.push(m);
    if (m.type === "config_entries/get") return [{ entry_id: "e1", title: "FinTS", state: "loaded" }];
    if (m.type === "call_service") return { response: { neu: 2, duplikate: 3, moegliche: [{ date: "2026-12-01", amount: -1, text: "x" }], unbekannte_konten: ["…0001"], unbekannte_konten_iban: ["DE00123456780000000001"] } };
    return keepHass.callWS(m);
  } };
  el.render();
  if (!shadow.innerHTML.includes('data-act="bank-fetch"')) { bad++; console.log("Bankabruf: Taste fehlt"); }
  el.showInfo = (t, h) => shown.push([t, h]);
  await el.do_bank_fetch();
  const callF = sentF.find((m) => m.type === "call_service");
  if (!callF || callF.domain !== "finanzcheck_fints" || callF.service_data.dry_run !== false || callF.service_data.notify !== false || !callF.return_response) { bad++; console.log("Bankabruf: Dienstaufruf falsch"); }
  if (!shown[0] || !shown[0][1].includes("Neue Umsätze: 2") || !shown[0][1].includes("DE00 1234 5678 0000 0000 01") || el._fetching) { bad++; console.log("Bankabruf: Ergebnis fehlt"); }
  el._hass = { ...el._hass, callWS: async (m) => { if (m.type === "call_service") throw new Error("PIN fehlt"); return []; } };
  await el.do_bank_fetch();
  if (!shown[1] || !shown[1][1].includes("PIN fehlt") || el._fetching) { bad++; console.log("Bankabruf: Fehler nicht angezeigt"); }
  el._hass = { ...el._hass, user: { is_admin: false } }; el.render();
  if (shadow.innerHTML.includes('data-act="bank-fetch"')) { bad++; console.log("Bankabruf für Nicht-Admin sichtbar"); }
  el._hass = keepHass; el.showInfo = keepInfo;
}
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
// Dashboard-Vorlage: echte Entitäts-IDs über den translation_key, Statistik-IDs, Gerüst
el._hass = { ...el._hass, entities: { "sensor.fc_nw": { platform: "finanzcheck", translation_key: "net_worth" }, "sensor.fremd": { platform: "other", translation_key: "plan_income" } } };
const dy = el.dashboardYaml();
for (const must of ["entity: sensor.fc_nw", "entity: sensor.finanzcheck_plan_income", "entity: finanzcheck:net_worth", "entity: finanzcheck:actual_expense_month", "type: custom:finanzcheck-month-card", "type: statistics-graph", "views:",
  "type: conditional", "condition: numeric_state", "entity: sensor.finanzcheck_budget_over_count", "entity: sensor.finanzcheck_budget_warn_count", "entity: sensor.finanzcheck_item_alert_count", "entity: sensor.finanzcheck_price_alert_count",
  "entity: sensor.finanzcheck_accounts_liabilities", "entity: finanzcheck:accounts_assets", "entity: finanzcheck:accounts_liabilities", "entity: finanzcheck:plan_income_month"]) {
  if (!dy.yaml.includes(must)) { bad++; console.log("Dashboard-Vorlage ohne:", must); }
}
if (dy.missing.includes("net_worth") || !dy.missing.includes("plan_income")) { bad++; console.log("Dashboard-Vorlage: fehlende Entitäten falsch erkannt:", dy.missing.join(",")); }
if (/undefined|NaN|\t/.test(dy.yaml)) { bad++; console.log("Dashboard-Vorlage enthält undefined/NaN/Tab"); }
if (process.env.FC_DUMP_YAML) fs.writeFileSync(process.env.FC_DUMP_YAML, dy.yaml);
console.log("Blättern getestet:", calls.length, "Ladevorgänge");
console.log("Upload getestet:", infos.length, "Meldungen");
// T-053: einheitliche Fußzeile in allen Dialogen: rechts nebeneinander, zuerst Aktionen, dann Schließen/Abbrechen
{
  const src = fs.readFileSync(panelPath, "utf-8");
  const inBody = src.match(/<div class="bar">\$\{btn\("(Jetzt [^"]+|In Zwischenablage kopieren|Importdatei erstellen[^"]*)"/g);
  if (inBody) { bad++; console.log("Dialog: Aktionsknopf steht im Inhalt statt in der Fußzeile:", inBody.join(" | ")); }
  const footOk = (h, what) => {
    const m = /<div class="bar foot">([\s\S]*)<\/div>\s*(<\/form>)?\s*(<\/div>)?$/.exec(h.trim());
    if (!m) { bad++; console.log("Dialog ohne Fußzeile:", what); return; }
    const foot = m[1], iClose = foot.search(/data-close|data-rp="cancel"/), iAct = foot.search(/data-act=|data-rp="apply"|data-rp="accept"|type="submit"|data-extra=/);
    if (iClose < 0 || iAct < 0 || iClose < iAct || (foot.match(/<button/g) || []).length < 2) { bad++; console.log("Dialog: Aktionen müssen vor Schließen/Abbrechen stehen, alle in einer Zeile:", what); }
  };
  const formStub = { addEventListener() {}, querySelectorAll: () => [], querySelector: () => ({}), dataset: {} };
  const keepCE = ctx.document.createElement, keepApp = shadow.appendChild; let created = null;
  ctx.document.createElement = () => { const n = { className: "", _h: "", set innerHTML(v) { this._h = v; }, get innerHTML() { return this._h; }, addEventListener() {}, remove() {}, querySelectorAll: () => [],
    querySelector: (sel) => (sel === "form" ? formStub : sel === "input,select,textarea" ? { focus() {} } : null) }; created = n; return n; };
  shadow.appendChild = () => {};
  const info = Cls.prototype.showInfo.call(el, "Test", "<p>Inhalt</p>", '<button class="b p" data-act="x">Aktion</button>')._h;
  footOk(info, "showInfo mit Aktion");
  if (!/<div class="bar foot"><button class="b p" data-act="x">Aktion<\/button><button class="b" data-close>Schließen<\/button><\/div>/.test(info)) { bad++; console.log("showInfo: Aktion muss direkt vor Schließen stehen"); }
  const info0 = Cls.prototype.showInfo.call(el, "Test", "<p>Inhalt</p>")._h;
  if (!/<div class="bar foot"><button class="b p" data-close>Schließen<\/button><\/div>/.test(info0)) { bad++; console.log("showInfo ohne Aktion: nur Schließen erwartet"); }
  Cls.prototype.openForm.call(el, { title: "F", fields: [{ n: "a", l: "A", v: "" }], extra: [{ label: "Zusatz", fn() {} }], onSubmit() {} });
  const formHtml = created._h;
  ctx.document.createElement = keepCE; shadow.appendChild = keepApp;
  footOk(formHtml, "openForm");
  if (!/<div class="bar foot"><button class="b" type="button" data-extra="0">Zusatz<\/button><button class="b p" type="submit">Speichern<\/button><button class="b" type="button" data-close>Abbrechen<\/button><\/div>/.test(formHtml)) { bad++; console.log("openForm: Reihenfolge Zusatz, Speichern, Abbrechen falsch"); }
  footOk(`<div class="modal rp">${el.rpHtml(el.rpNew())}</div>`, "Zeitraum-Dialog");
  { const sc = el.rpNew(); el.rpHandle(sc, { rp: "preset", k: "custom" }); footOk(`<div class="modal rp wide">${el.rpHtml(sc)}</div>`, "Zeitraum-Dialog (Benutzerdefiniert)"); }
}
console.log(bad || forms.length !== 3 ? "SMOKE-TEST FEHLGESCHLAGEN" : "SMOKE-TEST OK");
process.exit(bad || forms.length !== 3 ? 1 : 0);
