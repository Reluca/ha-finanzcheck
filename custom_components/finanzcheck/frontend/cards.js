/* FinanzCheck – eigene Dashboard-Karte "finanzcheck-month-card": Ausgaben nach Kategorie, Monat für Monat zum Blättern.
 *
 * Einbindung in einer Ansicht (wird von der Integration automatisch geladen, keine Ressource nötig):
 *   - type: custom:finanzcheck-month-card
 *     title: Laufende Ausgaben pro Monat nach Kategorie
 *     include: [Lebensmittel, Drogerie]        # optional: nur diese Kategorien
 *     exclude: [Versicherungen, Energie]       # optional: diese Kategorien weglassen
 *
 * Die Daten kommen über den Websocket-Befehl "finanzcheck/month_categories" (nur für Admins).
 */
const fold = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").trim();
/* Texte: Deutsch ist die Quelle; für jede andere Sprache gibt es unten die englische Fassung (EN). */
let LANG = typeof navigator !== "undefined" && !/^de/i.test(navigator.language || "de") ? "en" : "de";  // vor dem ersten Laden: Browsersprache
const EN = {
  "Ausgaben nach Kategorie": "Spending by category", "Lade …": "Loading …", "Vormonat": "Previous month", "Nächster Monat": "Next month", "Aktueller Monat": "Current month", "Heute": "Today",
  "Summe:": "Total:", "Keine Ausgaben in diesem Monat.": "No expenses this month.", "Für dich nicht freigegeben": "Not available to you", "Daten konnten nicht geladen werden": "Data could not be loaded",
  "Konfiguration fehlt": "Configuration missing", "Ausgaben nach Kategorie pro Monat, mit Blättern durch die Monate": "Expenses by category per month, with paging through the months",
  "FinanzCheck Monatskarte": "FinanzCheck month card",
};
const tx = (de) => (LANG === "de" ? de : EN[de] || de);
let LOCALE = "de-DE", eurFmt = new Intl.NumberFormat(LOCALE, { style: "currency", currency: "EUR" });
const setFormat = (lang, cur) => {  // Sprache des Benutzers, Währung von Home Assistant
  LANG = String(lang || "de").toLowerCase().startsWith("de") ? "de" : "en";
  try { LOCALE = new Intl.NumberFormat(lang || "de").resolvedOptions().locale; } catch (e) { LOCALE = "de-DE"; }
  try { eurFmt = new Intl.NumberFormat(LOCALE, { style: "currency", currency: cur || "EUR" }); }
  catch (e) { eurFmt = new Intl.NumberFormat(LOCALE, { style: "currency", currency: "EUR" }); }
};
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pad = (n) => String(n).padStart(2, "0");
const ymNow = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}`; };
const monthLabel = (ym) => { const [y, m] = ym.split("-").map(Number); return new Date(y, m - 1, 1).toLocaleDateString(LOCALE, { month: "long", year: "numeric" }); };
const shift = (ym, delta) => { const [y, m] = ym.split("-").map(Number); const t = new Date(y, m - 1 + delta, 1); return `${t.getFullYear()}-${pad(t.getMonth() + 1)}`; };

const CSS = `
ha-card{padding:12px 16px 14px}
.title{font-size:16px;font-weight:500;margin-bottom:6px}
.nav{display:flex;align-items:center;gap:6px;margin:4px 0 8px}
.nav .month{flex:1;text-align:center;font-weight:600;text-transform:capitalize}
button{border:1px solid var(--divider-color);background:var(--card-background-color);color:var(--primary-text-color);border-radius:8px;padding:4px 10px;cursor:pointer;font:inherit;font-size:13px}
button:hover{border-color:var(--primary-color)}button[disabled]{opacity:.4;cursor:default}
.total{font-size:13px;color:var(--secondary-text-color);margin:2px 0 8px}.total b{color:var(--primary-text-color)}
.row{display:grid;grid-template-columns:minmax(110px,36%) 1fr auto;gap:8px;align-items:center;font-size:13px;margin:5px 0}
.track{height:14px;border-radius:7px;background:var(--divider-color);overflow:hidden}.bar{height:100%;border-radius:7px;background:var(--primary-color)}
.val{text-align:right;white-space:nowrap}.pct{color:var(--secondary-text-color);font-size:11px;margin-left:4px}
.muted{color:var(--secondary-text-color);font-size:13px;padding:8px 0}.err{color:var(--error-color,#c62828);font-size:13px;padding:8px 0}`;

class FinanzCheckMonthCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = { title: "Ausgaben nach Kategorie", include: null, exclude: [] };
    this._data = null; this._month = null; this._error = null; this._loading = false;
    this.shadowRoot.addEventListener("click", (e) => {
      const b = e.target.closest("[data-nav]");
      if (b && !b.disabled) this.nav(b.dataset.nav);
    });
  }
  setConfig(config) {
    if (!config) throw new Error(tx("Konfiguration fehlt"));
    this._config = { title: "Ausgaben nach Kategorie", include: null, exclude: [], ...config };
    this._config.include = config.include ? config.include.map(fold) : null;
    this._config.exclude = (config.exclude || []).map(fold);
    this.render();
  }
  set hass(h) {
    const first = !this._hass;
    this._hass = h;
    if (first) this.load(this._month);
  }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: 12, min_columns: 6 }; }
  static getStubConfig() { return { title: "Ausgaben nach Kategorie" }; }

  async load(month) {
    if (!this._hass) return;
    this._loading = true; this._error = null;
    try {
      const res = await this._hass.callWS({ type: "finanzcheck/month_categories", ...(month ? { month } : {}) });
      this._data = res; this._month = res.month;
      setFormat(this._hass.locale?.language || this._hass.language, res.currency);
    } catch (e) {
      this._error = e && (e.message || e.code) ? (e.code === "unauthorized" ? tx("Für dich nicht freigegeben") : e.message || e.code) : tx("Daten konnten nicht geladen werden");
    }
    this._loading = false;
    this.render();
  }
  nav(dir) {
    const base = this._month || ymNow();
    const target = dir === "prev" ? shift(base, -1) : dir === "next" ? shift(base, 1) : ymNow();
    return this.load(target);
  }
  visible() {
    const { include, exclude } = this._config;
    return ((this._data && this._data.categories) || []).filter((c) => {
      const n = fold(c.name);
      return (!include || include.includes(n)) && !exclude.includes(n) && c.value !== 0;
    });
  }
  render() {
    const c = this._config;
    let body;
    if (this._error) body = `<div class="err">${esc(this._error)}</div>`;
    else if (!this._data) body = `<div class="muted">${tx("Lade …")}</div>`;
    else {
      const rows = this.visible().sort((a, b) => b.value - a.value);
      const total = rows.reduce((s, r) => s + r.value, 0), max = Math.max(...rows.map((r) => Math.abs(r.value)), 1);
      body = `<div class="nav"><button data-nav="prev" title="${tx("Vormonat")}">◀</button><div class="month">${esc(monthLabel(this._month))}</div>
        <button data-nav="next" title="${tx("Nächster Monat")}">▶</button><button data-nav="now" title="${tx("Aktueller Monat")}">${tx("Heute")}</button></div>
        <div class="total">${tx("Summe:")} <b>${esc(eurFmt.format(total))}</b></div>
        ${rows.length ? rows.map((r) => `<div class="row"><div>${esc(r.name)}</div><div class="track"><div class="bar" style="width:${Math.max(2, Math.round((Math.abs(r.value) / max) * 100))}%"></div></div>
          <div class="val">${esc(eurFmt.format(r.value))}<span class="pct">${total ? Math.round((r.value / total) * 100) : 0} %</span></div></div>`).join("")
          : `<div class="muted">${tx("Keine Ausgaben in diesem Monat.")}</div>`}`;
    }
    this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card><div class="title">${esc(c.title === "Ausgaben nach Kategorie" ? tx(c.title) : c.title)}</div>${body}</ha-card>`;
  }
}

if (!customElements.get("finanzcheck-month-card")) customElements.define("finanzcheck-month-card", FinanzCheckMonthCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "finanzcheck-month-card", name: tx("FinanzCheck Monatskarte"), description: tx("Ausgaben nach Kategorie pro Monat, mit Blättern durch die Monate") });
