// Rauchtest für Phase 2 von v0.19.0 (T-096, T-117, T-120, T-121, T-122, T-123, T-127) mit DOM-Attrappe (kein echter Browser).
// Aufruf: node tests/panel_smoke/phase2_smoke.mjs <panel.js> <daten.json>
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

// ---- T-096/T-120: jede Tabelle liegt in genau einem Scrollbereich mit Kopfzeile; Knopf "Tabelle groß anzeigen" nur bei großen Tabellen
for (const tab of ["overview", "month", "bookings", "tax", "items", "depot", "accounts", "import", "tools"]) {
  el._tab = tab; el.render();
  const h = shadow.innerHTML, n = (h.match(/<table/g) || []).length, w = (h.match(/<div class="scroll"><table><thead>/g) || []).length;
  must(n === w, `Reiter ${tab}: ${n} Tabellen, davon ${w} im Scrollbereich`);
  must(!/style="[^"]*overflow:auto/.test(h), `Reiter ${tab}: kein eigener overflow-Bereich mehr`);
}
const cssM = /const CSS = `([\s\S]*?)`;\n/.exec(fs.readFileSync(panelPath, "utf-8"));
must(cssM && /\.scroll\{overflow:auto;max-height:var\(--tmax,70vh\)/.test(cssM[1]), "CSS: .scroll scrollt in beide Richtungen mit Höhengrenze");
must(cssM && /\.scroll thead th\{position:sticky;top:0/.test(cssM[1]), "CSS: fixe Kopfzeile");

// ---- T-122/T-161: Umsätze-Reiter: Reihenfolge Gegenseite, Verwendungszweck, Betrag, Kategorie, Aktionen, Herkunft; gekürzte Spalten mit Tooltip
el._tab = "bookings"; el._bfilter = "all"; el._month = Object.values(data.bookings)[0].date.slice(0, 7); el.render();
{
  const h = shadow.innerHTML, ths = [...h.matchAll(/<th class="([^"]*)"[^>]*>([^<]*)/g)].map((m) => m[2].replace(/ [▲▼]$/, ""));
  const idx = (t) => ths.indexOf(t);
  must(idx("Gegenseite / Beschreibung") > -1 && idx("Verwendungszweck") === idx("Gegenseite / Beschreibung") + 1 && idx("Verwendungszweck") < idx("Betrag") && idx("Betrag") < idx("Kategorie / Posten") && idx("Kategorie / Posten") < idx("Herkunft"), "Umsätze: Spaltenfolge (T-161: Verwendungszweck direkt hinter der Gegenseite) " + ths.join("|"));
  must(/<td class="cut" title="[^"]+">/.test(h), "Umsätze: gekürzte Zelle mit Tooltip");
  must(/class="act actw"/.test(h) && h.includes('data-act="booking-edit"'), "Umsätze: Aktionsspalte vorhanden");
  must(h.includes('data-tw="bookings"') && h.includes('data-act="tw-big"'), "Umsätze: Knopf Tabelle groß anzeigen");
}
// Regeln und Positionen: Knopf und Spaltenfolge
el._tab = "tools"; el.render(); must(shadow.innerHTML.includes('data-tw="rules"'), "Regeln: Knopf groß");
el._tab = "depot"; el.render();
{
  const h = shadow.innerHTML, ths = [...h.matchAll(/<th class="([^"]*)"[^>]*>([^<]*)/g)].map((m) => m[2]);
  const pos = ths.slice(ths.indexOf("Stück") - 3, ths.indexOf("Stück") + 12);
  must(h.includes('data-tw="positions"'), "Positionen: Knopf groß");
  must(ths.indexOf("Wert") < ths.indexOf("ISIN") && ths.indexOf("G/V gesamt") < ths.indexOf("ISIN"), "Positionen: ISIN rechts hinter den wichtigen Zahlen " + pos.join("|"));
  // Datenzeilen haben je Spalte eine Zelle
  const tb = h.slice(h.indexOf("<h2>Positionen</h2>"));
  const thead = tb.slice(0, tb.indexOf("</thead>")), cols = (thead.match(/<th /g) || []).length;
  const firstRow = tb.slice(tb.indexOf("<tbody>"), tb.indexOf("</tr>", tb.indexOf("<tbody>"))), cells = (firstRow.match(/<td/g) || []).length;
  must(cols === cells, `Positionen: ${cols} Kopfzellen, ${cells} Zellen in der ersten Zeile`);
}
el._tab = "accounts"; el.render();
{ const h = shadow.innerHTML, ths = [...h.matchAll(/<th class="([^"]*)"[^>]*>([^<]*)/g)].map((m) => m[2]);
  must(ths.indexOf("Stand") < ths.indexOf("Bank") && h.includes('data-tw="accounts"'), "Konten: Stand links, Bank rechts " + ths.join("|"));
  const tb = h.slice(h.indexOf("<tbody>")), cells = (tb.slice(0, tb.indexOf("</tr>")).match(/<td/g) || []).length;
  must(cells === ths.length, `Konten: ${ths.length} Kopfzellen, ${cells} Zellen`); }

// ---- T-123: Groß-Schalter je Fenster mit lokaler Ablage; Normalgröße ohne Ablage
{
  const tbl = '<div class="scroll"><table><thead><tr><th>A</th></tr></thead><tbody><tr><td>x</td></tr></tbody></table></div>';
  const w1 = Cls.prototype.showInfo.call(el, "Testfenster: Teil", tbl);
  must(w1._h.includes('data-bigtoggle') && w1._h.includes(">Groß<") && !w1._h.includes("modal imp big"), "Fenster mit Tabelle: Knopf Groß, zunächst normal");
  w1.l.click({ target: { hasAttribute: (a) => a === "data-bigtoggle", textContent: "" } });
  must(store["fc_big:Testfenster"] === "1" && w1.modal.classList.has("big"), "Groß wird umgeschaltet und gemerkt");
  const w2 = Cls.prototype.showInfo.call(el, "Testfenster: anderer Zusatz", tbl);
  must(w2._h.includes("modal imp big") && w2._h.includes(">Normal<"), "Wahl gilt beim nächsten Öffnen (Schlüssel ohne Zusatz)");
  w2.l.click({ target: { hasAttribute: (a) => a === "data-bigtoggle", textContent: "" } });
  must(!("fc_big:Testfenster" in store), "Zurückstellen löscht die Wahl");
  storageBroken = true;
  let ok = true; try { const w3 = Cls.prototype.showInfo.call(el, "Testfenster", tbl); w3.l.click({ target: { hasAttribute: (a) => a === "data-bigtoggle", textContent: "" } }); } catch (e) { ok = false; }
  must(ok, "ohne lokale Ablage kein Fehler"); storageBroken = false;
  const w4 = Cls.prototype.showInfo.call(el, "Ohne Tabelle", "<p>Hallo</p>");
  must(!w4._h.includes("data-bigtoggle"), "Fenster ohne Tabelle: kein Groß-Knopf");
  const w5 = Cls.prototype.showInfo.call(el, "Kompakt", tbl, "", "cmp");
  must(!w5._h.includes("data-bigtoggle") && w5._h.includes("modal cmp"), "Kompaktes Fenster: schmal, kein Groß-Knopf");
  must(w1.hasAttribute("data-esc"), "Anzeigefenster sind für Esc markiert");
}
// Esc: schließt das oberste Anzeigefenster, nie ein Formular; sonst die große Tabelle
{
  let clicked = 0; const e1 = { key: "Escape", preventDefault() {} };
  overlays = [{ hasAttribute: (a) => a === "data-esc", querySelector: () => ({ click() { clicked++; } }) }];
  el._onEsc(e1); must(clicked === 1, "Esc klickt Schließen des obersten Fensters");
  overlays = [{ hasAttribute: () => true, querySelector: () => ({ click() { clicked += 10; } }) }, { hasAttribute: () => false, querySelector: () => ({ click() { clicked += 100; } }) }];
  el._onEsc(e1); must(clicked === 1, "Esc schließt kein Formular und kein Fenster unter einem Formular");
  overlays = []; el._twFull = "bookings"; tws = [{ dataset: { tw: "bookings" }, classList: mkClassList([]), querySelector: () => ({ textContent: "" }) }];
  el._onEsc(e1); must(el._twFull === null && !tws[0].classList.has("full"), "Esc stellt die große Tabelle zurück");
  el._onEsc({ key: "a", preventDefault() {} });
  // Knopf im Reiter schaltet um
  const btnEl = { textContent: "" }; tws[0].querySelector = () => btnEl;
  el.do_tw_big("bookings"); must(el._twFull === "bookings" && tws[0].classList.has("full") && btnEl.textContent === "Verkleinern", "Tabelle groß anzeigen");
  el.do_tw_big("bookings"); must(el._twFull === null && !tws[0].classList.has("full") && btnEl.textContent === "Tabelle groß anzeigen", "erneuter Klick stellt zurück");
  tws = [];
}
// Bildlauf je Tabelle wird gemerkt
{
  const mk = (l, t) => ({ scrollLeft: l, scrollTop: t });
  const root = { scrollTop: 5, querySelectorAll: () => [mk(3, 7), mk(0, 9)] };
  const snap = el.scrollSnap(root); const fresh = { scrollTop: 0, qs: [mk(0, 0), mk(0, 0)], querySelectorAll() { return this.qs; } };
  el.scrollRestore(fresh, snap);
  must(fresh.scrollTop === 5 && fresh.qs[0].scrollLeft === 3 && fresh.qs[0].scrollTop === 7 && fresh.qs[1].scrollTop === 9, "Bildlauf (beide Richtungen, je Tabelle) wird wiederhergestellt");
  must(el.scrollSnap(null) === null, "ohne Fenster kein Bildlauf");
}

// ---- T-121 und T-122: Offene Umsätze mit Jahr/Monat-Filter
{
  const D = el.D, keep = D.bookings;
  const cat = Object.keys(D.categories)[0];
  const mk = (id, date, amt) => [id, { date, amount: amt, counterparty: "Gegen " + id, purpose: "Zweck " + id, category: null, own_account: null, source: "bank", kind: "normal", locked: false, splits: [] }];
  D.bookings = Object.fromEntries([mk("o1", "2026-03-05", -10), mk("o2", "2026-04-05", -20), mk("o3", "2025-12-30", -30), mk("o4", "2025-01-02", 40), mk("o5", "2024-06-06", -5)]);
  let shown = null; const keepInfo = el.showInfo;
  el.showInfo = (t, html, right, cls) => { shown = { t, html, right, cls }; return { classList: { add() {} }, querySelectorAll: () => [], scrollTop: 0 }; };
  el._op = null; el.do_open_list();
  let h = shown.html;
  must(h.includes("5 von 5 offenen Umsätzen"), "ohne Filter alle");
  const yrs = [...h.matchAll(/<option value="(20\d\d)"/g)].map((m) => m[1]);
  must(yrs.join(",") === "2026,2025,2024", "Jahre absteigend, nur mit offenen Umsätzen: " + yrs);
  must(!h.includes('data-k="month"'), "Monat nur bei gewähltem Jahr");
  el._op.year = "2025"; el.renderOpenList(); h = shown.html;
  must(h.includes("2 von 5 offenen Umsätzen (gefiltert)") && h.includes('data-k="month"'), "Jahr 2025: Zähler und Monatsfeld");
  must(h.includes("Gegen o3") && h.includes("Gegen o4") && !h.includes("Gegen o1") && !h.includes("Gegen o5"), "Jahr 2025: nur diese Umsätze in der Liste");
  el._op.month = "12"; el.renderOpenList(); h = shown.html;
  must(h.includes("1 von 5 offenen Umsätzen (gefiltert)") && h.includes("Gegen o3") && !h.includes("Gegen o4"), "Dezember 2025: ein Umsatz");
  el._op.month = ""; el.do_opn_selall();
  must([...el._op.sel].sort().join(",") === "o3,o4", "Alle gefilterten markiert nur das Jahr: " + [...el._op.sel]);
  el._op.group = true; el._op.sel = new Set(); el.renderOpenList(); h = shown.html;
  must(el._opGroups.length === 2 && h.includes("Häufigste Gegenseiten") && !h.includes("Gegen o1"), "Gegenseiten-Übersicht nur aus dem Jahr");
  // Blättern/Zuweisen: Wahl bleibt; Jahr ohne offene Umsätze fällt auf Alle zurück
  el._op.group = false; el.do_opn_next(); must(el._op.year === "2025", "Jahr bleibt beim Blättern");
  el._op.page = 0; D.bookings = Object.fromEntries([mk("o1", "2026-03-05", -10)]); el.renderOpenList();
  must(el._op.year === "" && shown.html.includes("1 von 1 offenen Umsätzen"), "Jahr ohne offene Umsätze fällt auf Alle zurück");
  // Spalten: Kategorie vor Konto und Verwendungszweck
  const hh = shown.html, ths = [...hh.matchAll(/<th class="([^"]*)"[^>]*>([^<]*)/g)].map((m) => m[2]);
  must(ths.indexOf("Kategorie") < ths.indexOf("Konto") && ths.indexOf("Konto") < ths.indexOf("Verwendungszweck") && ths.indexOf("Betrag") < ths.indexOf("Kategorie"), "Offene Umsätze: Entscheidungsfeld links " + ths.join("|"));
  must(/<td class="cut" title="Gegen o1">/.test(hh), "Offene Umsätze: Gegenseite gekürzt mit Tooltip");
  D.bookings = keep; el.showInfo = keepInfo;
}

// ---- T-127: Importknopf auch ohne neue Umsätze, wenn Kontostände zu setzen sind
{
  let shown = null; const keepInfo = el.showInfo, keepCall = el.call, keepAsk = ctx.confirm;
  el.showInfo = (t, html, right, cls) => { shown = { t, html, right: right || "", cls }; return { classList: { add() {} }, querySelectorAll: () => [], scrollTop: 0 }; };
  const base = { neu: 0, duplikate: 12, konto_ergaenzt: 0, konten: [{ datei: "a.pdf", anzahl: 12, account: "a1", how: "gewaehlt" }], ohne_konto: [], vorschlaege: [], moegliche: [], moegliche_dubletten: 0 };
  const run = async (dry, setBal) => {
    el._up = { statements: [{ datei: "a.pdf", von: "2026-01-01", bis: "2026-01-31", anzahl: 12 }] }; el._impAcc = {}; el._impSel = new Set(); el._impSetBal = setBal; el._sugCat = {};
    el.call = async () => dry; await el.renderImportDry();
  };
  await run({ ...base, staende: [{ account: "a1", konto: "Giro", date: "2026-01-31", value: 100, prev: null }], staende_zu_setzen: 1, staende_setzen: true }, true);
  must(shown.right.includes("Kontostände übernehmen") && shown.right.includes('data-act="bimport-real"') && !shown.right.includes("Jetzt importieren"), "neuer Stand ohne neue Umsätze: Knopf Kontostände übernehmen");
  must(shown.html.includes("Keine neuen Umsätze, aber 1 Kontostände zu setzen."), "Hinweis zur Lage");
  await run({ ...base, staende: [{ account: "a1", konto: "Giro", date: "2026-01-31", value: 100, prev: 90 }], staende_zu_setzen: 1, staende_setzen: true }, true);
  must(shown.right.includes("Kontostände übernehmen"), "abweichender Stand: Knopf");
  await run({ ...base, staende: [{ account: "a1", konto: "Giro", date: "2026-01-31", value: 100, prev: 100 }], staende_zu_setzen: 0, staende_setzen: true }, true);
  must(shown.right === "" && shown.html.includes("Die Stände sind schon vorhanden."), "gleicher Stand: kein Knopf, Hinweis");
  await run({ ...base, staende: [], staende_zu_setzen: 0 }, false);
  must(shown.right === "", "ohne Kontostand setzen: kein Knopf bei nur Duplikaten");
  await run({ ...base, neu: 3, staende: [], staende_zu_setzen: 0 }, false);
  must(shown.right.includes("Jetzt importieren"), "mit neuen Umsätzen unverändert: Jetzt importieren");
  // Knopf sendet set_balances und dry_run false; kein Import-Fehler ohne neue Umsätze
  const sent = []; await run({ ...base, staende: [{ account: "a1", konto: "Giro", date: "2026-01-31", value: 100, prev: null }], staende_zu_setzen: 1 }, true);
  el.call = async (s, d) => { sent.push([s, d]); return { neu: 0, duplikate: 12, staende_setzen: true, staende_zu_setzen: 1, staende: [{}], dateien: ["a.pdf"], luecken: [{ datei: "a.pdf", von: "2026-02-01", bis: "2026-02-28" }], moegliche_dubletten: 2, dateien_uebersprungen: [{ datei: "x.pdf", grund: "unlesbar" }] }; };
  let q = ""; ctx.confirm = (m) => { q = m; return true; };
  await el.do_bimport_real("");
  must(sent.length === 1 && sent[0][0] === "import_bookings" && sent[0][1].dry_run === false && sent[0][1].set_balances === true, "Import mit set_balances: " + JSON.stringify(sent));
  must(/Kontostände jetzt eintragen/.test(q), "Rückfrage passend zur Lage");
  // ---- T-117: Ergebnis kompakt, Details eingeklappt, Warnungen sichtbar
  must(shown.t === "Import erfolgreich" && shown.cls === "cmp", "Ergebnisfenster: kompakte Klasse");
  const rh = shown.html, dpos = rh.indexOf('<details class="impdet">');
  must(dpos > -1 && !/<details class="impdet" open/.test(rh), "Details eingeklappt");
  for (const t of ["0 neue Umsätze importiert.", "1 Kontostände gesetzt.", "2 mögliche Dubletten bitte prüfen", "Lücke zwischen", "1 Datei(en) wurden nicht gelesen und übersprungen", "1 Datei(en) verarbeitet."]) must(rh.indexOf(t) > -1 && rh.indexOf(t) < dpos, `Ergebnisfenster: "${t}" steht vor den Details`);
  must(/<div class="err">[^<]*mögliche Dubletten/.test(rh), "Warnung hervorgehoben (err)");
  el.showInfo = keepInfo; el.call = keepCall; ctx.confirm = keepAsk;
}
// CSS: kompaktes Fenster schmal, mit Details breit; Groß-Modus
must(cssM && /\.modal\.cmp\{width:min\(520px,100%\)\}\.modal\.cmp:has\(details\[open\]\)\{width:min\(980px,100%\)\}/.test(cssM[1]), "CSS: kompakt und aufgeklappt");
must(cssM && /\.modal\.big\{width:100%/.test(cssM[1]) && /\.tw\.full\{position:fixed/.test(cssM[1]), "CSS: Großmodus für Fenster und Tabellen");

console.log(bad ? `PHASE2-RAUCHTEST FEHLGESCHLAGEN (${bad})` : "PHASE2-RAUCHTEST OK");
process.exit(bad ? 1 : 0);
