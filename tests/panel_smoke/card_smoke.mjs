// Rauchtest der Dashboard-Karte "finanzcheck-month-card" mit DOM-Attrappe.
// Aufruf: node tests/panel_smoke/card_smoke.mjs <cards.js>
import fs from "node:fs";
import vm from "node:vm";

const shadow = { innerHTML: "", listeners: {}, addEventListener(t, f) { this.listeners[t] = f; } };
let Cls = null;
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const ctx = { HTMLElement, customElements: { get: () => undefined, define: (n, c) => { if (n === "finanzcheck-month-card") Cls = c; } }, Intl, console, window: { customCards: [] } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[2], "utf-8"), ctx);
if (!Cls) throw new Error("Karte nicht registriert");
let bad = 0;
const fail = (m) => { bad++; console.log("FEHLER:", m); };
if (!ctx.window.customCards.some((c) => c.type === "finanzcheck-month-card")) fail("nicht im Karten-Katalog");

const calls = [];
const data = { "2026-10": [{ name: "Lebensmittel", value: 400 }, { name: "Versicherungen", value: 900 }, { name: "Drogerie", value: 60.5 }],
               "2026-11": [{ name: "Lebensmittel", value: 123.56 }, { name: "Energie", value: 156 }] };
const card = new Cls();
card.setConfig({ title: "Laufende Ausgaben", exclude: ["Versicherungen", "Energie"] });
card.hass = { callWS: async (m) => { calls.push(m); const month = m.month || "2026-10"; return { month, months: ["2026-10", "2026-11"], categories: data[month] || [] }; } };
await new Promise((r) => setTimeout(r, 5));
let html = shadow.innerHTML;
if (!html.includes("Laufende Ausgaben") || !html.includes("Lebensmittel") || !html.includes("Drogerie")) fail("Oktober: Kategorien fehlen");
if (html.includes("Versicherungen")) fail("exclude wirkt nicht");
if (!html.includes("Oktober 2026")) fail("Monatsname fehlt");
if (!/460,50/.test(html)) fail("Summe falsch: " + (html.match(/Summe:[^<]*<b>[^<]*/) || [""])[0]);
{
  const c2 = new Cls(); c2.setConfig({ title: "Spending" });
  c2.hass = { language: "en", locale: { language: "en" }, callWS: async () => ({ month: "2026-10", months: ["2026-10"], currency: "USD", categories: [{ name: "Food", value: 1234.5 }] }) };
  await new Promise((r) => setTimeout(r, 5));
  if (!shadow.innerHTML.includes("$1,234.50") || !shadow.innerHTML.includes("October 2026") || !shadow.innerHTML.includes("Total:") || !shadow.innerHTML.includes('title="Previous month"') || shadow.innerHTML.includes("Summe")) fail("Karte: USD/englisch nicht angezeigt: " + (shadow.innerHTML.match(/Summe:[^<]*<b>[^<]*/) || [""])[0]);
  c2.hass = { callWS: async () => ({ month: "2026-10", months: ["2026-10"], categories: [] }) };
  card.load("2026-10"); await new Promise((r) => setTimeout(r, 5));
}
if (calls[0].type !== "finanzcheck/month_categories" || "month" in calls[0]) fail("erster Abruf ohne Monat erwartet");

await card.nav("next");
html = shadow.innerHTML;
if (!html.includes("November 2026") || !html.includes("Lebensmittel") || html.includes("Drogerie")) fail("Blättern auf November falsch");
if (calls[calls.length - 1].month !== "2026-11") fail("Monat nicht an den Server gegeben: " + JSON.stringify(calls[calls.length - 1]));
await card.nav("prev"); await card.nav("prev");
if (calls[calls.length - 1].month !== "2026-09" || !shadow.innerHTML.includes("Keine Ausgaben")) fail("Leerer Monat nicht dargestellt");
card.setConfig({ title: "Fixkosten", include: ["energie"] });
await card.nav("next"); await card.nav("next");
html = shadow.innerHTML;
if (!html.includes("Energie") || html.includes("Lebensmittel")) fail("include wirkt nicht");
// Fehler (z. B. kein Admin)
const c2 = new Cls();
c2.setConfig({ title: "x" });
c2.hass = { callWS: async () => { throw { code: "unauthorized", message: "Unauthorized" }; } };
await new Promise((r) => setTimeout(r, 5));
if (!shadow.innerHTML.includes("nicht freigegeben")) fail("Fehlermeldung für nicht freigegebene Benutzer fehlt");
console.log("Abrufe:", calls.length);
console.log(bad ? "KARTEN-TEST FEHLGESCHLAGEN" : "KARTEN-TEST OK");
process.exit(bad ? 1 : 0);
