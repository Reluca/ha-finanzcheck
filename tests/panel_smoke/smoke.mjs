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
    for (const tab of ["overview", "month", "bookings", "items", "depot", "accounts", "tools"]) {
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
  el.showInfo = (t, h) => { infoShown = [t, h]; }; el.do_upload_pdf = () => { uploaded++; }; el.toast = () => {};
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
// Dashboard-Vorlage: echte Entitäts-IDs über den translation_key, Statistik-IDs, Gerüst
el._hass = { ...el._hass, entities: { "sensor.fc_nw": { platform: "finanzcheck", translation_key: "net_worth" }, "sensor.fremd": { platform: "other", translation_key: "plan_income" } } };
const dy = el.dashboardYaml();
for (const must of ["entity: sensor.fc_nw", "entity: sensor.finanzcheck_plan_income", "entity: finanzcheck:net_worth", "entity: finanzcheck:actual_expense_month", "type: custom:finanzcheck-month-card", "type: statistics-graph", "views:"]) {
  if (!dy.yaml.includes(must)) { bad++; console.log("Dashboard-Vorlage ohne:", must); }
}
if (dy.missing.includes("net_worth") || !dy.missing.includes("plan_income")) { bad++; console.log("Dashboard-Vorlage: fehlende Entitäten falsch erkannt:", dy.missing.join(",")); }
if (/undefined|NaN|\t/.test(dy.yaml)) { bad++; console.log("Dashboard-Vorlage enthält undefined/NaN/Tab"); }
if (process.env.FC_DUMP_YAML) fs.writeFileSync(process.env.FC_DUMP_YAML, dy.yaml);
console.log("Blättern getestet:", calls.length, "Ladevorgänge");
console.log("Upload getestet:", infos.length, "Meldungen");
console.log(bad || forms.length !== 3 ? "SMOKE-TEST FEHLGESCHLAGEN" : "SMOKE-TEST OK");
process.exit(bad || forms.length !== 3 ? 1 : 0);
