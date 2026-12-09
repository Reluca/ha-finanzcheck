/* FinanzCheck – eigene Dashboard-Karten: "finanzcheck-month-card" (Ausgaben nach Kategorie, Monat für Monat zum Blättern) und
 * "finanzcheck-gain-card" (Gewinn/Verlust je Anlage, Woche/Monat/Quartal/Jahr; Beschreibung ganz unten).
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
  "Gewinn/Verlust je Anlage": "Gain/loss per holding", "Woche": "Week", "Monat": "Month", "Quartal": "Quarter", "Jahr": "Year",
  "Keine Anlagen mit Buchungen.": "No holdings with transactions.", "Gesamt seit Kauf": "Total since purchase", "Summe der gezeigten Zeiträume": "Sum of shown periods",
  "Kurs vom": "Price of", "laufend": "ongoing", "Gewinn/Verlust im Zeitraum": "Gain/loss in period", "Gesamt bis dahin": "Total up to then",
  "FinanzCheck Gewinn/Verlust je Anlage": "FinanzCheck gain/loss per holding", "KW": "CW", "Noch keine Zeiträume": "No periods yet",
  "Gewinn/Verlust je Anlage, umschaltbar Woche, Monat, Quartal, Jahr": "Gain/loss per holding, switchable week, month, quarter, year",
};
const tx = (de) => (LANG === "de" ? de : EN[de] || de);
let LOCALE = "de-DE", CUR = "EUR", eurFmt = new Intl.NumberFormat(LOCALE, { style: "currency", currency: "EUR" });
const setFormat = (lang, cur) => {  // Sprache des Benutzers, Währung von Home Assistant
  LANG = String(lang || "de").toLowerCase().startsWith("de") ? "de" : "en";
  CUR = cur || "EUR";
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

/* Karte "finanzcheck-gain-card" (T-157): Gewinn/Verlust je Anlage, umschaltbar Woche / Monat / Quartal / Jahr.
 *   - type: custom:finanzcheck-gain-card
 *     title: Gewinn/Verlust je Anlage      # optional
 *     period: month                        # optional, Start: week | month | quarter | year (die zuletzt gewählte Ansicht merkt sich der Browser)
 *     count: { week: 26, month: 18, quarter: 12, year: 10 }   # optional, Anzahl Balken
 *     include: [Fonds A]                   # optional: nur diese Anlagen (Teil des Namens)
 *     exclude: [Fonds B]                   # optional: diese Anlagen weglassen
 * Je Anlage ein Diagramm: Balken = Gewinn/Verlust im Zeitraum (Wertänderung, Zukäufe zählen nicht), grün = Gewinn, rot = Verlust.
 * Daten: Websocket-Befehl "finanzcheck/gain" (nur Admins und in FinanzCheck freigegebene Benutzer), nur lesend. */
const GAIN_KINDS = ["week", "month", "quarter", "year"];
const GAIN_LABEL = { week: "Woche", month: "Monat", quarter: "Quartal", year: "Jahr" };
const GAIN_COUNT = { week: 26, month: 18, quarter: 12, year: 10 };
const GAIN_KEY = "finanzcheck_gain_period";
const gainEur = (v, digits = 2) => { try { return new Intl.NumberFormat(LOCALE, { style: "currency", currency: CUR, maximumFractionDigits: digits, minimumFractionDigits: digits }).format(v); } catch (e) { return `${v} ${CUR}`; } };

const isoWeek = (d) => {  // ISO-Kalenderwoche eines Datums
  const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const y0 = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
  return { week: Math.ceil(((t - y0) / 86400000 + 1) / 7), year: t.getUTCFullYear() };
};
const gainLabel = (row, kind) => {
  const [y, m, d] = row.start.split("-").map(Number);
  const dt = new Date(y, m - 1, d);
  if (kind === "week") { const w = isoWeek(dt); return { short: `${tx("KW")} ${w.week}`, long: `${tx("KW")} ${w.week}/${w.year}` }; }
  if (kind === "month") return { short: dt.toLocaleDateString(LOCALE, { month: "short" }) + (m === 1 ? ` ${String(y).slice(2)}` : ""), long: dt.toLocaleDateString(LOCALE, { month: "long", year: "numeric" }) };
  if (kind === "quarter") { const q = Math.floor((m - 1) / 3) + 1; return { short: `Q${q}/${String(y).slice(2)}`, long: `Q${q} ${y}` }; }
  return { short: String(y), long: String(y) };
};
const niceMax = (v) => {  // runde Achsenobergrenze
  if (v <= 0) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  const n = v / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * p;
};

