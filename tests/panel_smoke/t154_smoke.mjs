// Rauchtest für T-154: kompakte Dashboard-Vorlage (Mushroom) erzeugt gültiges YAML mit den richtigen Sensoren und Kategorien.
// Aufruf: node tests/panel_smoke/t154_smoke.mjs <panel.js> [<ausgabe.yaml>]
import fs from "node:fs";
import vm from "node:vm";

const [, , panelPath, outPath] = process.argv;
let Cls = null;
const shadow = { innerHTML: "", addEventListener() {}, appendChild() {}, querySelector: () => null, querySelectorAll: () => [] };
class HTMLElement { attachShadow() { this.shadowRoot = shadow; return shadow; } }
const ctx = {
  HTMLElement, customElements: { get: () => undefined, define: (_n, c) => { Cls = c; } }, Intl, console, setTimeout, TextDecoder,
  localStorage: { getItem: () => null, setItem() {}, removeItem() {} },
  document: { body: { appendChild() {} }, addEventListener() {}, removeEventListener() {}, createElement: () => ({}) },
  URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} }, confirm: () => true, FormData: class {},
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(panelPath, "utf-8"), ctx);
let bad = 0;
const must = (c, m) => { if (!c) { bad++; console.log("FEHLER:", m); } };

const keys = ["plan_expense", "actual_expense", "plan_provision", "actual_provision", "variable_expense", "portfolio_gain_all", "portfolio_month_gain", "item_alert_count", "pending_confirm", "price_date"];
const entities = {}; keys.forEach((k) => { entities[`sensor.finanzcheck_${k}_x`] = { platform: "finanzcheck", translation_key: k }; });
const mk = (lang) => {
  const el = new Cls();
  el._hass = { entities, language: lang };
  el._data = {
    categories: { c1: { name: "Versicherungen", direction: "expense" }, c2: { name: "Sparen", direction: "saving" }, c3: { name: "Gehalt", direction: "income" }, c4: { name: "Lebensmittel", direction: "expense" } },
    items: { i1: { category: "c1", direction: "expense" }, i2: { category: "c2", direction: "saving" }, i3: { category: "c3", direction: "income" }, i4: { category: "c1", direction: "expense", archived: true } },
    depots: { d1: { name: "Depot A", number: "123456" }, d2: { name: "Alt", archived: true } },
  };
  return el;
};
const de = mk("de").dashboardCompactYaml();
must(de.missing.length === 0, "alle Sensoren gefunden: " + de.missing);
must(de.yaml.includes("sensor.finanzcheck_actual_provision_x"), "Sparen/Vorsorge Ist ist enthalten");
must(de.yaml.includes("sensor.finanzcheck_portfolio_month_gain_x"), "Depot-Monatsergebnis ist enthalten");
must(/exclude:\n\s+- Sparen\n\s+- Versicherungen/.test(de.yaml), "exclude = Kategorien mit Posten (Ausgabe/Sparen/Vorsorge), ohne Einkommen");
must(!de.yaml.includes("Gehalt"), "Einkommens-Kategorie nicht in den Fixkosten");
must(de.yaml.includes("finanzcheck:depotgainall_d1") && !de.yaml.includes("depotgainall_d2"), "nur aktive Depots");
must(de.yaml.includes(".replace(',', '#')"), "deutsche Zahlenschreibweise");
const en = mk("en").dashboardCompactYaml();
must(!en.yaml.includes(".replace(',', '#')"), "englisch ohne Komma-Tausch");
must(de.yaml.includes("custom:finanzcheck-gain-card"), "Gewinnkarte (T-157) ist in der kompakten Vorlage");
must(mk("de").dashboardYaml().yaml.includes("custom:finanzcheck-gain-card"), "Gewinnkarte (T-157) ist in der Standard-Vorlage");
const none = mk("de"); none._data.items = {}; const e2 = none.dashboardCompactYaml();
must(!e2.yaml.includes("exclude") && !e2.yaml.includes("include"), "ohne Posten keine include/exclude-Listen");
if (outPath) fs.writeFileSync(outPath, de.yaml);
console.log(bad ? `${bad} Fehler` : "OK");
process.exit(bad ? 1 : 0);
