// Rauchtest der Dashboard-Karte "finanzcheck-gain-card" (T-157) mit DOM-Attrappe.
// Aufruf: node tests/panel_smoke/t157_smoke.mjs <cards.js>
import fs from "node:fs";
import vm from "node:vm";

const shadow = { innerHTML: "", listeners: {}, addEventListener(t, f) { this.listeners[t] = f; } };
let Cls = null;
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const store = {};
const ctx = { HTMLElement, customElements: { get: () => undefined, define: (n, c) => { if (n === "finanzcheck-gain-card") Cls = c; } }, Intl, console,
  window: { customCards: [] }, localStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = v; } } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[2], "utf-8"), ctx);
if (!Cls) throw new Error("Gewinnkarte nicht registriert");
let bad = 0;
const fail = (m) => { bad++; console.log("FEHLER:", m); };
if (!ctx.window.customCards.some((c) => c.type === "finanzcheck-gain-card")) fail("nicht im Karten-Katalog");

const rowsOf = (n, start) => Array.from({ length: n }, (_, i) => ({ start: `${start}-${String(i + 1).padStart(2, "0")}-01`, end: `${start}-${String(i + 1).padStart(2, "0")}-28`, gain: 100 * (i + 1), delta: i % 2 ? -50 : 100, partial: i === n - 1 }));
const positions = [
  { id: "a", name: "Fonds A", last_price_date: "2026-12-08", kinds: { week: rowsOf(4, "2026-10"), month: rowsOf(6, "2026"), quarter: rowsOf(3, "2026"), year: rowsOf(2, "2025") } },
  { id: "b", name: "Aktie B", last_price_date: null, kinds: { week: [], month: [], quarter: [], year: [] } },
];
const calls = [];
const mk = (cfg, hass) => { const c = new Cls(); c.setConfig(cfg); c.hass = hass; return c; };
const hassDe = { language: "de", locale: { language: "de" }, callWS: async (m) => { calls.push(m); return { currency: "EUR", today: "2026-12-09", positions }; } };

let card = mk({ title: "Gewinn/Verlust je Anlage", period: "quarter" }, hassDe);
await new Promise((r) => setTimeout(r, 5));
let html = shadow.innerHTML;
if (calls[0]?.type !== "finanzcheck/gain") fail("Abruf nutzt den falschen Befehl: " + JSON.stringify(calls[0]));
if (!html.includes("Fonds A") || !html.includes("Aktie B")) fail("Anlagen fehlen");
if (!html.includes("Quartal") || !html.includes("Woche") || !html.includes("Jahr")) fail("Umschalter fehlt");
if (!/class="on"[^>]*>Quartal/.test(html) && !/data-kind="quarter" class="on"/.test(html)) fail("period: quarter wird nicht als Start genutzt");
if (!html.includes("<svg") || !html.includes("Q1/26")) fail("Diagramm mit Quartalsbeschriftung fehlt");
if (!html.includes("Noch keine Zeiträume")) fail("Anlage ohne Zeiträume nicht erklärt");
if (!/€/.test(html)) fail("Währung fehlt");

// Umschalten merkt sich die Wahl
card.setKind("week");
if (store.finanzcheck_gain_period !== "week" || !shadow.innerHTML.includes("KW ")) fail("Wochenansicht oder Merken fehlt");

// include / exclude
card = mk({ include: ["fonds"] }, hassDe); await new Promise((r) => setTimeout(r, 5));
if (!shadow.innerHTML.includes("Fonds A") || shadow.innerHTML.includes("Aktie B")) fail("include wirkt nicht");
card = mk({ exclude: ["fonds"] }, hassDe); await new Promise((r) => setTimeout(r, 5));
if (shadow.innerHTML.includes("Fonds A") || !shadow.innerHTML.includes("Aktie B")) fail("exclude wirkt nicht");

// englisch und USD
card = mk({ period: "month" }, { language: "en", locale: { language: "en" }, callWS: async () => ({ currency: "USD", today: "2026-12-09", positions }) });
await new Promise((r) => setTimeout(r, 5));
if (!shadow.innerHTML.includes("Month") || !shadow.innerHTML.includes("$") || shadow.innerHTML.includes("Gesamt seit")) fail("englische/USD-Darstellung fehlt");

// Fehler und Leerzustand
card = mk({}, { language: "de", callWS: async () => { throw { code: "unauthorized", message: "Unauthorized" }; } }); await new Promise((r) => setTimeout(r, 5));
if (!shadow.innerHTML.includes("nicht freigegeben")) fail("Fehlermeldung für nicht freigegebene Benutzer fehlt");
card = mk({}, { callWS: async () => ({ currency: "EUR", today: "2026-12-09", positions: [] }) }); await new Promise((r) => setTimeout(r, 5));
if (!shadow.innerHTML.includes("Keine Anlagen mit Buchungen")) fail("Leerzustand fehlt");

console.log(bad ? "GEWINNKARTEN-TEST FEHLGESCHLAGEN" : "GEWINNKARTEN-TEST OK");
process.exit(bad ? 1 : 0);