const GAIN_CSS = `
ha-card{padding:12px 16px 14px}
.title{font-size:16px;font-weight:500}
.head{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}.head .title{flex:1;min-width:140px}
.seg{display:inline-flex;border:1px solid var(--divider-color);border-radius:8px;overflow:hidden}
.seg button{border:0;border-right:1px solid var(--divider-color);background:var(--card-background-color);color:var(--primary-text-color);padding:5px 12px;cursor:pointer;font:inherit;font-size:13px}
.seg button:last-child{border-right:0}.seg button.on{background:var(--primary-color);color:var(--text-primary-color,#fff)}
.pos{border-top:1px solid var(--divider-color);padding:10px 0 4px}.pos:first-of-type{border-top:0}
.ph{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}
.pn{font-weight:500}.sub{color:var(--secondary-text-color);font-size:12px}
.good{color:var(--success-color,#2e7d32)}.bad{color:var(--error-color,#c62828)}
svg{width:100%;height:auto;display:block;margin-top:4px}
svg text{fill:var(--secondary-text-color);font-size:10px}
.muted{color:var(--secondary-text-color);font-size:13px;padding:8px 0}.err{color:var(--error-color,#c62828);font-size:13px;padding:8px 0}`;

class FinanzCheckGainCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._data = null; this._error = null; this._loading = false; this._kind = null;
    this.shadowRoot.addEventListener("click", (e) => {
      const b = e.target.closest("[data-kind]");
      if (b) this.setKind(b.dataset.kind);
    });
  }
  setConfig(config) {
    if (!config) throw new Error(tx("Konfiguration fehlt"));
    this._config = { title: "Gewinn/Verlust je Anlage", ...config };
    this._include = (config.include || []).map(fold);
    this._exclude = (config.exclude || []).map(fold);
    if (!this._kind) {
      let saved = null;
      try { saved = localStorage.getItem(GAIN_KEY); } catch (e) { saved = null; }
      this._kind = GAIN_KINDS.includes(config.period) ? config.period : GAIN_KINDS.includes(saved) ? saved : "month";
      if (GAIN_KINDS.includes(saved) && !GAIN_KINDS.includes(config.period)) this._kind = saved;
    }
    this.render();
  }
  set hass(h) {
    const first = !this._hass;
    this._hass = h;
    if (first) this.load();
  }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: 12, min_columns: 6 }; }
  static getStubConfig() { return { title: "Gewinn/Verlust je Anlage", period: "month" }; }

  setKind(kind) {
    if (!GAIN_KINDS.includes(kind)) return;
    this._kind = kind;
    try { localStorage.setItem(GAIN_KEY, kind); } catch (e) { /* ohne Speicher weiter */ }
    this.render();
  }
  async load() {
    if (!this._hass) return;
    this._loading = true; this._error = null;
    try {
      const lang = this._hass.locale?.language || this._hass.language || "de";
      LANG = String(lang).toLowerCase().startsWith("de") ? "de" : "en";  // auch Fehlermeldungen in der Sprache des Benutzers
      this._data = await this._hass.callWS({ type: "finanzcheck/gain" });
      setFormat(lang, this._data.currency);
    } catch (e) {
      this._error = e && (e.code === "unauthorized" || /unauthor/i.test(e.message || "")) ? tx("Für dich nicht freigegeben") : tx("Daten konnten nicht geladen werden");
    }
    this._loading = false;
    this.render();
  }
  shown() {
    const keep = (n) => { const f = fold(n); return (!this._include.length || this._include.some((i) => f.includes(i))) && !this._exclude.some((x) => f.includes(x)); };
    return (this._data?.positions || []).filter((p) => keep(p.name));
  }
  chart(rows, kind) {
    const W = 600, H = 150, L = 8, R = 8, T = 10, B = 22;
    const n = rows.length;
    const vals = rows.map((r) => r.delta);
    const hi = niceMax(Math.max(0, ...vals)), lo = -niceMax(Math.max(0, ...vals.map((v) => -v)));
    const top = Math.max(hi, 0), bot = Math.min(lo, 0);
    const span = (top - bot) || 1;
    const y = (v) => T + ((top - v) / span) * (H - T - B);
    const slot = (W - L - R) / n, bw = Math.max(2, Math.min(40, slot * 0.7));
    const every = Math.ceil(n / 8);
    let out = `<svg viewBox="0 0 ${W} ${H}" role="img">`;
    out += `<line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" stroke="var(--divider-color)"/>`;
    out += `<text x="${L}" y="${T - 1}">${esc(gainEur(top, 0))}</text>`;
    if (bot < 0) out += `<text x="${L}" y="${H - B + 9}">${esc(gainEur(bot, 0))}</text>`;
    rows.forEach((r, i) => {
      const x = L + i * slot + (slot - bw) / 2, v = r.delta, y0 = y(0), y1 = y(v);
      const lb = gainLabel(r, kind);
      const tip = `${lb.long}${r.partial ? ` (${tx("laufend")})` : ""}\n${tx("Gewinn/Verlust im Zeitraum")}: ${gainEur(v)}\n${tx("Gesamt bis dahin")}: ${gainEur(r.gain)}`;
      out += `<rect x="${x.toFixed(1)}" y="${Math.min(y0, y1).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1, Math.abs(y1 - y0)).toFixed(1)}" rx="2" fill="${v >= 0 ? "var(--success-color,#2e7d32)" : "var(--error-color,#c62828)"}"${r.partial ? ' fill-opacity="0.55"' : ""}><title>${esc(tip)}</title></rect>`;
      if (i % every === 0 || i === n - 1) out += `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle">${esc(lb.short)}</text>`;
    });
    return out + "</svg>";
  }
  render() {
    const seg = `<div class="seg">${GAIN_KINDS.map((k) => `<button data-kind="${k}" class="${k === this._kind ? "on" : ""}">${esc(tx(GAIN_LABEL[k]))}</button>`).join("")}</div>`;
    let body;
    if (this._error) body = `<div class="err">${esc(this._error)}</div>`;
    else if (!this._data) body = `<div class="muted">${esc(tx("Lade …"))}</div>`;
    else {
      const ps = this.shown();
      const cnt = { ...GAIN_COUNT, ...(this._config.count || {}) }[this._kind];
      body = ps.length ? ps.map((p) => {
        const rows = (p.kinds[this._kind] || []).slice(-cnt);
        if (!rows.length) return `<div class="pos"><div class="pn">${esc(p.name)}</div><div class="muted">${esc(tx("Noch keine Zeiträume"))}</div></div>`;
        const sum = rows.reduce((a, r) => a + r.delta, 0), tot = rows[rows.length - 1].gain;
        const cl = (v) => (v >= 0 ? "good" : "bad");
        return `<div class="pos"><div class="ph"><span class="pn">${esc(p.name)}</span>
          <span class="sub">${esc(tx("Summe der gezeigten Zeiträume"))}: <b class="${cl(sum)}">${esc(gainEur(sum))}</b> · ${esc(tx("Gesamt seit Kauf"))}: <b class="${cl(tot)}">${esc(gainEur(tot))}</b>${p.last_price_date ? ` · ${esc(tx("Kurs vom"))} ${esc(new Date(p.last_price_date + "T00:00:00").toLocaleDateString(LOCALE))}` : ""}</span></div>
          ${this.chart(rows, this._kind)}</div>`;
      }).join("") : `<div class="muted">${esc(tx("Keine Anlagen mit Buchungen."))}</div>`;
    }
    this.shadowRoot.innerHTML = `<style>${GAIN_CSS}</style><ha-card><div class="head"><span class="title">${esc(tx(this._config.title || "Gewinn/Verlust je Anlage"))}</span>${seg}</div>${body}</ha-card>`;
  }
}
if (!customElements.get("finanzcheck-gain-card")) customElements.define("finanzcheck-gain-card", FinanzCheckGainCard);
window.customCards.push({ type: "finanzcheck-gain-card", name: tx("FinanzCheck Gewinn/Verlust je Anlage"), description: tx("Gewinn/Verlust je Anlage, umschaltbar Woche, Monat, Quartal, Jahr") });
