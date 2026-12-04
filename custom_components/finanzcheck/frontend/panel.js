/* FinanzCheck – Admin-Panel (nur für Admins, Daten kommen per Websocket "finanzcheck/data" und "finanzcheck/call"). */

const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/* ---------- Sprache ----------
 * Quelltexte sind Deutsch. Bei jeder anderen Sprache als Deutsch wird der erzeugte Text vor der Anzeige über das Wörterbuch EN
 * (am Dateiende) ins Englische übersetzt: ganze Texte oder Muster mit {platzhaltern}. Nicht Übersetztes bleibt Deutsch. */
let LANG = "de";
const MISSED = new Set();  // nur zur Prüfung im Test (globalThis.__fcTrack): Texte ohne englische Übersetzung
const t = (text) => trText(text);  // Übersetzung für Werte, die gespeichert werden (z. B. Kontoart)
try { globalThis.__fcMissed = MISSED; } catch (e) { /* ohne globalThis */ }
let EN_RX = null, EN_VALS = null;
const enPatterns = () => Object.entries(EN).filter(([k]) => k.includes("{")).map(([k, v]) => {
  const names = [];
  const rx = new RegExp("^" + k.replace(/[.*+?^$()|[\]\\]/g, "\\$&").replace(/\{(\w+)\}/g, (_, n) => { names.push(n); return "([\\s\\S]+?)"; }) + "$");
  return [rx, names, v];
});
const STALE_DAYS = 5;  // wie depot.STALE_DAYS (Server)
const trText = (txt, capture = false) => {
  if (LANG === "de" || !txt) return txt;
  const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(txt), core = m[2];
  if (!core || !/[A-Za-zÄÖÜäöüß]{2}/.test(core)) return txt;
  const quoted = /^'([\s\S]*)'$/.exec(core);
  if (quoted) return m[1] + "'" + trText(quoted[1], capture) + "'" + m[3];
  let out = Object.prototype.hasOwnProperty.call(EN, core) && !core.includes("{") ? EN[core] : null;
  if (out === null) {
    for (const [rx, names, v] of (EN_RX = EN_RX || enPatterns())) {
      const mm = rx.exec(core);
      if (mm) { out = v.replace(/\{(\w+)\}/g, (_, n) => trText(mm[names.indexOf(n) + 1] ?? "", true)); break; }
    }
  }
  if (out === null) {
    if (!(EN_VALS = EN_VALS || new Set(Object.values(EN))).has(core) && globalThis.__fcTrack && (!capture || /\s/.test(core))) MISSED.add(core);  // schon Englisches bleibt unverändert
    return txt;
  }
  return m[1] + out + m[3];
};
const unesc = (x) => x.replace(/&(amp|lt|gt|quot|#39);/g, (_, e) => ({ amp: "&", lt: "<", gt: ">", quot: '"', "#39": "'" }[e]));
const trHtml = (html) => {
  if (LANG === "de") return html;
  let skip = false;  // Inhalt von <style> nicht übersetzen
  return html.split(/(<[^>]*>)/).map((part, i) => {
    if (i % 2) {
      if (/^<style\b/i.test(part)) skip = true; else if (/^<\/style>/i.test(part)) skip = false;
      return part.replace(/\b(title|placeholder|aria-label)="([^"]*)"/g, (_m, a, v) => `${a}="${esc(trText(unesc(v)))}"`);
    }
    return skip || !part ? part : esc(trText(unesc(part)));
  }).join("");
};
const ask = (msg) => confirm(trText(msg));

/* Zahlen-, Währungs- und Datumsformat richten sich nach der Sprache des angemeldeten Benutzers und der Währung von Home Assistant (setFormat beim Laden). */
let LOCALE = "de-DE", CUR = "EUR", SYM = "€", eurF = new Intl.NumberFormat(LOCALE, { style: "currency", currency: CUR });
const setFormat = (lang, cur) => {
  try { LOCALE = new Intl.NumberFormat(lang || "de").resolvedOptions().locale; } catch (e) { LOCALE = "de-DE"; }
  try { eurF = new Intl.NumberFormat(LOCALE, { style: "currency", currency: cur || "EUR" }); CUR = cur || "EUR"; }
  catch (e) { eurF = new Intl.NumberFormat(LOCALE, { style: "currency", currency: "EUR" }); CUR = "EUR"; }
  SYM = eurF.formatToParts(0).find((x) => x.type === "currency")?.value || CUR;
  LANG = String(lang || "de").toLowerCase().startsWith("de") ? "de" : "en";
};
const eur = (v) => (v === null || v === undefined ? "–" : eurF.format(v));
const numF = (v, d = 3) => (v === null || v === undefined ? "–" : new Intl.NumberFormat(LOCALE, { maximumFractionDigits: d }).format(v));
const pad = (n) => String(n).padStart(2, "0");
const todayIso = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
const ymNow = () => todayIso().slice(0, 7);
const dateDe = (iso) => {
  if (!iso) return "–";
  const [y, m, d] = iso.split("-").map(Number);
  return y && m && d ? new Date(y, m - 1, d).toLocaleDateString(LOCALE, { day: "2-digit", month: "2-digit", year: "numeric" }) : iso;
};
const DIRS = { expense: "Ausgabe", income: "Einnahme", saving: "Sparen", provision: "Vorsorge" };
const SIDES = { buy: "Kauf", sell: "Verkauf" };
const KINDS = { buy: "Kauf", sell: "Verkauf", switch: "Umschichtung" };
const MODES = { close_same_day: "Schlusskurs gleicher Tag", close_prev_day: "Schlusskurs Vortag", current: "letzter bekannter Kurs" };

const rhythmText = (r) => {
  if (!r) return "–";
  if (r.months) return "Monate " + r.months.join(", ");
  if (!r.every || r.every === 1) return "monatlich";
  return `alle ${r.every} Monate ab ${r.from || "?"}`;
};
const curAmount = (item, ym) => {
  const v = (item.amounts || []).filter((a) => a.from <= ym);
  return v.length ? v.reduce((a, b) => (a.from > b.from ? a : b)).amount : null;
};
const dueText = (d) => (d === "end" ? "Monatsende" : d ? `${d}.` : "–");
const dueSort = (d) => (d === "end" ? 99 : Number(d) || 0);
const cls = (v) => (v > 0 ? "pos" : v < 0 ? "neg" : "");
const NEW_CAT = "__new__";
const NEW_CAT_LABEL = "+ Neue Kategorie …";

const rhythmFields = (r = { every: 1 }) => [
  { n: "rtype", l: "Rhythmus", t: "select", v: r.months ? "months" : r.every > 1 ? "every" : "monthly",
    o: [["monthly", "monatlich"], ["every", "alle N Monate"], ["months", "feste Monate"]] },
  { n: "rn", l: "Alle wie viele Monate?", t: "number", v: r.every > 1 ? r.every : 3, w: ["rtype", "every"] },
  { n: "rfrom", l: "Erste Fälligkeit im Monat", t: "month", v: r.from || ymNow(), w: ["rtype", "every"] },
  { n: "rmonths", l: "Monate, z. B. 2,5,8,11", t: "text", v: (r.months || []).join(","), w: ["rtype", "months"] },
];
const readRhythm = (v) =>
  v.rtype === "monthly" ? { every: 1 }
    : v.rtype === "every" ? { every: Number(v.rn), from: v.rfrom }
    : { months: String(v.rmonths || "").split(/[,\s]+/).filter(Boolean).map(Number) };
const parseDue = (s) => (!s ? undefined : /^(end|ende)$/i.test(String(s).trim()) ? "end" : Number(s));

function lineChart(points, w = 760, h = 170) {
  if (!points || points.length < 2) return '<div class="muted">Noch zu wenige Daten für einen Verlauf.</div>';
  const vals = points.map((p) => p[1]);
  const min = Math.min(...vals), max = Math.max(...vals), span = max - min || 1;
  const x = (i) => 8 + (i * (w - 16)) / (points.length - 1);
  const y = (v) => h - 22 - ((v - min) / span) * (h - 40);
  const d = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p[1]).toFixed(1)}`).join(" ");
  return `<svg viewBox="0 0 ${w} ${h}" class="chart" role="img" aria-label="Verlauf">
    <path d="${d}" fill="none" stroke="var(--primary-color)" stroke-width="2"/>
    <text x="8" y="12" class="axis">${esc(eur(max))}</text><text x="8" y="${h - 4}" class="axis">${esc(eur(min))}</text>
    <text x="${w - 8}" y="${h - 4}" text-anchor="end" class="axis">${esc(dateDe(points[points.length - 1][0]))}</text>
    <text x="${w / 2}" y="${h - 4}" text-anchor="middle" class="axis">${esc(dateDe(points[0][0]))} – </text></svg>`;
}
function spark(points) {
  if (!points || points.length < 2) return "";
  const vals = points.map((p) => p.balance), min = Math.min(...vals), max = Math.max(...vals), span = max - min || 1;
  const d = points.map((p, i) => `${i ? "L" : "M"}${(i * 80) / (points.length - 1)},${(20 - ((p.balance - min) / span) * 18).toFixed(1)}`).join(" ");
  return `<svg viewBox="0 0 80 22" width="80" height="22"><path d="${d}" fill="none" stroke="var(--primary-color)" stroke-width="1.5"/></svg>`;
}
const table = (cols, rows, sort = null) =>
  `<div class="scroll"><table><thead><tr>${cols.map((c) => c[2] && sort
    ? `<th class="${c[1] || ""} sortable" data-act="${sort.act}" data-id="${c[2]}" title="Nach dieser Spalte sortieren">${esc(c[0])}${sort.key === c[2] ? (sort.dir === "asc" ? " ▲" : " ▼") : ""}</th>`
    : `<th class="${c[1] || ""}">${esc(c[0])}</th>`).join("")}</tr></thead><tbody>${
    rows.length ? rows.map((r) => { const cells = Array.isArray(r) ? r : r.cells, tr = Array.isArray(r) ? "" : ` class="${r.cls || ""}" ${r.attr || ""}`;
      return `<tr${tr}>${cells.map((cell, i) => `<td class="${cols[i][1] || ""}">${cell}</td>`).join("")}</tr>`; }).join("")
      : `<tr><td colspan="${cols.length}" class="muted">Keine Einträge</td></tr>`}</tbody></table></div>`;
const btn = (label, act, data = {}, extra = "") =>
  `<button class="b ${extra}" data-act="${act}" ${Object.entries(data).map(([k, v]) => `data-${k}="${esc(v)}"`).join(" ")}>${esc(label)}</button>`;

const CSS = `
:host{display:block;height:100%;overflow:auto;background:var(--primary-background-color);color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family,Roboto,sans-serif)}
.wrap{max-width:1200px;margin:0 auto;padding:12px 16px 48px}
h1{font-size:22px;margin:8px 0}h2{font-size:17px;margin:22px 0 8px}h3{font-size:15px;margin:14px 0 6px}
.tabs{display:flex;flex-wrap:wrap;gap:4px;border-bottom:1px solid var(--divider-color);margin:8px 0 12px}
.tab{padding:8px 14px;cursor:pointer;border:none;background:none;color:var(--secondary-text-color);font-size:14px;border-bottom:3px solid transparent}
.tab.on{color:var(--primary-color);border-bottom-color:var(--primary-color);font-weight:600}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}
.card{background:var(--card-background-color);border-radius:10px;padding:12px 14px;box-shadow:var(--ha-card-box-shadow,0 1px 3px rgba(0,0,0,.15))}
.card .k{font-size:12px;color:var(--secondary-text-color)}.card .v{font-size:20px;font-weight:600;margin-top:2px}
.scroll{overflow-x:auto;background:var(--card-background-color);border-radius:10px;margin:6px 0}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:7px 10px;text-align:left;border-bottom:1px solid var(--divider-color);white-space:nowrap}
th{color:var(--secondary-text-color);font-weight:500;font-size:12px}th.sortable{cursor:pointer;user-select:none}th.sortable:hover{color:var(--primary-color)}td.r,th.r{text-align:right}td.w{white-space:normal;min-width:180px}
tr:last-child td{border-bottom:none}.pos{color:var(--success-color,#2e7d32)}.neg{color:var(--error-color,#c62828)}.muted{color:var(--secondary-text-color);font-size:13px;padding:8px}
.b{border:1px solid var(--divider-color);background:var(--card-background-color);color:var(--primary-text-color);border-radius:8px;padding:5px 10px;margin:2px;cursor:pointer;font-size:12px}
.b:hover{border-color:var(--primary-color)}.b.p{background:var(--primary-color);color:var(--text-primary-color,#fff);border-color:var(--primary-color)}.b.d{color:var(--error-color,#c62828)}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}input,select,textarea{font:inherit;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:6px;padding:6px 8px}
td input{width:110px;text-align:right}.chip{display:inline-block;font-size:11px;padding:1px 8px;border-radius:10px;background:var(--divider-color);color:var(--secondary-text-color);margin-left:6px}
.chart{width:100%;max-width:760px;background:var(--card-background-color);border-radius:10px}.axis{font-size:10px;fill:var(--secondary-text-color)}
.overlay{position:fixed;inset:0;background:rgba(0,0,0,.45);display:flex;align-items:flex-start;justify-content:center;overflow:auto;z-index:20;padding:24px 8px}
.modal{background:var(--card-background-color);border-radius:12px;padding:16px 18px;width:min(560px,100%)}
.modal label{display:block;font-size:12px;color:var(--secondary-text-color);margin-top:10px}.modal input:not([type=checkbox]),.modal select,.modal textarea{width:100%;box-sizing:border-box;margin-top:3px}
.yaml{width:100%;box-sizing:border-box;font-family:monospace;font-size:12px;background:var(--card-background-color,transparent);color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:6px;padding:8px}
.modal .hint{font-size:11px;color:var(--secondary-text-color)}.err{color:var(--error-color,#c62828);font-size:13px;margin-top:8px}
.modal.rp{width:min(540px,100%)}.modal.rp.wide{width:min(880px,100%)}.rp-sel{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0 4px}.rp-sel .rp-badge{display:inline-flex;gap:4px;white-space:nowrap}.rp-sel .b{margin-left:auto}.rp-body{display:flex;flex-wrap:wrap;gap:16px;margin-top:10px}.rp-pre{display:flex;flex-direction:column;gap:6px;width:210px;max-width:100%}.rp-pre .b{margin:0;padding:8px 10px;text-align:left;font-size:13px}.rp-pre .b.on{background:var(--primary-color);color:var(--text-primary-color,#fff);border-color:var(--primary-color)}
.rp-cal{flex:1;min-width:270px;max-width:420px}.rp-head{display:flex;gap:8px;align-items:center;margin-bottom:8px;flex-wrap:wrap}.rp-badge{background:var(--primary-color);color:var(--text-primary-color,#fff);border-radius:12px;padding:2px 10px;font-size:12px}.rp-nav{display:flex;gap:6px;align-items:center;margin-bottom:6px}.rp-nav select{flex:1}
.rp-grid{display:grid;grid-template-columns:repeat(8,1fr);gap:2px;text-align:center;font-size:12px}.rp-grid .wk{background:var(--divider-color);color:var(--secondary-text-color);border-radius:4px;padding:6px 0}.rp-grid .dh{font-weight:600;color:var(--secondary-text-color);padding:6px 0}
.rp-d{border:0;background:none;color:var(--primary-text-color);padding:6px 0;border-radius:6px;cursor:pointer;font:inherit}.rp-d.o{color:var(--secondary-text-color);opacity:.55}.rp-d.in{background:color-mix(in srgb,var(--primary-color) 22%,transparent)}.rp-d.s,.rp-d.e{background:var(--primary-color);color:var(--text-primary-color,#fff);font-weight:700;opacity:1}.rp-d.t{outline:2px solid var(--warning-color,#ff9800);outline-offset:-2px}.rp-d:hover{outline:1px solid var(--primary-color)}
.bar.foot{justify-content:flex-end;flex-wrap:wrap;margin-top:14px}
.b.ok{background:var(--success-color,#2e7d32);color:#fff;border-color:transparent}
.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:var(--primary-text-color);color:var(--card-background-color);padding:9px 16px;border-radius:8px;z-index:30;font-size:13px;max-width:90%}
.toast.bad{background:var(--error-color,#c62828);color:#fff}pre{white-space:pre-wrap;font-size:12px}
tr.sum td{font-weight:700;border-top:2px solid var(--divider-color);background:var(--secondary-background-color,transparent)}
.banner{margin:8px 0;border-left:4px solid var(--warning-color,#f9a825)}.steps{list-style:none;padding:0;margin:8px 0}.steps li{padding:4px 0;display:flex;align-items:center;gap:8px}.steps .ok{color:var(--success-color,#2e7d32)}.steps .done span{color:var(--secondary-text-color);text-decoration:line-through}
tr.grp{cursor:pointer;font-weight:600}tr.grp:hover td{background:var(--secondary-background-color,rgba(127,127,127,.12))}
tr.sub td{color:var(--secondary-text-color);background:var(--secondary-background-color,rgba(127,127,127,.06))}tr.sub td:nth-child(3){padding-left:26px}`;

class FinanzCheckPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview"; this._month = ymNow(); this._data = null; this._error = null;
    this._showArchived = false; this._posFilter = ""; this._allTx = false;
    this._hideZero = (() => { try { return localStorage.getItem("fc_hide_zero") === "1"; } catch (e) { return false; } })();
    this._openGroups = new Set();
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
    this.shadowRoot.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.id && e.target.id.startsWith("q_")) this.do_booking_quick(); });
  }
  set hass(h) { const first = !this._hass; this._hass = h; if (first) this.load(); }
  set narrow(_v) {} set route(_v) {} set panel(_v) {}

  async load() {
    try {
      this._data = await this._hass.callWS({ type: "finanzcheck/data", month: this._month }); this._error = null;
      setFormat(this._hass.locale?.language || this._hass.language, this._data.currency);
    }
    catch (e) { this._error = e.message || JSON.stringify(e); }
    this.render();
  }
  async call(service, data = {}) {
    try { const r = await this._hass.callWS({ type: "finanzcheck/call", service, data }); await this.load(); return r; }
    catch (e) { const m = e.message || JSON.stringify(e); this.toast(m, true); throw new Error(m); }
  }
  toast(msg, bad = false) {
    const t = document.createElement("div"); t.className = "toast" + (bad ? " bad" : ""); t.textContent = trText(msg);
    this.shadowRoot.appendChild(t); setTimeout(() => t.remove(), bad ? 7000 : 3500);
  }

  /* ---------- Daten-Helfer ---------- */
  get D() { return this._data; }
  depotName(id) { const d = this.D.depots[id]; return d ? d.name.replace(/\s…\d+$/, "") + (d.number ? " …" + String(d.number).slice(-4) : "") : "ohne Depot"; }
  posLabel(id) { const p = this.D.positions[id]; return p ? `${p.name} (${this.depotName(p.depot)}${p.ud && p.ud !== "-" ? " UD" + p.ud : ""})` : id; }
  isAuto(it) { return it.auto_actual ?? this.D.categories[it.category]?.auto_actual ?? false; }
  catName(id) { return this.D.categories[id]?.name || "?"; }
  depotOptions(blank = true) { return [...(blank ? [["", "– kein Depot –"]] : []), ...Object.entries(this.D.depots).filter(([, d]) => !d.archived).map(([id]) => [id, this.depotName(id)])]; }
  posOptions(blank = false) {
    return [...(blank ? [["", "–"]] : []), ...Object.entries(this.D.positions).filter(([, p]) => !p.archived)
      .sort((a, b) => this.posLabel(a[0]).localeCompare(this.posLabel(b[0]))).map(([id]) => [id, this.posLabel(id)])];
  }
  catOptionsNew(blank = "") { return [...(blank ? [["", blank]] : []), ...this.catOptions(), [NEW_CAT, NEW_CAT_LABEL]]; }
  catOptions() { return Object.entries(this.D.categories).filter(([, c]) => !c.archived).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, c]) => [id, `${c.name} (${DIRS[c.direction] || c.direction})`]); }

  /* Hinweis auf fehlende, veraltete und beim letzten Abruf nicht gelieferte Kurse (nie stillschweigend als 0 werten) */
  priceNotice() {
    const h = this.D?.price_health;
    if (!h) return "";
    const nameOf = (id) => this.D.positions[id]?.name || id;
    const missing = h.missing || [], stale = h.stale || [];
    const gone = new Set(missing.map((x) => x.id));
    const failed = Object.keys(h.last_run?.failed || {}).filter((id) => this.D.positions[id] && !this.D.positions[id].archived && !gone.has(id));
    const rows = [];
    if (missing.length) rows.push(`Kein Kurs, die Position fehlt in Depotwert und Vermögen: ${missing.map((x) => x.name).join(", ")}. Kurs unter „Depot“ von Hand oder per CSV setzen.`);
    if (stale.length) rows.push(`Kurs veraltet (älter als ${STALE_DAYS} Tage): ${stale.map((x) => x.name).join(", ")}. Online-Abruf prüfen oder Kurs von Hand oder per CSV setzen.`);
    if (failed.length) rows.push(`Beim letzten Kursabruf (${dateDe(String(h.last_run.time).slice(0, 10))} ${String(h.last_run.time).slice(11, 16)}) kam kein neuer Kurs für: ${failed.map(nameOf).join(", ")}. Es gilt der letzte bekannte Kurs.`);
    return rows.length ? `<div class="card banner"><b>Kurs-Hinweis</b>${rows.map((r) => `<div>${esc(r)}</div>`).join("")}</div>` : "";
  }

  /* ---------- Rendering ---------- */
  render() {
    const keep = this.scrollTop;
    let body;
    if (this._error) body = `<div class="card"><b>Fehler beim Laden:</b> ${esc(this._error)}<br>${btn("Neu laden", "reload", {}, "p")}</div>`;
    else if (!this.D) body = '<div class="muted">Lade …</div>';
    else body = this["tab_" + this._tab]();
    const tabs = [["overview", "Übersicht"], ["month", "Monat"], ["bookings", "Umsätze"], ["items", "Posten"], ["depot", "Depot"], ["accounts", "Konten"], ["import", "Import"], ["tools", "Einstellungen"]];
    const demo = this.D?.onboarding?.demo ? `<div class="card banner"><b>Demo-Daten aktiv.</b> Alles hier ist erfunden. Die Langzeitstatistik (Grafana) wird solange nicht beschrieben. ${btn("Demo-Daten entfernen", "demo-off", {}, "d")}</div>` : "";
    this.shadowRoot.innerHTML = trHtml(`<style>${CSS}</style><div class="wrap"><h1>FinanzCheck</h1>${demo}
      <div class="tabs">${tabs.map(([k, l]) => `<button class="tab ${this._tab === k ? "on" : ""}" data-act="tab" data-tab="${k}">${l}</button>`).join("")}
      <span style="flex:1"></span>${btn("↻ Neu laden", "reload")}</div>${this.D && (this._tab === "overview" || this._tab === "depot") ? this.priceNotice() : ""}${body}</div>`);
    this.scrollTop = keep;
  }

  tab_overview() {
    const s = this.D.snapshot, p = this.D.portfolio;
    const card = (k, v, c = "") => `<div class="card"><div class="k">${esc(k)}</div><div class="v ${c}">${v}</div></div>`;
    const owners = Object.entries(p.by_owner).map(([o, t]) => [esc(o), eur(t.value), eur(t.cost_basis), `<span class="${cls(t.unrealized)}">${eur(t.unrealized)}</span>`]);
    const depots = Object.entries(p.by_depot).map(([id, t]) => [esc(this.depotName(id)), esc((this.D.depots[id]?.owners || []).join(" + ") || "–"), eur(t.value), eur(t.cost_basis), `<span class="${cls(t.unrealized)}">${eur(t.unrealized)}</span>`]);
    const noPrice = p.positions.filter((x) => x.units > 0 && x.last_price === null);
    return `${this.onboardingHtml()}<div class="cards">
      ${card("Vermögen gesamt", eur(s.net_worth))}${card("Depotwert", eur(s.portfolio_value))}${card("Kontostände", eur(s.accounts_total))}
      ${card("Einstand Depot", eur(s.portfolio_cost))}${card(`Gewinn/Verlust offen (ab ${dateDe(s.pnl_start)})`, eur(s.portfolio_unrealized), cls(s.portfolio_unrealized))}
      ${card(`Gewinn realisiert (ab ${dateDe(s.pnl_start)})`, eur(s.portfolio_realized), cls(s.portfolio_realized))}
      ${card(`G/V historisch (bis ${dateDe(s.pnl_start)})`, eur(s.portfolio_hist), cls(s.portfolio_hist))}${card("G/V seit Kauf gesamt", eur(s.portfolio_gain_all), cls(s.portfolio_gain_all))}
      ${card("Ausgaben Plan (Monat)", eur(s.plan_expense))}${card("Ausgaben Ist (Monat)", eur(s.actual_expense))}
      ${card("Einnahmen Plan (Monat)", eur(s.plan_income))}${card("Saldo Plan (Monat)", eur(s.plan_balance), cls(s.plan_balance))}
      ${card("Sparen/Vorsorge Plan", eur(s.plan_provision))}${card("Laufende Ausgaben (Monat)", eur(s.variable_expense))}${card("Zu bestätigende Buchungen", s.pending_confirm)}</div>
      <h2>Vermögensverlauf</h2>${lineChart(this.D.history.net_worth)}
      <h2>Depot nach Inhaber</h2>${table([["Inhaber"], ["Wert", "r"], ["Einstand", "r"], ["Gewinn/Verlust", "r"]], owners)}
      <h2>Depot nach Depot</h2>${table([["Depot"], ["Inhaber"], ["Wert", "r"], ["Einstand", "r"], ["Gewinn/Verlust", "r"]], depots)}
      <div class="muted">Letzter Kurs: ${esc(dateDe(s.price_date))}${s.price_live_count ? ` – ${s.price_live_count} Zwischenstände (live bis ${esc(s.price_live_time)} Uhr), Schlusskurs folgt nach Handelsschluss` : ""}</div>`;
  }

  /* Einrichtungshilfe: Willkommenskarte bei leerer Installation, sonst Checkliste "Erste Schritte" */
  onboardingHtml() {
    const o = this.D.onboarding;
    if (!o || o.demo || o.dismissed) return "";
    if (o.empty) {
      return `<div class="card banner"><h2 style="margin-top:0">Willkommen bei FinanzCheck</h2>
        <div>Es sind noch keine Daten vorhanden. So kommst du am schnellsten los:</div>
        <ul class="steps"><li><b>0.</b> <span>Geführte Einrichtung: der Assistent fragt Schritt für Schritt nach Kategorien, Konten samt Stand, Depot mit Anfangsbeständen, festen Posten und den Kontoumsätzen. Jeder Schritt lässt sich überspringen.</span></li><li><b>1.</b> <span>Starterpaket: ${o.starter_count} gängige Kategorien (Lebensmittel, Energie, Gehalt …) anlegen. Du kannst sie jederzeit ändern, löschen oder eigene ergänzen.</span></li>
        <li><b>2.</b> <span>Oder erst alles ansehen: Demo-Daten laden (frei erfunden, mit einem Klick wieder entfernbar).</span></li>
        <li><b>3.</b> <span>Oder ganz von vorn: eigene Kategorien, Konten und Posten selbst anlegen.</span></li></ul>
        <div class="bar">${btn("Geführte Einrichtung starten", "wizard", {}, "p")}${btn("Starterpaket anlegen", "starter-pack")}${btn("Demo-Daten laden", "demo-on")}${btn("Selbst anfangen", "onb-dismiss")}</div></div>`;
    }
    if (o.steps.every((x) => x.done)) return "";
    return `<div class="card banner"><h2 style="margin-top:0">Erste Schritte</h2>
      <ul class="steps">${o.steps.map((x) => `<li class="${x.done ? "done" : ""}"><span class="ok">${x.done ? "✓" : "○"}</span><span>${esc(x.label)}</span>${x.done ? "" : btn("Öffnen", "goto", { id: x.tab })}</li>`).join("")}</ul>
      <div class="bar">${btn("Assistent starten", "wizard", {}, "p")}${btn("Ausblenden", "onb-dismiss")}<span class="muted">Unter „Einstellungen“ → Einrichtung wieder einblendbar.</span></div></div>`;
  }
  /* ---------- Geführte Einrichtung ---------- */
  static WIZ = [["categories", "Kategorien"], ["accounts", "Konten"], ["depot", "Depot"], ["positions", "Positionen und Anfangsbestände"], ["items", "Feste Posten"], ["bookings", "Kontoumsätze"]];
  do_wizard() {
    if (this.D.onboarding?.demo) { this.toast("Bitte zuerst die Demo-Daten entfernen (Banner oben).", true); return; }
    this._wiz = { depot: null, made: [] };
    this.wizStep("categories");
  }
  wizStep(step) {
    if (!step || !FinanzCheckPanel.WIZ.some(([k]) => k === step)) { this.wizDone(); return; }
    this["wiz_" + step]();
  }
  wizNext(step) {
    const i = FinanzCheckPanel.WIZ.findIndex(([k]) => k === step);
    const nxt = FinanzCheckPanel.WIZ[i + 1];
    if (nxt) this.wizStep(nxt[0]); else this.wizDone();
  }
  /* Ein Schritt = ein Formular: "Überspringen" geht zum nächsten Schritt, "Speichern" legt an und fragt (je nach Haken) noch einmal oder geht weiter. */
  wizForm(step, { fields, note = "", onSubmit, again = "", submit = "Speichern und weiter" }) {
    const n = FinanzCheckPanel.WIZ.findIndex(([k]) => k === step), total = FinanzCheckPanel.WIZ.length;
    this.openForm({ title: `Einrichtung, Schritt ${n + 1} von ${total}: ${FinanzCheckPanel.WIZ[n][1]}`, note, submit, modal: true, cancelLabel: "Überspringen",
      onCancel: () => this.wizNext(step), extra: [{ label: "Assistent beenden", fn: () => this.wizDone(true) }],
      fields: [...fields, ...(again ? [{ n: "more", l: again, t: "check", v: false }] : [])],
      onSubmit: async (v) => { const r = await onSubmit(v); if (v.more) this.wizStep(step); else this.wizNext(step); return r; } });
  }
  wizNum(v, label, { min = null } = {}) {
    const x = Number(String(v).replace(",", "."));
    if (String(v).trim() === "" || !Number.isFinite(x) || (min !== null && x <= min)) throw new Error(`Bitte ${label} als Zahl eintragen${min !== null ? " (größer als " + min + ")" : ""}`);
    return x;
  }
  /* Aktueller Kurs aus Eingabe (T-062): entweder Kurs pro Stück oder Gesamtwert der Position (dann geteilt durch die Stückzahl); leer = null */
  currentPrice(price, value, units) {
    const empty = (x) => x === undefined || x === null || String(x).trim() === "";
    if (empty(price) && empty(value)) return null;
    if (!empty(price) && !empty(value)) throw new Error("Bitte entweder den aktuellen Kurs pro Stück oder den aktuellen Gesamtwert eintragen, nicht beides");
    if (!empty(price)) return this.wizNum(price, "den aktuellen Kurs", { min: 0 });
    const total = this.wizNum(value, "den aktuellen Gesamtwert", { min: 0 });
    if (!(units > 0)) throw new Error("Für den Gesamtwert wird die Stückzahl gebraucht");
    return Math.round((total / units) * 1e6) / 1e6;
  }
  wiz_categories() {
    if (Object.keys(this.D.categories).length) { this.wizNext("categories"); return; }
    const n = this.D.onboarding?.starter_count ?? 0;
    this.wizForm("categories", { note: "Kategorien sortieren Posten und Umsätze (Lebensmittel, Energie, Gehalt …). Das Starterpaket legt gängige an; du kannst sie später ändern, löschen oder eigene ergänzen.",
      fields: [{ n: "starter", l: `Starterpaket anlegen (${n} Kategorien)`, t: "check", v: true }],
      onSubmit: async (v) => { if (v.starter) { const r = await this.call("apply_starter_pack", { language: LANG }); this.toast(`${r.angelegt} Kategorien angelegt`); } } });
  }
  wiz_accounts() {
    this.wizForm("accounts", { note: "Girokonto, Tagesgeld, Sparkonto … Der Stand von heute ist der Anfangsbestand; spätere Stände trägst du im Reiter Konten ein, der Verlauf bleibt erhalten.",
      again: "Danach noch ein Konto anlegen",
      fields: [{ n: "name", l: "Bezeichnung", r: true }, { n: "kind", l: "Art", t: "select", v: t("Girokonto"), o: ["Girokonto", "Tagesgeld", "Festgeld / Kündigungsgeld", "Sparkonto", "Bausparvertrag", "Vorsorge / Rente", "Bargeld", "Sonstiges"].map((x) => [t(x), t(x)]) },
        { n: "bank", l: "Bank" }, { n: "owner", l: "Inhaber" }, { n: "number", l: "Kontonummer / IBAN", h: "optional" },
        { n: "balance", l: `Stand (${CUR})`, t: "number", r: true }, { n: "date", l: "Stand vom", t: "date", v: todayIso() }],
      onSubmit: (v) => { if (!v.name) throw new Error("Bitte eine Bezeichnung eintragen"); const balance = this.wizNum(v.balance, "den Stand");
        return this.call("add_account", { name: v.name, kind: v.kind, ...(v.bank ? { bank: v.bank } : {}), ...(v.owner ? { owner: v.owner } : {}), ...(v.number ? { number: v.number } : {}),
        balance, date: v.date }); } });
  }
  wiz_depot() {
    this.wizForm("depot", { note: "Hast du ein Wertpapierdepot? Sonst überspringen. Positionen (Fonds, ETFs, Aktien) folgen im nächsten Schritt.", again: "Danach noch ein Depot anlegen",
      fields: [{ n: "name", l: "Name", r: true }, { n: "owners", l: "Inhaber (mit Komma trennen)", r: true }, { n: "bank", l: "Bank" }, { n: "number", l: "Depotnummer", h: "optional" }],
      onSubmit: async (v) => { if (!v.name || !v.owners) throw new Error("Bitte Name und Inhaber eintragen"); const r = await this.call("add_depot", { name: v.name, owners: v.owners.split(",").map((x) => x.trim()).filter(Boolean),
        ...(v.bank ? { bank: v.bank } : {}), ...(v.number ? { number: v.number } : {}) }); this._wiz.depot = r.id; } });
  }
  wiz_positions() {
    if (!Object.keys(this.D.depots).length) { this.wizNext("positions"); return; }
    const dep = this._wiz.depot && this.D.depots[this._wiz.depot] ? this._wiz.depot : "";
    this.wizForm("positions", { again: "Danach noch eine Position anlegen",
      note: "Trage den Bestand von heute ein. Der Einstandskurs ist der Kurs pro Stück, ab dem die Gewinnrechnung zählt: nimm den heutigen Kurs, dann beginnt sie bei null (früheres Ergebnis unten als historischen Gewinn/Verlust eintragen). Mit ISIN holt FinanzCheck den Kursverlauf automatisch. Kennst du den aktuellen Wert, trage ihn unten ein, sonst gilt der Einstandskurs als aktueller Kurs und du kannst ihn später mit „Kurs setzen“ (Reiter Depot) ergänzen.",
      fields: [{ n: "depot", l: "Depot", t: "select", v: dep, o: this.depotOptions(false) }, { n: "name", l: "Name der Position", r: true }, { n: "isin", l: "ISIN", h: "für die automatische Kursabfrage (optional)" },
        { n: "units", l: "Stück", t: "number", r: true }, { n: "price", l: `Einstandskurs pro Stück (${CUR})`, t: "number", r: true }, { n: "date", l: "Stichtag", t: "date", v: todayIso() },
        { n: "hist_pnl", l: `Gewinn/Verlust bis zum Stichtag (${CUR}, optional)`, t: "number", h: "Verlust mit Minus; leer = kein Wert" },
        { n: "cur_price", l: `Aktueller Kurs pro Stück (${CUR}, optional)`, t: "number", h: "oder den Gesamtwert eintragen" },
        { n: "cur_value", l: `oder aktueller Gesamtwert der Position (${CUR}, optional)`, t: "number", h: "wird durch die Stückzahl geteilt" },
        { n: "cur_date", l: "Der aktuelle Wert gilt für den", t: "date", v: todayIso() }],
      onSubmit: async (v) => {
        if (!v.name) throw new Error("Bitte den Namen der Position eintragen");
        const units = this.wizNum(v.units, "die Stückzahl", { min: 0 }), price = this.wizNum(v.price, "den Einstandskurs", { min: 0 });
        const hist = v.hist_pnl === "" ? null : this.wizNum(v.hist_pnl, "den historischen Gewinn/Verlust");
        const cur = this.currentPrice(v.cur_price, v.cur_value, units), curDate = v.cur_date || v.date;
        if (cur !== null && curDate < v.date) throw new Error("Der aktuelle Wert kann nicht vor dem Stichtag liegen");
        const pos = await this.call("add_position", { name: v.name, depot: v.depot, ...(v.isin ? { isin: v.isin } : {}), ...(hist !== null ? { hist_pnl: hist } : {}) });
        await this.call("add_transaction", { position: pos.id, date: v.date, side: "buy", units, price });
        if (cur === null || curDate > v.date) await this.call("set_price", { position: pos.id, date: v.date, price });  // Einstandskurs am Stichtag
        if (cur !== null) await this.call("set_price", { position: pos.id, date: curDate, price: cur });
        if (v.isin && this.D.online_prices) {
          try { const r = await this.call("refresh_prices", { position: pos.id }); this.toast(Object.values(r.report || {})[0] || "Kurse abgerufen"); } catch (e) { /* Kurs später oder von Hand */ }
        }
      } });
  }
  wiz_items() {
    this.wizForm("items", { again: "Danach noch einen Posten anlegen",
      note: "Feste Posten sind regelmäßige Einnahmen und Ausgaben (Miete, Gehalt, Versicherung …). Sie bilden den Plan; die Kategorie bestimmt, ob es eine Einnahme oder Ausgabe ist.",
      fields: [{ n: "name", l: "Name", r: true }, { n: "category", l: "Kategorie", t: "select", v: "", o: this.catOptionsNew("– bitte wählen –") },
        { n: "amount", l: `Betrag pro Fälligkeit (${CUR})`, t: "number", r: true }, { n: "amount_from", l: "gilt ab Monat", t: "month", v: ymNow() },
        { n: "due_day", l: "Fälligkeitstag im Monat", v: "1", h: "1–31 oder „end“ für Monatsende" }, ...rhythmFields({ every: 1 })],
      onSubmit: (v) => {
        if (!v.name) throw new Error("Bitte einen Namen eintragen");
        if (!v.category) throw new Error("Bitte eine Kategorie wählen (oder „+ Neue Kategorie …“)");
        return this.call("add_item", { name: v.name, category: v.category, amount: this.wizNum(v.amount, "den Betrag"), amount_from: v.amount_from, rhythm: readRhythm(v), ...(parseDue(v.due_day) ? { due_day: parseDue(v.due_day) } : {}) });
      } });
  }
  wiz_bookings() {
    this.wizForm("bookings", { submit: "Kontoauszug jetzt hochladen",
      note: "Lade einen Kontoauszug (PDF der VR-Bank) oder eine CSV-Datei deiner Bank hoch. Du siehst zuerst einen Probelauf; erst danach wird importiert. Doppelte Umsätze erkennt FinanzCheck selbst, du kannst später jederzeit weitere Auszüge laden.",
      fields: [], onSubmit: async () => { this._wiz.upload = true; } });
  }
  wizDone(early = false) {
    const wiz = this._wiz; this._wiz = null;
    if (wiz?.upload) { this.do_upload_pdf(); return; }  // der Upload führt mit seinen eigenen Dialogen weiter
    const o = this.D?.onboarding;
    this._tab = "overview"; this.render();  // zuerst neu zeichnen, sonst verschwindet das Fenster gleich wieder
    this.showInfo(early ? "Assistent beendet" : "Einrichtung abgeschlossen", `<ul class="steps">${(o?.steps || []).map((x) => `<li class="${x.done ? "done" : ""}"><span class="ok">${x.done ? "✓" : "○"}</span><span>${esc(x.label)}</span></li>`).join("")}</ul>
      <div class="muted">Offene Punkte findest du jederzeit in der Checkliste „Erste Schritte“ auf der Übersicht. Den Assistenten kannst du unter „Einstellungen“ → Einrichtung erneut starten; er legt nur neue Einträge an und ändert nichts Vorhandenes.</div>`);
  }
  do_goto(tab) { this._tab = tab; this.render(); }
  async do_starter_pack() {
    try { const r = await this.call("apply_starter_pack", { language: LANG }); this.toast(`${r.angelegt} Kategorien angelegt${r.vorhanden ? `, ${r.vorhanden} waren schon da` : ""}`); this._tab = "items"; this.render(); } catch (e) { /* Toast kam schon */ }
  }
  async do_demo_on() {
    if (!ask("Erfundene Demo-Daten laden? Sie lassen sich mit einem Klick wieder entfernen (Banner oben). Solange sie aktiv sind, wird die Langzeitstatistik nicht beschrieben.")) return;
    try { await this.call("set_demo_data", { enabled: true, language: LANG }); this.toast("Demo-Daten geladen"); this._tab = "overview"; this.render(); } catch (e) { /* Toast kam schon */ }
  }
  async do_demo_off() {
    if (!ask("Alle Demo-Daten entfernen? Eigene Einträge bleiben erhalten.")) return;
    try { await this.call("set_demo_data", { enabled: false }); this.toast("Demo-Daten entfernt"); } catch (e) { /* Toast kam schon */ }
  }
  async do_onb_dismiss() { try { await this.call("dismiss_onboarding", { dismissed: true }); } catch (e) { /* Toast kam schon */ } }
  async do_onb_show() { try { await this.call("dismiss_onboarding", { dismissed: false }); this._tab = "overview"; this.render(); } catch (e) { /* Toast kam schon */ } }

  pager() { return `${btn("◀ Vormonat", "month-prev")}${btn("Aktueller Monat", "month-now")}${btn("Nächster Monat ▶", "month-next")}`; }
  shiftMonth(delta) {
    const [y, m] = this._month.split("-").map(Number), t = new Date(y, m - 1 + delta, 1);
    this._month = `${t.getFullYear()}-${pad(t.getMonth() + 1)}`;
    return this.load();
  }
  do_month_prev() { return this.shiftMonth(-1); }
  do_month_next() { return this.shiftMonth(1); }
  do_month_now() { this._month = ymNow(); return this.load(); }

  tab_month() {
    const ms = this.D.month_summary, rows = [...ms.items].sort((a, b) => dueSort(a.due_day) - dueSort(b.due_day) || a.name.localeCompare(b.name));
    const tot = Object.entries(ms.totals).map(([d, t]) => [esc(DIRS[d] || d), eur(t.plan), eur(t.actual)]);
    return `<div class="bar">${this.pager()}<label>Monat <input type="month" data-act="month" value="${esc(this._month)}"></label>
      <span class="muted">Ist-Beträge eintragen und mit Enter/Tab speichern. „Bank“ = aus zugeordneten Kontoumsätzen, „automatisch“ = gilt ab Fälligkeit als Ist. Ein eigener Wert hat immer Vorrang. Leer speichern löscht den eigenen Wert.</span></div>
      ${table([["Richtung"], ["Plan", "r"], ["Ist (erfasst)", "r"]], tot)}
      ${table([["Fällig"], ["Posten"], ["Kategorie"], ["Plan", "r"], ["Ist", "r"]],
        rows.map((r) => [dueText(r.due_day), esc(r.name), esc(this.catName(r.category)), eur(r.plan),
          `<input type="number" step="0.01" data-act="actual" data-id="${r.id}" value="${r.actual_source === "manual" ? r.actual : ""}" placeholder="${r.actual_source ? r.actual : r.plan}">${r.actual_source === "auto" ? '<span class="chip">automatisch</span>' : r.actual_source === "bank" ? '<span class="chip">Bank</span>' : ""}`]))}`;
  }

  tab_items() {
    const ym = ymNow(), byCat = {};
    for (const [id, it] of Object.entries(this.D.items)) if (this._showArchived || !it.archived) (byCat[it.category] ||= []).push([id, it]);
    const cats = Object.entries(this.D.categories).filter(([id, c]) => (this._showArchived || !c.archived) && (byCat[id] || !c.archived)).sort((a, b) => a[1].name.localeCompare(b[1].name));
    let out = `<div class="bar">${btn("+ Neuer Posten", "item-new", {}, "p")}${btn("+ Neue Kategorie", "cat-new")}
      <label><input type="checkbox" data-act="archived" ${this._showArchived ? "checked" : ""}> Archivierte zeigen</label></div>`;
    for (const [cid, c] of cats) {
      const list = (byCat[cid] || []).sort((a, b) => a[1].name.localeCompare(b[1].name));
      out += `<h2>${esc(c.name)}<span class="chip">${esc(DIRS[c.direction] || c.direction)}</span>${c.archived ? '<span class="chip">archiviert</span>' : ""}${c.auto_actual ? '<span class="chip">Ist automatisch</span>' : ""} ${btn("Kategorie bearbeiten", "cat-edit", { id: cid })}</h2>`;
      out += table([["Posten"], ["Betrag", "r"], ["Rhythmus"], ["Fällig"], ["Wer / Vertrag", "w"], [""]],
        list.map(([id, it]) => [esc(it.name) + (it.archived ? '<span class="chip">archiviert</span>' : "") + (this.isAuto(it) ? '<span class="chip">automatisch</span>' : ""), eur(curAmount(it, ym)), esc(rhythmText(it.rhythm)), dueText(it.due_day),
          esc([it.extra?.Wer, it.extra?.Vertragsnummer].filter(Boolean).join(" · ")),
          btn("Bearbeiten", "item-edit", { id }) + btn("Betrag ändern", "item-amount", { id }) + btn(it.archived ? "Aktivieren" : "Archivieren", "item-arch", { id }, it.archived ? "" : "d")]));
    }
    return out;
  }

  tab_depot() {
    const p = this.D.portfolio, ds = Object.entries(this.D.depots).filter(([, d]) => this._showArchived || !d.archived);
    const gv = (v) => `<span class="${cls(v)}">${eur(v)}</span>`;
    const depRows = ds.map(([id, d]) => { const t = p.by_depot[id] || {}; return [esc(d.name) + (d.archived ? '<span class="chip">archiviert</span>' : ""), esc((d.owners || []).join(" + ")), esc(d.number || "–"), eur(t.value), eur(t.unrealized), gv(t.gain_total), btn("Bearbeiten", "depot-edit", { id })]; });
    const sumOf = (arr) => { const v = arr.filter((n) => n !== null && n !== undefined); return v.length ? v.reduce((a, b) => a + b, 0) : null; };
    const depSum = { cells: ["Summe", "", "", eur(sumOf(ds.map(([id]) => (p.by_depot[id] || {}).value))), eur(sumOf(ds.map(([id]) => (p.by_depot[id] || {}).unrealized))), gv(sumOf(ds.map(([id]) => (p.by_depot[id] || {}).gain_total))), ""], cls: "sum" };
    const sortedPos = [...p.positions].filter((x) => !(this._hideZero && Math.abs(x.units || 0) < 1e-9))
      .sort((a, b) => this.depotName(a.depot).localeCompare(this.depotName(b.depot)) || String(a.ud).localeCompare(String(b.ud)) || a.name.localeCompare(b.name));
    const posCells = (x) => [esc(this.depotName(x.depot)), esc(x.ud && x.ud !== "-" ? x.ud : ""), `<span title="${esc(x.name)}">${esc(x.name.slice(0, 44))}</span>${x.group ? `<span class="chip">${esc(x.group)}</span>` : ""}`,
        esc(x.isin || ""), numF(x.units), x.last_price === null ? "–" : `${numF(x.last_price, 4)} <span class="muted">${x.price_live ? `live ${esc(x.price_live)}` : esc(dateDe(x.last_price_date))}</span>`,
        eur(x.value), gv(x.unrealized), x.hist_pnl ? gv(x.hist_pnl) : "", gv(x.gain_total),
        btn("Kurs", "price-set", { id: x.id }) + btn("Kurse (CSV)", "price-csv", { id: x.id }) + btn("Buchung", "tx-new", { id: x.id }) + btn("Buchungen", "tx-filter", { id: x.id }) + btn("Bearbeiten", "pos-edit", { id: x.id })];
    const grpKey = (x) => `${x.depot}|${x.ud}|${x.group}`;
    const posRows = [], seenGrp = new Set();
    for (const x of sortedPos) {
      if (!x.group) { posRows.push({ cells: posCells(x) }); continue; }
      const k = grpKey(x); if (seenGrp.has(k)) continue; seenGrp.add(k);
      const members = sortedPos.filter((m) => m.group && grpKey(m) === k), open = this._openGroups.has(k);
      posRows.push({ cls: "grp", attr: `data-act="grp-toggle" data-id="${esc(k)}" title="Klicken für Details"`,
        cells: [esc(this.depotName(x.depot)), esc(x.ud && x.ud !== "-" ? x.ud : ""), `${open ? "▾" : "▸"} ${esc(x.group)}<span class="chip">Gruppe · ${members.length} Positionen</span>`,
          "", "", "", eur(sumOf(members.map((m) => m.value))), gv(sumOf(members.map((m) => m.unrealized))),
          gv(sumOf(members.map((m) => m.hist_pnl || 0))), gv(sumOf(members.map((m) => m.gain_total))), ""] });
      if (open) for (const m of members) posRows.push({ cls: "sub", cells: posCells(m) });
    }
    const visGes = sumOf(sortedPos.map((m) => m.gain_total)) || 0, allGes = p.totals.gain_total || 0;
    if (sortedPos.length) posRows.push({ cls: "sum", cells: ["Summe", "", "", "", "", "", eur(sumOf(sortedPos.map((m) => m.value))), gv(sumOf(sortedPos.map((m) => m.unrealized))),
      gv(p.totals.hist_pnl || 0), gv(allGes), ""] });
    const hiddenNote = Math.abs(allGes - visGes) > 0.005 ? `<div class="muted">G/V historisch und G/V gesamt in der Summenzeile enthalten auch ausgeblendete oder archivierte Positionen (${eur(allGes - visGes)}).</div>` : "";
    let txs = Object.entries(this.D.transactions).filter(([, t]) => !this._posFilter || t.position === this._posFilter).sort((a, b) => b[1].date.localeCompare(a[1].date));
    const more = txs.length > 60 && !this._allTx; if (more) txs = txs.slice(0, 60);
    const txRows = txs.map(([id, t]) => [dateDe(t.date), esc(this.posLabel(t.position)), SIDES[t.side] || t.side, numF(t.units), numF(t.price, 4), eur(t.fees || 0), t.tax != null ? eur(t.tax) : "", esc(t.status), esc(t.note || ""),
      btn("Korrigieren", "tx-edit", { id }) + btn("Löschen", "tx-del", { id }, "d")]);
    const planRows = Object.entries(this.D.plans).filter(([, pl]) => this._showArchived || !pl.archived).map(([id, pl]) => [KINDS[pl.kind] || pl.kind, esc(this.posLabel(pl.position)) + (pl.to_position ? " → " + esc(this.posLabel(pl.to_position)) : ""),
      esc(Object.entries(pl.size).map(([k, v]) => `${v}${k === "percent" ? " %" : k === "amount" ? ` ${SYM}` : " Stk"}`).join("")),
      esc(pl.date ? "einmalig " + dateDe(pl.date) : `${rhythmText(pl.rhythm)}, Tag ${pl.day || 1}, ab ${dateDe(pl.start)}${pl.end ? " bis " + dateDe(pl.end) : ""}`), esc(MODES[pl.price_mode || "close_same_day"]) + (pl.archived ? '<span class="chip">archiviert</span>' : ""),
      btn("Bearbeiten", "plan-edit", { id }) + btn(pl.archived ? "Aktivieren" : "Archivieren", "plan-arch", { id }, pl.archived ? "" : "d")]);
    return `<div class="bar">${btn("+ Neue Position", "pos-new", {}, "p")}${btn("+ Neue Buchung", "tx-new")}${btn("+ Neues Depot", "depot-new")}${btn("+ Neuer Plan", "plan-new")}
      <label><input type="checkbox" data-act="archived" ${this._showArchived ? "checked" : ""}> Archivierte zeigen</label>
      <label><input type="checkbox" data-act="hide-zero" ${this._hideZero ? "checked" : ""}> Positionen mit 0 Stück ausblenden</label>
      <label>Gewinnrechnung ab <input type="date" data-act="pnl-start" value="${esc(this.D.pnl_start || "")}"></label>
      <span class="muted">Bestand zu diesem Tag = Einstand (neutral); davor zählt nichts. Änderung rechnet alles neu.</span></div>
      <h2>Depots</h2>${table([["Depot"], ["Inhaber"], ["Nummer"], ["Wert", "r"], ["G/V offen", "r"], ["G/V gesamt", "r"], [""]], depRows.length ? [...depRows, depSum] : depRows)}
      <h2>Positionen</h2>${table([["Depot"], ["UD"], ["Name"], ["ISIN"], ["Stück", "r"], ["Kurs", "r"], ["Wert", "r"], ["G/V offen", "r"], ["G/V historisch", "r"], ["G/V gesamt", "r"], [""]], posRows)}${hiddenNote}
      <h2>Buchungen ${this._posFilter ? `<span class="chip">${esc(this.posLabel(this._posFilter))}</span> ${btn("Filter aufheben", "tx-filter", { id: "" })}` : ""}</h2>
      ${table([["Datum"], ["Position"], ["Art"], ["Stück", "r"], ["Kurs", "r"], ["Gebühr", "r"], ["Steuer", "r"], ["Status"], ["Notiz"], [""]], txRows)}
      ${more ? btn("Alle Buchungen zeigen", "tx-all") : ""}
      <h2>Pläne (Sparpläne, Umschichtungen)</h2>${table([["Art"], ["Position"], ["Menge"], ["Termin"], ["Kurs"], [""]], planRows)}`;
  }

  tab_bookings() {
    const ov = this.D.booking_overview, f = this._bfilter || "all", month = this._month;
    const cats = Object.entries(this.D.categories).filter(([, c]) => !c.archived).sort((a, b) => a[1].name.localeCompare(b[1].name));
    const catName = (id) => this.D.categories[id]?.name || "ohne Kategorie";
    const opts = (sel) => `<option value="">– keine –</option>` + cats.map(([id, c]) => `<option value="${id}" ${id === sel ? "selected" : ""}>${esc(c.name)}</option>`).join("") + `<option value="${NEW_CAT}">${NEW_CAT_LABEL}</option>`;
    const open = (b) => !b.category || (!b.locked && b.rule === "keine Regel");
    const filters = {
      all: ["Alle", () => true], open: ["Offen (ohne Zuordnung)", open],
      variable: ["Laufende Ausgaben", (b) => !b.item && b.kind !== "transfer" && b.amount < 0], fixed: ["Fixposten", (b) => !!b.item],
      transfer: ["Umbuchungen", (b) => b.kind === "transfer"], income: ["Einnahmen", (b) => b.amount > 0 && b.kind !== "transfer"],
      manual: ["Manuell erfasst", (b) => b.source === "manual"],
    };
    const bs = this._bsort || { key: "date", dir: "desc" };
    const catOf = (b) => (b.item ? this.D.items[b.item]?.name : this.D.categories[b.category]?.name) || "";
    const sortVal = {
      date: (b) => b.date, who: (b) => b.counterparty || "", purpose: (b) => b.purpose || "", amount: (b) => b.amount,
      cat: catOf, src: (b) => (b.source === "manual" ? "manuell" : "Bank") + (open(b) ? " offen" : ""),
    }[bs.key];
    const cmp = (x, y) => (typeof x === "number" ? x - y : String(x).localeCompare(String(y), "de", { sensitivity: "base", numeric: true }));
    const rows = Object.entries(this.D.bookings).filter(([, b]) => b.date.slice(0, 7) === month && filters[f][1](b))
      .sort((a, b) => (bs.dir === "asc" ? 1 : -1) * cmp(sortVal(a[1]), sortVal(b[1])) || b[1].date.localeCompare(a[1].date));
    const accName = (id) => this.D.accounts[id]?.name || "Konto";
    const table_rows = rows.map(([id, b]) => [dateDe(b.date),
      `<span title="${esc(b.purpose)}">${esc((b.counterparty || "").slice(0, 38))}</span>${b.note ? `<div class="muted" style="padding:0">${esc(b.note)}</div>` : ""}`,
      `<span class="muted" style="padding:0" title="${esc(b.purpose)}">${esc((b.purpose || "").slice(0, 60))}</span>`,
      `<span class="${cls(b.amount)}">${eur(b.amount)}</span>`,
      b.item ? `${esc(this.D.items[b.item]?.name || "Posten")}<span class="chip">Fixposten</span>`
        : `<select data-act="bcat" data-id="${id}" data-prev="${esc(b.category || "")}">${opts(b.category)}</select>`,
      (b.source === "manual" ? '<span class="chip">manuell</span>' : '<span class="chip">Bank</span>')
        + (b.kind === "transfer" ? `<span class="chip">Umbuchung → ${esc(accName(b.account))}${b.posted ? " ✓" : ""}</span>` : "") + (open(b) ? '<span class="chip">offen</span>' : "") + this.ruleChip(b),
      (b.counterparty ? btn("Regel", "booking-rule", { id }) : "") + btn("Bearbeiten", "booking-edit", { id }) + btn("Löschen", "booking-del", { id }, "d")]);
    const card = (k, v) => `<div class="card"><div class="k">${esc(k)}</div><div class="v">${v}</div></div>`;
    const catRows = Object.entries(ov.by_category).sort((a, b) => b[1].sum - a[1].sum).map(([id, c]) => [esc(id === "-" ? "ohne Kategorie" : catName(id)), String(c.count), eur(c.sum)]);
    const dflt = month === ymNow() ? todayIso() : month + "-01";
    return `<div class="bar">${this.pager()}<label>Monat <input type="month" data-act="month" value="${esc(month)}"></label>
      <label>Anzeige <select data-act="bfilter">${Object.entries(filters).map(([k, v]) => `<option value="${k}" ${k === f ? "selected" : ""}>${esc(v[0])}</option>`).join("")}</select></label>
      <span class="muted">${ov.count} Umsätze im Monat</span></div>
      <div class="cards">${card("Laufende Ausgaben", eur(ov.variable_expense))}${card("Fixposten (Bank)", eur(ov.fixed_expense))}${card("Umbuchungen (abgehend)", eur(ov.transfers_out))}${card("Sonstige Einnahmen", eur(ov.other_income))}${card("Offen", String(ov.unassigned))}</div>
      <h2>Ausgabe oder Einnahme erfassen</h2>
      <div class="bar card" style="padding:10px"><input id="q_desc" placeholder="Beschreibung, z. B. Einkaufen Edeka" style="min-width:240px">
        <input id="q_amount" type="number" step="0.01" placeholder="Betrag" style="width:110px"><input id="q_date" type="date" value="${dflt}">
        <select id="q_cat" data-prev="">${opts("")}</select><select id="q_dir"><option value="expense">Ausgabe</option><option value="income">Einnahme</option></select>
        ${btn("Hinzufügen", "booking-quick", {}, "p")}</div>
      <h2>Laufende Ausgaben und Einnahmen nach Kategorie</h2>${table([["Kategorie"], ["Anzahl", "r"], ["Summe", "r"]], catRows)}
      <h2>Umsätze</h2>${table([["Datum", "", "date"], ["Gegenseite / Beschreibung", "", "who"], ["Verwendungszweck", "", "purpose"], ["Betrag", "r", "amount"], ["Kategorie / Posten", "", "cat"], ["Herkunft", "", "src"], [""]], table_rows, { act: "bsort", key: bs.key, dir: bs.dir })}`;
  }

  tab_accounts() {
    const sm = this.D.account_summary, rows = sm.accounts.filter((a) => this._showArchived || !this.D.accounts[a.id]?.archived).map((a) => {
      const raw = this.D.accounts[a.id] || {};
      return [esc(a.name), esc(a.bank || ""), esc(raw.owner || ""), esc(a.kind || ""), esc(raw.number || ""), eur(a.balance), esc(dateDe(a.balance_date)),
        a.change === null ? "" : `<span class="${cls(a.change)}">${eur(a.change)}</span>`, spark(a.history),
        btn("Neuer Stand", "bal-new", { id: a.id }, "p") + btn("Verlauf", "bal-hist", { id: a.id }) + btn("Bearbeiten", "acc-edit", { id: a.id }) + btn("Archivieren", "acc-arch", { id: a.id }, "d")];
    });
    return `<div class="bar">${btn("+ Neues Konto", "acc-new", {}, "p")}<label><input type="checkbox" data-act="archived" ${this._showArchived ? "checked" : ""}> Archivierte zeigen</label>
      <b style="margin-left:auto">Summe: ${eur(sm.total)}</b></div>
      ${table([["Konto"], ["Bank"], ["Inhaber"], ["Art"], ["Nummer"], ["Stand", "r"], ["Stand vom"], ["Änderung", "r"], ["Verlauf"], [""]], rows)}`;
  }

  tab_import() {
    const noPrice = this.D.portfolio.positions.filter((x) => x.units > 0 && x.last_price === null).map((x) => esc(x.name));
    return `<h2>Kontoauszug importieren</h2><div class="bar">${btn("Kontoauszug hochladen (PDF oder CSV)", "upload-pdf", {}, "p")}${btn("Import der hochgeladenen Datei: Probelauf", "bimport-dry")}
      <span class="muted">CSV (jede Bank, empfohlen): Spalten werden erkannt und lassen sich zuordnen. PDF nur für bekannte Layouts (VR-Banken, Sparkasse mit Spalten Soll/Haben), streng geprüft: die Salden müssen aufgehen. PDF-Auszüge sind von Bank zu Bank und von Filiale zu Filiale verschieden aufgebaut; wird deines nicht erkannt, nutze CSV oder wandle das PDF mit einem Konverter in CSV um. Danach folgt gleich der Probelauf.</span></div>
      ${this.importLogHtml()}
      <h2>Kurse importieren</h2><div class="bar">${btn("Kurse jetzt abrufen", "refresh", {}, "p")}${btn("Kurse aus CSV-Datei …", "price-csv-pick")}<span class="muted">Automatisch alle 3 Stunden (Aktien und ETFs tagsüber live, Fonds einmal täglich als Schlusskurs). Zweite Quelle: Alpha-Vantage-Schlüssel in den Optionen der Integration. Fonds ohne Online-Kurs: „Kurse aus CSV-Datei …“ oder im Reiter Depot „Kurse (CSV)“ an der Position. Letzter Kurs: ${esc(dateDe(this.D.snapshot.price_date))}${this.D.snapshot.price_live_count ? `, ${this.D.snapshot.price_live_count} live` : ""}</span></div>
      ${noPrice.length ? `<div class="muted">Ohne Kurs: ${noPrice.join(", ")}</div>` : ""}
      <h2>Import</h2><div class="bar">${btn("Probelauf", "import-dry")}${btn("Importieren", "import-real", {}, "d")}
      <span class="muted">Nur für fertige Importpläne: liest <code>finanzcheck_import/import_plan.json</code> im HA-Konfigurationsordner (der Probelauf schreibt nichts). Kontoauszüge importierst du im Reiter „Import“ mit „Kontoauszug hochladen“.</span></div>`;
  }
  do_price_csv_pick() {
    const pos = this.D.portfolio.positions.filter((x) => x.units > 0 || x.units === 0);
    if (!pos.length) { this.toast("Noch keine Positionen im Depot angelegt."); return; }
    this.openForm({ title: "Kurse aus CSV-Datei", submit: "Datei wählen …", fields: [{ n: "pos", l: "Für welche Position?", t: "select", v: pos[0].id, o: pos.map((x) => [x.id, x.name]) }],
      onSubmit: async (v) => { this.do_price_csv(v.pos); } });
  }

  tab_tools() {
    const activeRules = Object.entries(this.D.rules).filter(([, r]) => !r.archived);
    const ruleRows = activeRules.map(([id, r], i) => [String(i + 1), esc(r.pattern) + (r.fallback ? '<span class="chip">erst nach Fixposten</span>' : ""), esc(r.category ? this.catName(r.category) : ""), esc(r.item ? (this.D.items[r.item]?.name || "") : ""),
      esc(r.sign === "out" ? "Ausgaben" : r.sign === "in" ? "Einnahmen" : "alle"),
      (i > 0 ? btn("▲ Hoch", "rule-up", { id }) : "") + (i < activeRules.length - 1 ? btn("▼ Runter", "rule-down", { id }) : "") + btn("Bearbeiten", "rule-edit", { id }) + btn("Löschen", "rule-del", { id }, "d")]);
    return `<h2>Regeln</h2><div class="bar">${btn("Neue Regel", "rule-new", {}, "p")}${btn("Regeln neu anwenden", "rules-apply")}
      <label style="margin-left:12px"><input type="checkbox" data-act="default-rules" ${this.D.default_rules !== false ? "checked" : ""}> Standardregeln für deutsche Händler verwenden</label></div>
      ${table([["Nr.", "r"], ["Wenn der Text enthält"], ["Kategorie"], ["Posten"], ["gilt für"], [""]], ruleRows)}
      <div class="muted">Mehrere Begriffe trennst du mit | (oder). Die erste passende Regel in dieser Reihenfolge gilt; mit „Hoch“ und „Runter“ änderst du sie. Danach folgen deine Fixposten, dann die Standardregeln. Von Hand gesetzte Kategorien werden nie überschrieben. Welche Regel einen Umsatz zugeordnet hat, steht im Reiter Umsätze in der Spalte „Herkunft“.</div>
      ${this.csvProfilesHtml()}
      <h2>Online-Kursabfrage</h2><div class="bar"><label><input type="checkbox" data-act="online-prices" ${this.D.online_prices ? "checked" : ""}> Online-Kursabfrage verwenden (Yahoo, OpenFIGI, optional Alpha Vantage)</label>
      <span class="muted">Ausgeschaltet geht nichts ins Internet; Kurse dann von Hand oder per CSV eintragen. Was gesendet wird: „docs/DATENSCHUTZ.md“ im Repository.</span></div>
      <h2>Einrichtung</h2><div class="bar">${btn("Geführte Einrichtung", "wizard", {}, "p")}${btn("Starterpaket (Kategorien) anlegen", "starter-pack")}${this.D.onboarding?.demo ? btn("Demo-Daten entfernen", "demo-off", {}, "d") : btn("Demo-Daten laden", "demo-on")}${this.D.onboarding?.dismissed ? btn("Checkliste „Erste Schritte“ einblenden", "onb-show") : ""}
      <span class="muted">Das Starterpaket legt fehlende Kategorien an und ändert vorhandene nicht. Demo-Daten gehen nur in einer leeren Installation.</span></div>
      <h2>Daten exportieren</h2><div class="bar">${btn("Alle Daten exportieren (ZIP)", "export")}
      <span class="muted">Enthält alle Daten als JSON und je Tabelle als CSV (Semikolon, UTF-8). Die Datei ist nicht verschlüsselt: sicher aufbewahren.</span></div>
      <h2>Daten wiederherstellen</h2><div class="bar">${btn("Aus Export wiederherstellen …", "restore")}
      <span class="muted">Ersetzt alle jetzigen Daten durch den Inhalt eines Exports (ZIP). Zuerst gibt es eine Vorschau; der jetzige Stand wird vor dem Ersetzen automatisch gesichert.</span></div>
      <h2>Ansicht in Home Assistant</h2><div class="bar">${btn("Dashboard-Vorlage anzeigen", "dash-tpl", {}, "p")}${btn("Grafana einrichten", "grafana-help")}
      <span class="muted">Das Panel hier funktioniert sofort. Wer die Zahlen zusätzlich auf einem eigenen Home-Assistant-Dashboard oder in Grafana sehen will, findet hier die Vorlage und die Anleitung.</span></div>
      <h2>Wartung</h2><div class="bar">${btn("Umbuchungen auf Konten verbuchen …", "transfers-dry")}${btn("Statistik neu aufbauen", "stats")}<span class="muted">Die Statistik für Grafana läuft sonst automatisch 60 s nach jeder Änderung.</span></div>`;
  }

  /* Importprotokoll (T-003) mit Rückgängig (T-036) */
  importLogHtml() {
    const log = this.D.import_log || [], gone = this.D.deleted_count || 0;
    const when = (t) => `${dateDe(String(t || "").slice(0, 10))} ${String(t || "").slice(11, 16)}`;
    const rows = log.slice(0, 10).map((e) => {
      const s = e.stats || {};
      return [when(e.time), this.importFilesShort(e), String(e.added), String(s.duplikate || 0), String(s.geloescht_uebersprungen || 0), String(s.manuell_zugeordnet || 0),
        e.undone ? `<span class="muted">rückgängig ${esc(when(e.undone))}</span>` : `${btn("Details", "import-log-view", { id: e.id })} ${btn("Rückgängig …", "import-undo", { id: e.id }, "d")}`];
    });
    return `<h2>Importprotokoll</h2>${log.length ? table([["Zeit"], ["Datei(en)"], ["Neu", "r"], ["Dubletten", "r"], ["Gelöscht übersprungen", "r"], ["Manuell zugeordnet", "r"], [""]], rows) : '<div class="muted">Noch kein Import protokolliert.</div>'}
      <div class="bar"><span class="muted">Gelöschte Bank-Umsätze, die beim Import nicht wieder angelegt werden: ${gone}.</span>${gone ? btn("Gelöschte Umsätze vergessen", "forget-deleted") : ""}</div>`;
  }
  csvProfilesHtml() {
    const list = this.D.csv_profiles || [];
    const rows = list.map((p) => [esc(p.name || "(ohne Name)"), esc((p.columns || []).slice(0, 6).join(" · ") + ((p.columns || []).length > 6 ? " …" : "")),
      p.used ? esc(dateDe(p.used)) : "", btn("Umbenennen", "csvprof-rename", { id: p.id }) + btn("Löschen", "csvprof-del", { id: p.id }, "d")]);
    return `<h2>CSV-Profile</h2>${list.length ? table([["Name"], ["Spalten"], ["Zuletzt genutzt"], [""]], rows) : '<div class="muted">Noch keine CSV-Zuordnung gemerkt.</div>'}
      <div class="muted">Beim ersten Import einer CSV-Datei merkt sich FinanzCheck die Zuordnung der Spalten. Eine Datei mit denselben Spaltenköpfen wird danach automatisch so gelesen. Hier kannst du einem Profil einen Namen geben oder es löschen, wenn die Zuordnung nicht mehr stimmt (die nächste Datei wird dann wieder neu erkannt). Es bleiben höchstens 10 Profile.</div>`;
  }
  do_csvprof_rename(id) {
    const p = (this.D.csv_profiles || []).find((x) => x.id === id);
    if (!p) return;
    this.openForm({ title: "CSV-Profil umbenennen", submit: "Speichern", fields: [{ n: "name", l: "Name (z. B. die Bank)", v: p.name || "", r: true }],
      onSubmit: async (v) => { if (!v.name.trim()) throw new Error("Bitte einen Namen eingeben"); await this.call("rename_csv_profile", { id, name: v.name.trim() }); } });
  }
  do_csvprof_del(id) { if (ask("Dieses CSV-Profil löschen? Die nächste Datei mit diesen Spalten wird wieder automatisch erkannt.")) this.call("delete_csv_profile", { id }).catch(() => {}); }
  importFilesShort(e) {
    const f = e.files || [];
    if (!f.length) return '<span class="muted">unbekannt</span>';
    const names = f.slice(0, 2).map((x) => esc(x.name)).join(", ");
    return f.length > 2 ? `${names} <span class="muted">+${f.length - 2}</span>` : names;
  }
  importFormatLabel(x) {
    const l = { vr: "VR-Bank", sparkasse: "Sparkasse" }[x.layout];
    return x.format === "csv" ? "CSV" : x.format === "pdf" ? (l ? `PDF (${l})` : "PDF") : "—";
  }
  do_import_log_view(id) {
    const e = (this.D.import_log || []).find((x) => x.id === id);
    if (!e) return;
    const s = e.stats || {};
    const sk = (e.skipped || []).map((x) => [dateDe(x.date), eur(x.amount), esc(x.text || ""), esc(x.reason)]);
    this.showInfo("Importprotokoll", `<div class="muted">${esc(dateDe(String(e.time).slice(0, 10)))} ${esc(String(e.time).slice(11, 16))}</div>
      ${table([["Ergebnis"], ["Anzahl", "r"]], [["Neu importiert", String(e.added)], ["Dubletten (schon vorhanden)", String(s.duplikate || 0)], ["Mögliche Dubletten (importiert)", String(s.moegliche_dubletten || 0)], ["Von dir gelöscht, übersprungen", String(s.geloescht_uebersprungen || 0)],
        ["Manuelle Einträge zugeordnet", String(s.manuell_zugeordnet || 0)], ["Umbuchungen", String(s.umbuchungen || 0)], ["Fixposten zugeordnet", String(s.posten || 0)]])}
      ${(e.files || []).length ? `<h3>Dateien</h3>${table([["Datei"], ["Format"], ["Zeitraum"], ["Umsätze", "r"]], e.files.map((x) => [esc(x.name), esc(this.importFormatLabel(x)),
        x.von && x.bis ? `${esc(dateDe(x.von))} – ${esc(dateDe(x.bis))}` : "", x.anzahl == null ? "" : String(x.anzahl)]))}` : '<div class="muted">Dateiname nicht gespeichert (Import vor dieser Version).</div>'}
      ${this.possibleHtml(e.possible, s.moegliche_dubletten)}
      ${sk.length ? `<h3>Übersprungene Umsätze (bis zu 30)</h3>${table([["Datum"], ["Betrag", "r"], ["Text"], ["Grund"]], sk)}` : '<div class="muted">Es wurde nichts übersprungen.</div>'}`);
  }
  async do_import_undo(id) {
    let r;
    try { r = await this.call("undo_import", { id, dry_run: true }); } catch (e) { return; }
    const n = r.entfernt ?? 0, m = r.manuell_wiederhergestellt ?? 0;
    const head = m ? `Es werden ${n} Umsätze dieses Imports entfernt und ${m} manuelle Einträge wiederhergestellt.` : `Es werden ${n} Umsätze dieses Imports entfernt.`;
    this.showInfo("Import rückgängig machen (Vorschau)", `<div>${esc(head)}</div>
      ${r.bearbeitet ? `<div class="err">${esc(`${r.bearbeitet} davon hast du von Hand zugeordnet; diese Zuordnung geht verloren.`)}</div>` : ""}
      ${r.verbucht ? `<div class="err">${esc(`${r.verbucht} davon sind schon im Kontostand verbucht; der Kontostand wird nicht zurückgesetzt.`)}</div>` : ""}
      <div class="muted">Die Umsätze lassen sich danach durch erneutes Einlesen der Datei wieder importieren. Der Stand der Lückenprüfung bleibt unverändert.</div>`, btn("Jetzt rückgängig machen", "import-undo-go", { id }, "d"));
  }
  async do_import_undo_go(id) {
    if (!ask("Diesen Import wirklich rückgängig machen?")) return;
    try {
      const r = await this.call("undo_import", { id, dry_run: false });
      this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
      this.toast(`${r.entfernt ?? 0} Umsätze entfernt`);
    } catch (e) { /* Toast kam schon */ }
  }
  async do_forget_deleted() {
    if (!ask("Gemerkte gelöschte Umsätze vergessen? Sie kommen beim nächsten Import derselben Datei wieder.")) return;
    try { const r = await this.call("forget_deleted_bookings", {}); this.toast(`${r.vergessen ?? 0} gemerkte Umsätze vergessen`); } catch (e) { /* Toast kam schon */ }
  }

  /* ---------- Formulare ---------- */
  openForm({ title, fields, submit = "Speichern", onSubmit, note = "", onCancel = null, cancelLabel = "Abbrechen", extra = [], modal = false }) {
    const wrap = document.createElement("div"); wrap.className = "overlay";
    const input = (f) => {
      const id = `f_${f.n}`;
      if (f.t === "select") return `<select id="${id}">${f.o.map(([v, l]) => `<option value="${esc(v)}" ${String(v) === String(f.v ?? "") ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
      if (f.t === "check") return `<input type="checkbox" id="${id}" ${f.v ? "checked" : ""}>`;
      if (f.t === "area") return `<textarea id="${id}" rows="4">${esc(f.v ?? "")}</textarea>`;
      return `<input id="${id}" type="${f.t === "number" ? "number" : f.t || "text"}" ${f.t === "number" ? 'step="any"' : ""} value="${esc(f.v ?? "")}">`;
    };
    wrap.innerHTML = trHtml(`<form class="modal"><h3>${esc(title)}</h3>${note ? `<div class="hint">${esc(note)}</div>` : ""}${fields.map((f) => `<label${f.w ? ` data-when="${esc(f.w[0])}:${esc(f.w[1])}"` : ""}>${esc(f.l)}${f.r ? " *" : ""}${input(f)}${f.h ? `<span class="hint">${esc(f.h)}</span>` : ""}</label>`).join("")}
      <div class="err" hidden></div><div class="bar foot">${extra.map((x, i) => `<button class="b" type="button" data-extra="${i}">${esc(x.label)}</button>`).join("")}<button class="b p" type="submit">${esc(submit)}</button><button class="b" type="button" data-close>${esc(cancelLabel)}</button></div></form>`);
    const form = wrap.querySelector("form"), err = wrap.querySelector(".err");
    // Felder, die nur zu einer bestimmten Auswahl gehören (w: [Feldname, Wert]), ein-/ausblenden
    const refresh = () => form.querySelectorAll("label[data-when]").forEach((lb) => {
      const [n, val] = lb.dataset.when.split(":"); const el = form.querySelector(`#f_${n}`);
      lb.style.display = el && el.value === val ? "" : "none";
    });
    form.addEventListener("change", refresh); refresh();
    wrap.addEventListener("click", (e) => {
      if (e.target.dataset?.extra !== undefined) { wrap.remove(); extra[Number(e.target.dataset.extra)].fn(); return; }
      if ((e.target === wrap && !modal) || e.target.hasAttribute("data-close")) { wrap.remove(); if (onCancel) onCancel(); }
    });
    // Auswahlfelder mit "+ Neue Kategorie …": Dialog öffnen, neue Kategorie gleich auswählen
    form.querySelectorAll("select").forEach((s) => { s.dataset.prev = s.value; });
    form.addEventListener("change", (e) => {
      const sel = e.target;
      if (sel.tagName !== "SELECT") return;
      if (sel.value === NEW_CAT) this.newCategoryInline(sel, {});
      else sel.dataset.prev = sel.value;
    });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const v = {};
      for (const f of fields) { const el = form.querySelector(`#f_${f.n}`); v[f.n] = f.t === "check" ? el.checked : el.value.trim(); }
      try { await onSubmit(v); wrap.remove(); } catch (ex) { err.hidden = false; err.textContent = trText(ex.message || String(ex)); }
    });
    this.shadowRoot.appendChild(wrap);
    wrap.querySelector("input,select,textarea")?.focus();
  }
  showInfo(title, html, right = "") {  // right: Aktionsknöpfe, stehen rechts direkt vor „Schließen“
    const wrap = document.createElement("div"); wrap.className = "overlay";
    wrap.innerHTML = trHtml(`<div class="modal"><h3>${esc(title)}</h3>${html}<div class="bar foot">${right}<button class="b${right ? "" : " p"}" data-close>Schließen</button></div></div>`);
    wrap.addEventListener("click", (e) => { if (e.target === wrap || e.target.hasAttribute("data-close")) wrap.remove(); });
    this.shadowRoot.appendChild(wrap);
    return wrap;
  }

  /* ---------- Ansicht in Home Assistant: Dashboard-Vorlage und Grafana ---------- */
  _entityId(key) {  // Entitäts-ID eines Sensors über den translation_key (die ID hängt von der Sprache bei der Installation ab)
    for (const [id, e] of Object.entries(this._hass?.entities || {})) if (e.platform === "finanzcheck" && e.translation_key === key) return id;
    return null;
  }
  dashboardYaml() {
    const missing = [], t = (de) => JSON.stringify(trText(de));  // in Anführungszeichen: Doppelpunkte im Text bleiben gültiges YAML
    const row = (kind, key, de) => {
      let id;
      if (kind === "stat") id = `finanzcheck:${key}`;
      else { id = this._entityId(key); if (!id) { missing.push(key); id = `sensor.finanzcheck_${key}`; } }
      return `          - entity: ${id}\n            name: ${t(de)}`;
    };
    const entities = (kind, list) => ["        entities:", ...list.map(([k, n]) => row(kind, k, n))];
    const yaml = [
      `# ${trText("FinanzCheck-Dashboard (Vorlage)")}`,
      "title: FinanzCheck", "views:", "  - title: FinanzCheck", "    path: finanzcheck", "    icon: mdi:wallet", "    cards:",
      "      - type: custom:finanzcheck-month-card", `        title: ${t("Laufende Ausgaben pro Monat nach Kategorie")}`,
      "      - type: entities", `        title: ${t("Aktueller Monat")}`,
      ...entities("sensor", [["plan_income", "Einnahmen Plan"], ["actual_income", "Einnahmen Ist"], ["plan_expense", "Ausgaben Plan"], ["actual_expense", "Ausgaben Ist"], ["variable_expense", "Laufende Ausgaben"], ["plan_balance", "Saldo Plan"]]),
      "      - type: entities", `        title: ${t("Vermögen")}`,
      ...entities("sensor", [["net_worth", "Vermögen gesamt"], ["accounts_total", "Kontostände gesamt"], ["portfolio_value", "Depotwert"], ["portfolio_cost", "Depot Einstandswert"], ["portfolio_unrealized", "Depot Gewinn/Verlust (offen)"], ["portfolio_gain_all", "Depot Gewinn/Verlust seit Kauf"]]),
      "      - type: statistics-graph", `        title: ${t("Vermögen im Verlauf")}`, "        chart_type: line", "        period: day", "        days_to_show: 365", "        stat_types: [mean]",
      ...entities("stat", [["net_worth", "Vermögen gesamt"], ["accounts_total", "Kontostände gesamt"], ["portfolio_value", "Depotwert"]]),
      "      - type: statistics-graph", `        title: ${t("Ausgaben pro Monat: Plan und Ist")}`, "        chart_type: bar", "        period: month", "        days_to_show: 365", "        stat_types: [mean]",
      ...entities("stat", [["plan_expense_month", "Ausgaben Plan"], ["actual_expense_month", "Ausgaben Ist"]]),
    ];
    return { yaml: yaml.join("\n") + "\n", missing };
  }
  do_dash_tpl() {
    const { yaml, missing } = this.dashboardYaml();
    const wrap = this.showInfo("Dashboard-Vorlage", `<div class="muted">Nur Standardkarten von Home Assistant (Entitäten, Statistikdiagramm) und die mitgelieferte Karte „custom:finanzcheck-month-card“. Es muss nichts zusätzlich installiert werden; die Monatskarte lädt die Integration selbst.</div>
      <ol><li>Einstellungen → Dashboards → „Dashboard hinzufügen“ → Neues Dashboard von Grund auf. Nicht die Seite „Übersicht“ bearbeiten: Dort gibt es keinen Raw-Editor.</li>
      <li>Dashboard öffnen → Stift (Bearbeiten) → ⋮ → „Raw-Konfigurationseditor“. Fehlt der Punkt, im Benutzerprofil den „Erweiterten Modus“ einschalten.</li>
      <li>Den gesamten Inhalt durch die Vorlage unten ersetzen und speichern. Für ein vorhandenes Dashboard nur den Block ab „- title: FinanzCheck“ unter „views:“ einfügen.</li></ol>
      <textarea id="fc_yaml" class="yaml" readonly rows="14"></textarea>
      <div class="muted">Die Monatskarte zeigt Daten nur für Administratoren. Die Verlaufsdiagramme brauchen Langzeitstatistik: Sie entsteht erst, wenn echte Daten (keine Demo-Daten) vorhanden sind. Bei Bedarf im Reiter „Einstellungen“ „Statistik neu aufbauen“ drücken.</div>
      ${missing.length ? `<div class="err">Entitäten nicht gefunden: ${esc(missing.join(", "))}. Bitte die Entitäts-IDs unter Einstellungen → Geräte &amp; Dienste → FinanzCheck prüfen.</div>` : ""}`, btn("In Zwischenablage kopieren", "copy-yaml", {}, "p"));
    wrap.querySelector("#fc_yaml").value = yaml;
  }
  do_copy_yaml() {
    const ta = this.shadowRoot.querySelector("#fc_yaml"); if (!ta) return;
    const done = () => this.toast("In die Zwischenablage kopiert");
    const fallback = () => { ta.focus(); ta.select(); try { document.execCommand("copy"); done(); } catch (e) { this.toast("Bitte den Text markieren und mit Strg+C kopieren", true); } };
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(ta.value).then(done, fallback); else fallback();
  }
  do_grafana_help() {
    this.showInfo("Grafana einrichten", `<div class="muted">Grafana ist optional und für Fortgeschrittene. Es liest die Langzeitstatistik der Integration direkt aus der Home-Assistant-Datenbank.</div>
      <h3>Voraussetzungen</h3><ul>
      <li>Grafana (eigener Server oder Add-on), erreichbar im Heimnetz.</li>
      <li>Home Assistant nutzt als Recorder-Datenbank MariaDB oder MySQL (recorder: db_url). Mit der Standard-Datenbank SQLite funktioniert dieses Dashboard nicht.</li>
      <li>In Grafana eine Datenquelle vom Typ MySQL zur Home-Assistant-Datenbank, am besten mit einem Benutzer, der nur lesen darf.</li>
      <li>Langzeitstatistik ist vorhanden (echte Daten; entsteht nach Änderungen automatisch, sonst „Statistik neu aufbauen“).</li></ul>
      <h3>Einrichten</h3><ol>
      <li>Datei „grafana/FinanzCheck-Grafana.json“ aus dem Repository herunterladen.</li>
      <li>Grafana → Dashboards → Neu → „Importieren“ → Datei hochladen → bei „MariaDB“ die eigene MySQL-Datenquelle wählen.</li></ol>
      <div class="muted">Ausführliche Anleitung mit Fehlersuche: „docs/GRAFANA.md“ im Repository (https://github.com/Reluca/ha-finanzcheck).</div>`);
  }

  /* ---------- Ereignisse ---------- */
  _onChange(e) {
    const t = e.target, act = t.dataset?.act;
    if (t.tagName === "SELECT" && t.value !== NEW_CAT) t.dataset.prev = t.value;
    if (act === "month" && t.value) { this._month = t.value; this.load(); }
    else if (act === "archived") { this._showArchived = t.checked; this.render(); }
    else if (act === "hide-zero") { this._hideZero = t.checked; try { localStorage.setItem("fc_hide_zero", t.checked ? "1" : "0"); } catch (e) { /* ohne Speicher weiter */ } this.render(); }
    else if (act === "bcat" && t.value === NEW_CAT) {
      const b = this.D.bookings[t.dataset.id];
      this.newCategoryInline(t, { direction: b && b.amount > 0 ? "income" : "expense",
        onDone: (cid) => this.call("update_booking", { id: t.dataset.id, category: cid }).then(() => { this.toast("Kategorie gespeichert"); this.offerRule(t.dataset.id); }) });
    }
    else if (act === "bcat") {
      this.call("update_booking", { id: t.dataset.id, category: t.value || null }).then(() => { this.toast("Kategorie gespeichert"); if (t.value) this.offerRule(t.dataset.id); }).catch(() => {});
    } else if (t.id === "q_cat" && t.value === NEW_CAT) {
      this.newCategoryInline(t, { direction: this.shadowRoot.querySelector("#q_dir")?.value === "income" ? "income" : "expense" });
    } else if (act === "bfilter") { this._bfilter = t.value; this.render(); }
    else if (act === "online-prices") {
      this.call("set_online_prices", { enabled: t.checked }).then(() => this.toast(t.checked ? "Online-Kursabfrage eingeschaltet, Kurse werden abgerufen." : "Online-Kursabfrage ausgeschaltet. Es wird nichts mehr ins Internet gesendet.")).catch(() => {});
    }
    else if (act === "default-rules") {
      this.call("set_default_rules", { enabled: t.checked }).then(() => this.toast("Gespeichert. Mit „Regeln neu anwenden“ (Reiter Umsätze) auch für vorhandene Umsätze übernehmen.")).catch(() => {});
    }
    else if (act === "pnl-start" && t.value) {
      this.call("set_pnl_start", { date: t.value }).then(() => this.toast("Startdatum gespeichert, alles wird neu berechnet")).catch(() => {});
    }
    else if (act === "actual") {
      const data = { id: t.dataset.id, month: this._month }; if (t.value !== "") data.amount = Number(t.value);
      this.call("set_actual", data).then(() => this.toast("Ist-Betrag gespeichert")).catch(() => {});
    }
  }
  _onClick(e) {
    const el = e.target.closest("[data-act]"); if (!el || el.tagName === "INPUT" || el.tagName === "SELECT") return;
    const act = el.dataset.act, id = el.dataset.id;
    if (act === "tab") { this._tab = el.dataset.tab; this.render(); }
    else if (act === "reload") this.load();
    else if (act === "tx-filter") { this._posFilter = id || ""; this._tab = "depot"; this.render(); }
    else if (act === "tx-all") { this._allTx = true; this.render(); }
    else if (this["do_" + act.replace(/-/g, "_")]) this["do_" + act.replace(/-/g, "_")](id);
  }

  do_bsort(key) {
    const cur = this._bsort || { key: "date", dir: "desc" };
    this._bsort = cur.key === key ? { key, dir: cur.dir === "asc" ? "desc" : "asc" } : { key, dir: key === "date" || key === "amount" ? "desc" : "asc" };
    this.render();
  }
  do_grp_toggle(id) { if (this._openGroups.has(id)) this._openGroups.delete(id); else this._openGroups.add(id); this.render(); }

  /* ---------- Aktionen: Posten & Kategorien ---------- */
  do_cat_new() {
    this.openForm({ title: "Neue Kategorie", fields: [
      { n: "name", l: "Name", r: true }, { n: "direction", l: "Richtung", t: "select", v: "expense", o: Object.entries(DIRS) },
      { n: "icon", l: "Symbol (z. B. mdi:home)", h: "optional" },
      { n: "auto", l: "Beträge gelten ab Fälligkeit automatisch als Ist (Gehalt, Rente, Dauerauftrag)", t: "check", v: false }],
    onSubmit: (v) => this.call("add_category", { name: v.name, direction: v.direction, auto_actual: v.auto, ...(v.icon ? { icon: v.icon } : {}) }) });
  }
  /* Legt eine Kategorie an, ohne die Ansicht neu zu laden (offene Formulare und Eingaben bleiben erhalten),
     trägt sie in alle Kategorie-Auswahlfelder ein und wählt sie in `sel` aus. Abbrechen stellt die vorherige Auswahl wieder her. */
  newCategoryInline(sel, { direction = "", onDone = null } = {}) {
    const before = sel.dataset.prev ?? "";
    const back = () => { sel.value = [...sel.options].some((o) => o.value === before) ? before : ""; };
    this.openForm({ title: "Neue Kategorie", onCancel: back, fields: [
      { n: "name", l: "Name", r: true }, { n: "direction", l: "Richtung", t: "select", v: direction || "expense", o: Object.entries(DIRS) },
      { n: "icon", l: "Symbol (z. B. mdi:home)", h: "optional" },
      { n: "auto", l: "Beträge gelten ab Fälligkeit automatisch als Ist (Gehalt, Rente, Dauerauftrag)", t: "check", v: false }],
    onSubmit: async (v) => {
      const data = { name: v.name, direction: v.direction, auto_actual: v.auto, ...(v.icon ? { icon: v.icon } : {}) };
      let r;
      try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "add_category", data }); }
      catch (e) { throw new Error(e.message || JSON.stringify(e)); }
      const cid = r.id;
      this.D.categories[cid] = { ...data, archived: false, extra_fields: [] };
      const short = sel.dataset.act === "bcat" || sel.id === "q_cat";
      for (const s of this.shadowRoot.querySelectorAll("select")) {
        const newOpt = [...s.options].find((o) => o.value === NEW_CAT);
        if (!newOpt) continue;
        const o = document.createElement("option"); o.value = cid; o.textContent = s.dataset.act === "bcat" || s.id === "q_cat" ? v.name : `${v.name} (${DIRS[v.direction] || v.direction})`;
        s.insertBefore(o, newOpt);
      }
      sel.value = cid; sel.dataset.prev = cid;
      this.toast(`Kategorie „${v.name}“ angelegt`);
      if (onDone) await onDone(cid);
    } });
  }
  do_cat_edit(id) {
    const c = this.D.categories[id];
    this.openForm({ title: "Kategorie bearbeiten", fields: [{ n: "name", l: "Name", v: c.name }, { n: "icon", l: "Symbol", v: c.icon || "" },
      { n: "auto", l: "Beträge gelten ab Fälligkeit automatisch als Ist", t: "check", v: !!c.auto_actual }, { n: "archived", l: "Archiviert", t: "check", v: c.archived }],
      onSubmit: (v) => this.call("update_category", { id, name: v.name, ...(v.icon ? { icon: v.icon } : {}), auto_actual: v.auto, archived: v.archived }) });
  }
  itemFields(it, adding) {
    const x = it?.extra || {};
    return [{ n: "name", l: "Name", v: it?.name, r: true }, { n: "category", l: "Kategorie", t: "select", v: it?.category, o: this.catOptionsNew() },
      ...(adding ? [{ n: "amount", l: `Betrag pro Fälligkeit (${CUR})`, t: "number", r: true }, { n: "amount_from", l: "gilt ab Monat", t: "month", v: ymNow() }] : []),
      ...(adding ? [] : [{ n: "start", l: "Gültig ab Monat", t: "month", v: it?.start || "", h: "Vor diesem Monat wird nichts geplant" },
        { n: "end", l: "Gültig bis Monat (leer = unbefristet)", t: "month", v: it?.end || "" }]),
      ...rhythmFields(it?.rhythm || { every: 1 }),
      { n: "due_day", l: "Fälligkeitstag im Monat", v: it?.due_day ?? 1, h: "1–31 oder „end“ für Monatsende" },
      { n: "auto", l: "Ist automatisch (Gehalt, Dauerauftrag …)", t: "select", v: it?.auto_actual == null ? "" : it.auto_actual ? "yes" : "no",
        o: [["", "wie Kategorie"], ["yes", "ja – gilt ab Fälligkeit als Ist"], ["no", "nein – Ist selbst eintragen"]] },
      { n: "wer", l: "Wer (Name)", v: x.Wer || "" }, { n: "nr", l: "Vertragsnummer", v: x.Vertragsnummer || "" }, { n: "note", l: "Notiz", v: it?.note || "" }];
  }
  autoValue(v) { return v === "yes" ? true : v === "no" ? false : null; }
  itemExtra(v, old = {}) { const e = { ...old }; for (const [k, val] of [["Wer", v.wer], ["Vertragsnummer", v.nr]]) { if (val) e[k] = val; else delete e[k]; } return e; }
  do_item_new() {
    this.openForm({ title: "Neuer Posten", fields: this.itemFields(null, true), onSubmit: (v) => this.call("add_item", {
      name: v.name, category: v.category, amount: Number(v.amount), amount_from: v.amount_from, rhythm: readRhythm(v),
      ...(parseDue(v.due_day) ? { due_day: parseDue(v.due_day) } : {}), auto_actual: this.autoValue(v.auto), extra: this.itemExtra(v), ...(v.note ? { note: v.note } : {}) }) });
  }
  do_item_edit(id) {
    const it = this.D.items[id];
    this.openForm({ title: "Posten bearbeiten", fields: this.itemFields(it, false), onSubmit: (v) => this.call("update_item", {
      id, name: v.name, category: v.category, rhythm: readRhythm(v), ...(v.start ? { start: v.start } : {}), end: v.end || null, ...(parseDue(v.due_day) ? { due_day: parseDue(v.due_day) } : {}),
      auto_actual: this.autoValue(v.auto), extra: this.itemExtra(v, it.extra), note: v.note }) });
  }
  do_item_amount(id) {
    const it = this.D.items[id];
    this.openForm({ title: `Betrag ändern: ${it.name}`, note: `Aktuell ${eur(curAmount(it, ymNow()))}. Frühere Monate bleiben unverändert.`, fields: [
      { n: "amount_from", l: "Neuer Betrag gilt ab Monat", t: "month", v: ymNow() }, { n: "amount", l: `Neuer Betrag (${CUR})`, t: "number", r: true }],
    onSubmit: (v) => this.call("set_amount", { id, amount_from: v.amount_from, amount: Number(v.amount) }) });
  }
  do_item_arch(id) { const it = this.D.items[id]; this.call("update_item", { id, archived: !it.archived }).catch(() => {}); }

  /* ---------- Aktionen: Depot ---------- */
  do_depot_new() { this.depotForm(null); }
  do_depot_edit(id) { this.depotForm(id); }
  depotForm(id) {
    const d = id ? this.D.depots[id] : null;
    this.openForm({ title: d ? "Depot bearbeiten" : "Neues Depot", fields: [
      { n: "name", l: "Name", v: d?.name, r: true }, { n: "owners", l: "Inhaber (mit Komma trennen)", v: (d?.owners || []).join(", "), r: true },
      { n: "number", l: "Depotnummer", v: d?.number || "" }, { n: "bank", l: "Bank", v: d?.bank || "" }, { n: "kind", l: "Art", v: d?.kind || "" },
      ...(d ? [{ n: "archived", l: "Archiviert", t: "check", v: d.archived }] : [])],
    onSubmit: (v) => this.call(d ? "update_depot" : "add_depot", { ...(d ? { id, archived: v.archived } : {}), name: v.name,
      owners: v.owners.split(",").map((s) => s.trim()).filter(Boolean), ...(v.number ? { number: v.number } : {}), ...(v.bank ? { bank: v.bank } : {}), ...(v.kind ? { kind: v.kind } : {}) }) });
  }
  do_pos_new() { this.posForm(null); }
  do_pos_edit(id) { this.posForm(id); }
  posForm(id) {
    const p = id ? this.D.positions[id] : null;
    this.openForm({ title: p ? "Position bearbeiten" : "Neue Position", fields: [
      { n: "name", l: "Name", v: p?.name, r: true }, { n: "isin", l: "ISIN", v: p?.isin || "", h: "Für die automatische Kursabfrage" },
      { n: "depot", l: "Depot", t: "select", v: p?.depot || "", o: this.depotOptions() }, { n: "ud", l: "Unterdepot", v: p?.ud || "" }, { n: "group", l: "Gruppe (z. B. VermögenPlus)", v: p?.group || "" },
      { n: "hist_pnl", l: `Gewinn/Verlust bis Startdatum (${CUR}, historisch)`, t: "number", v: p?.hist_pnl ?? "", h: "Gesamt seit Kauf bis zum Tag vor dem Startdatum der Gewinnrechnung (Verlust mit Minus). Leer = kein Wert." },
      ...(p ? [{ n: "symbol", l: "Kurssymbol (leer = neu suchen)", v: p.symbol || "" }, { n: "archived", l: "Archiviert", t: "check", v: p.archived }]
        : [{ n: "cur_price", l: `Aktueller Kurs pro Stück (${CUR}, optional)`, t: "number", h: "Ohne ISIN lässt sich der Kurs später mit „Kurs setzen“ ergänzen." }, { n: "cur_date", l: "Der aktuelle Kurs gilt für den", t: "date", v: todayIso() }])],
    onSubmit: async (v) => {
      const cur = p ? null : this.currentPrice(v.cur_price, "", 0);
      const r = await this.call(p ? "update_position" : "add_position", { ...(p ? { id, symbol: v.symbol, archived: v.archived } : {}), name: v.name,
        ...(v.isin ? { isin: v.isin } : {}), ...(v.depot ? { depot: v.depot } : {}), ...(v.ud ? { ud: v.ud } : {}), ...(v.group ? { group: v.group } : {}),
        ...(v.hist_pnl !== "" && v.hist_pnl !== undefined ? { hist_pnl: Number(v.hist_pnl) } : p ? { hist_pnl: null } : {}) });
      if (cur !== null && r && r.id) await this.call("set_price", { position: r.id, date: v.cur_date || todayIso(), price: cur });
      return r;
    } });
  }
  do_price_set(id) {
    const p = this.D.positions[id], last = this.D.last_prices[id];
    const units = (this.D.portfolio.positions.find((x) => x.id === id) || {}).units || 0;
    this.openForm({ title: `Kurs setzen: ${p.name}`, note: last ? `Letzter Kurs: ${numF(last.price, 4)} vom ${dateDe(last.date)}` : "Noch kein Kurs vorhanden.", fields: [
      { n: "date", l: "Datum", t: "date", v: todayIso() }, { n: "price", l: `Kurs pro Stück (${CUR})`, t: "number" },
      ...(units > 0 ? [{ n: "value", l: `oder aktueller Gesamtwert der Position (${CUR})`, t: "number", h: `wird durch die Stückzahl (${numF(units, 4)}) geteilt` }] : [])],
    onSubmit: (v) => {
      const price = this.currentPrice(v.price, v.value, units);
      if (price === null) throw new Error("Bitte den Kurs oder den Gesamtwert eintragen");
      return this.call("set_price", { position: id, date: v.date, price });
    } });
  }
  /* Kurse aus einer CSV-Datei (Rücknahmepreise einer Fondsgesellschaft, Börsen-/Portal-Export): Datei wählen, Probelauf, Spalten prüfen, importieren */
  do_price_csv(id) {
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".csv,.txt,text/csv,text/plain";
    inp.addEventListener("change", () => this.priceCsvFile(id, (inp.files || [])[0]));
    inp.click();
  }
  async readTextFile(file) {
    const buf = await file.arrayBuffer();
    try { return new TextDecoder("utf-8", { fatal: true }).decode(buf); } catch (e) { return new TextDecoder("windows-1252").decode(buf); }  // Excel/Windows-Export
  }
  async priceCsvFile(id, file) {
    if (!file) return;
    if (file.size > 2_500_000) { this.toast("Datei zu groß (höchstens 2,5 MB)", true); return; }
    const pos = this.D.positions[id];
    let text, r;
    try { text = await this.readTextFile(file); r = await this.call("import_prices", { position: id, csv: text, dry_run: true }); } catch (e) { return; }
    const colOpts = (r.headers || []).map((h, i) => [String(i), `${i + 1}: ${h || "(ohne Name)"}`]);
    const sample = (r.beispiele || []).map(([d, v]) => `${dateDe(d)} ${numF(v, 4)}`).join(" · ");
    this.openForm({ title: `Kurse importieren: ${pos?.name || ""}`, submit: "Importieren", modal: true,
      note: `${r.count} Kurse vom ${dateDe(r.first)} bis ${dateDe(r.last)} gefunden (${r.neu} neu, ${r.geaendert} ändern vorhandene Kurse${r.skipped ? `, ${r.skipped} Zeilen übersprungen` : ""}). Zuletzt: ${sample}`,
      fields: [{ n: "date_col", l: "Spalte mit dem Datum", t: "select", v: String(r.date_col), o: colOpts },
        { n: "price_col", l: "Spalte mit dem Kurs", t: "select", v: String(r.price_col), o: colOpts },
        { n: "date_order", l: "Datumsformat", t: "select", v: "dmy", o: [["dmy", "Tag.Monat.Jahr (31.01.2026)"], ["mdy", "Monat/Tag/Jahr (01/31/2026)"]] }],
      onSubmit: async (v) => {
        const res = await this.call("import_prices", { position: id, csv: text, dry_run: false, date_col: Number(v.date_col), price_col: Number(v.price_col), date_order: v.date_order });
        this.toast(`${res.neu} neue und ${res.geaendert} geänderte Kurse übernommen (${dateDe(res.first)} bis ${dateDe(res.last)})`);
      } });
  }
  do_tx_new(id) {
    this.openForm({ title: "Neue Buchung", note: "Nur ein Eintrag in FinanzCheck, es wird keine Order ausgelöst.", fields: [
      { n: "position", l: "Position", t: "select", v: id || "", o: this.posOptions() }, { n: "date", l: "Datum", t: "date", v: todayIso() },
      { n: "side", l: "Art", t: "select", v: "buy", o: Object.entries(SIDES) }, { n: "units", l: "Stück / Anteile", t: "number", r: true },
      { n: "price", l: `Kurs (${CUR})`, t: "number", r: true }, { n: "fees", l: `Gebühren (${CUR})`, t: "number", v: 0 }, { n: "tax", l: `Steuern (${CUR}, nur Info)`, t: "number" }, { n: "note", l: "Notiz" }],
    onSubmit: (v) => this.call("add_transaction", { position: v.position, date: v.date, side: v.side, units: Number(v.units), price: Number(v.price),
      fees: Number(v.fees || 0), ...(v.tax !== "" ? { tax: Number(v.tax) } : {}), note: v.note }) });
  }
  do_tx_edit(id) {
    const t = this.D.transactions[id];
    this.openForm({ title: "Buchung korrigieren", note: `${this.posLabel(t.position)} · ${SIDES[t.side]} · Status ${t.status}. Nach der Korrektur gilt sie als bestätigt.`, fields: [
      { n: "date", l: "Datum", t: "date", v: t.date }, { n: "units", l: "Stück / Anteile", t: "number", v: t.units }, { n: "price", l: `Kurs (${CUR})`, t: "number", v: t.price },
      { n: "fees", l: `Gebühren (${CUR})`, t: "number", v: t.fees || 0 }, { n: "note", l: "Notiz", v: t.note || "" },
      ...(t.side === "sell" && t.slot ? [{ n: "pair", l: "Kaufteil der Umschichtung neu berechnen (wenn nicht bestätigt)", t: "check", v: true }] : [])],
    onSubmit: (v) => this.call("update_transaction", { id, date: v.date, units: Number(v.units), price: Number(v.price), fees: Number(v.fees || 0), note: v.note, recompute_pair: v.pair !== false }) });
  }
  do_tx_del(id) { if (ask("Diese Buchung wirklich löschen?")) this.call("delete_transaction", { id }).catch(() => {}); }
  do_plan_new() {
    this.openForm({ title: "Neuer Plan", note: "Bucht am Fälligkeitstag automatisch mit dem Kurs nach Einstellung (nur Eintrag in FinanzCheck).", fields: [
      { n: "kind", l: "Art", t: "select", v: "buy", o: Object.entries(KINDS) }, { n: "position", l: "Position (Kauf/Verkauf bzw. Quelle)", t: "select", o: this.posOptions() },
      { n: "to_position", l: "Ziel-Position (nur Umschichtung)", t: "select", o: this.posOptions(true) },
      { n: "size_type", l: "Menge als", t: "select", v: "amount", o: [["amount", `Betrag (${CUR})`], ["units", "Stückzahl"], ["percent", "Prozent des Bestands"]] }, { n: "size_val", l: "Menge", t: "number", r: true },
      { n: "mode", l: "Termin", t: "select", v: "recurring", o: [["once", "einmalig"], ["recurring", "wiederkehrend"]] },
      { n: "date", l: "Datum (nur einmalig)", t: "date", v: todayIso() }, { n: "start", l: "Start (nur wiederkehrend)", t: "date", v: todayIso() },
      { n: "every", l: "alle N Monate (nur wiederkehrend)", t: "number", v: 1 }, { n: "day", l: "Tag im Monat", t: "number", v: 1 }, { n: "end", l: "Ende (optional)", t: "date" },
      { n: "price_mode", l: "Kurs", t: "select", v: "close_same_day", o: Object.entries(MODES) }, { n: "fees", l: `Gebühren je Buchung (${CUR})`, t: "number", v: 0 }],
    onSubmit: (v) => {
      const d = { kind: v.kind, position: v.position, size: { [v.size_type]: Number(v.size_val) }, price_mode: v.price_mode, fees: Number(v.fees || 0) };
      if (v.kind === "switch") d.to_position = v.to_position;
      if (v.mode === "once") d.date = v.date; else { d.rhythm = { every: Number(v.every), from: v.start.slice(0, 7) }; d.day = Number(v.day); d.start = v.start; if (v.end) d.end = v.end; }
      return this.call("add_plan", d);
    } });
  }
  do_plan_edit(id) {
    const p = this.D.plans[id];
    this.openForm({ title: "Plan bearbeiten", note: "Bereits gebuchte Termine bleiben unverändert.", fields: [
      { n: "size_type", l: "Menge als", t: "select", v: Object.keys(p.size)[0], o: [["amount", `Betrag (${CUR})`], ["units", "Stückzahl"], ["percent", "Prozent"]] }, { n: "size_val", l: "Menge", t: "number", v: Object.values(p.size)[0] },
      { n: "price_mode", l: "Kurs", t: "select", v: p.price_mode || "close_same_day", o: Object.entries(MODES) },
      { n: "overrides", l: "Einzeltermine (JSON)", t: "area", v: JSON.stringify(p.overrides || {}), h: 'z. B. {"2026-12-01": {"amount": 300}, "2027-01-01": null} – null überspringt den Termin' }],
    onSubmit: (v) => { let ov; try { ov = JSON.parse(v.overrides || "{}"); } catch (e) { throw new Error("Einzeltermine: kein gültiges JSON"); }
      return this.call("update_plan", { id, size: { [v.size_type]: Number(v.size_val) }, price_mode: v.price_mode, overrides: ov }); } });
  }
  do_plan_arch(id) { this.call("update_plan", { id, archived: !this.D.plans[id].archived }).catch(() => {}); }

  /* ---------- Aktionen: Konten ---------- */
  do_acc_new() { this.accForm(null); }
  do_acc_edit(id) { this.accForm(id); }
  accForm(id) {
    const a = id ? this.D.accounts[id] : null;
    this.openForm({ title: a ? "Konto bearbeiten" : "Neues Konto", fields: [
      { n: "name", l: "Bezeichnung", v: a?.name, r: true }, { n: "bank", l: "Bank", v: a?.bank || "" }, { n: "number", l: "Kontonummer / IBAN", v: a?.number || "" },
      { n: "owner", l: "Inhaber", v: a?.owner || "" }, { n: "kind", l: "Art (z. B. Sparkonto)", v: a?.kind || "" },
      ...(a ? [] : [{ n: "balance", l: `Aktueller Stand (${CUR})`, t: "number" }, { n: "date", l: "Stand vom", t: "date", v: todayIso() }])],
    onSubmit: (v) => this.call(a ? "update_account" : "add_account", { ...(a ? { id } : {}), name: v.name, ...(v.bank ? { bank: v.bank } : {}), ...(v.number ? { number: v.number } : {}),
      ...(v.owner ? { owner: v.owner } : {}), ...(v.kind ? { kind: v.kind } : {}), ...(!a && v.balance !== "" ? { balance: Number(v.balance), date: v.date } : {}) }) });
  }
  do_acc_arch(id) { if (ask("Konto archivieren? Es zählt dann nicht mehr in Summen und Verläufen.")) this.call("update_account", { id, archived: true }).catch(() => {}); }
  do_bal_new(id) {
    const a = this.D.account_summary.accounts.find((x) => x.id === id);
    this.openForm({ title: `Neuer Stand: ${a.name}`, note: `Bisher ${eur(a.balance)} vom ${dateDe(a.balance_date)}. Der alte Stand bleibt im Verlauf erhalten.`, fields: [
      { n: "date", l: "Stand vom", t: "date", v: todayIso() }, { n: "balance", l: `Kontostand (${CUR})`, t: "number", r: true }],
    onSubmit: (v) => this.call("set_balance", { account: id, date: v.date, balance: Number(v.balance) }) });
  }
  do_bal_hist(id) {
    const a = this.D.account_summary.accounts.find((x) => x.id === id);
    this.showInfo(`Verlauf: ${a.name}`, table([["Datum"], ["Stand", "r"], [""]], [...a.history].reverse().map((h) => [dateDe(h.date), eur(h.balance), `<button class="b d" data-act="bal-del" data-id="${id}" data-date="${h.date}">Löschen</button>`])));
  }
  do_bal_del(id, el) { /* wird in _onClick über dataset.date erreicht */ }

  /* ---------- Aktionen: Kontoauszug-Upload (PDF oder CSV) ---------- */
  do_upload_pdf() {
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".pdf,.csv,.txt,application/pdf,text/csv"; inp.multiple = true;
    inp.addEventListener("change", () => this.uploadFiles(Array.from(inp.files || [])));
    inp.click();
  }
  async postUpload(files, extra = {}) {
    const fd = new FormData();
    for (const f of files) fd.append("file", f, f.name);
    for (const [k, v] of Object.entries(extra)) fd.append(k, v);
    const resp = this._hass.fetchWithAuth
      ? await this._hass.fetchWithAuth("/api/finanzcheck/upload", { method: "POST", body: fd })
      : await fetch("/api/finanzcheck/upload", { method: "POST", body: fd, headers: { Authorization: `Bearer ${this._hass.auth.data.access_token}` } });
    return resp.json();
  }
  async uploadFiles(files) {
    if (!files.length) return;
    const pdfs = files.filter((f) => /\.pdf$/i.test(f.name || ""));
    if (pdfs.length && pdfs.length < files.length) { this.toast("Bitte entweder nur PDF- oder nur CSV-Dateien wählen", true); return; }
    if (!pdfs.length) return this.uploadCsv(files);
    this.toast("Kontoauszug wird gelesen und geprüft …");
    let r;
    try { r = await this.postUpload(files); } catch (e) { this.toast(e.message || "Upload fehlgeschlagen", true); return; }
    return this.finishUpload(r);
  }
  async finishUpload(r) {
    const list = (items) => (items && items.length ? `<ul>${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "");
    const flag = (v, bad) => (v === null || v === undefined ? "nicht geprüft" : v ? "ok" : bad);
    const st = table([["Datei"], ["Zeitraum"], ["Umsätze", "r"], ["Saldo"], ["Anschluss"]],
      (r.statements || []).map((s) => [esc(String(s.datei).slice(0, 36)), `${dateDe(s.von)} – ${dateDe(s.bis)}`, String(s.anzahl), flag(s.saldo_ok, "ABWEICHUNG"), flag(s.anschluss_ok, "LÜCKE")]));
    if (!r.ok) {
      this.showInfo("Kontoauszug abgelehnt (nichts gespeichert)", `${r.error ? `<div class="err">${esc(r.error)}</div>` : ""}${list(r.problems)}${r.statements ? st : ""}`);
      return;
    }
    let dry = null;
    try { dry = await this.call("import_bookings", { dry_run: true }); } catch (e) { return; }
    this.showInfo("Kontoauszug geprüft", `${st}${r.hinweise && r.hinweise.length ? `<div class="err">Hinweis:</div>${list(r.hinweise)}` : ""}
      <h3>Probelauf Import</h3><pre>${esc(JSON.stringify(dry, null, 1))}</pre>
      ${this.possibleHtml(dry.moegliche, dry.moegliche_dubletten)}${dry.neu ? "" : this.noNewHtml(dry)}`, dry.neu ? btn("Jetzt importieren", "bimport-real", {}, "p") : "");
  }

  /* Regelvorschlag nach einer manuellen Zuordnung (T-005): fragt das Backend, zeigt bei einem Treffer das Angebot */
  async offerRule(id) {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "suggest_rule", data: { id } }); } catch (e) { return; }
    const s = r && (r.response || r).vorschlag;
    if (!s) return;
    this._suggest = { id, s };
    this.showInfo("Regel für ähnliche Umsätze anlegen?", this.suggestHtml(s), btn("Regel anlegen", "rule-suggest", { id }, "p"));
  }
  suggestHtml(s) {
    const target = s.item ? (this.D.items[s.item]?.name || "") : this.catName(s.category);
    const rows = (s.beispiele || []).map((x) => [dateDe(x.date), eur(x.amount), esc(x.text || "")]);
    return `<div class="muted">Du hast die Zuordnung eines Umsatzes geändert. Es gibt ${esc(String(s.aehnliche))} weitere Umsätze mit „${esc(s.pattern)}“.</div>
      <div class="muted">${s.aenderbar ? `${esc(String(s.aenderbar))} davon haben eine andere Zuordnung und würden mit der Regel geändert (von Hand gesetzte nie).` : "Alle haben schon diese Zuordnung; die Regel gilt künftig für neue Importe."}</div>
      <h3>Vorgeschlagene Regel</h3><div>Wenn der Text „${esc(s.pattern)}“ enthält, dann „${esc(target)}“.</div>
      ${rows.length ? `<h3>Beispiele (würden geändert)</h3>${table([["Datum"], ["Betrag", "r"], ["Text"]], rows)}` : ""}
      <div class="muted">Mit „Regel anlegen“ siehst du die Regel noch einmal und kannst sie ändern. Danach kannst du sie mit Vorschau auf vorhandene Umsätze anwenden.</div>`;
  }
  do_rule_suggest() {
    const sg = this._suggest; if (!sg) return;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.ruleForm({ pattern: sg.s.pattern, category: sg.s.category, item: sg.s.item, sign: sg.s.sign }, null, "Regel aus deiner Zuordnung",
      "Wenn der Text eines Umsatzes den Suchtext enthält, wird ihm die gewählte Kategorie (oder der Fixposten) zugewiesen. Nach dem Speichern öffnet sich „Regeln neu anwenden“: dort wählst du den Zeitraum und siehst vorher, was sich ändert.", () => this.do_rules_apply());
  }

  /* Welche Regel hat den Umsatz zugeordnet (T-004): eigene Regel, Standardregel oder von Hand gesetzt */
  ruleChip(b) {
    const r = String(b.rule || "");
    if (b.locked) return '<span class="chip" title="Kategorie oder Posten wurde von dir gesetzt und wird von Regeln nie überschrieben">von Hand</span>';
    if (r.startsWith("Regel ")) return `<span class="chip" title="Zugeordnet durch deine Regel">Regel: ${esc(r.slice(6))}</span>`;
    if (r.startsWith("Standard ")) return `<span class="chip" title="Zugeordnet durch eine eingebaute Standardregel">Standard: ${esc(r.slice(9))}</span>`;
    return "";
  }

  /* Mögliche Dubletten (T-059): werden importiert, aber hier ausgewiesen, damit nichts still verworfen wird */
  possibleHtml(list, count) {
    if (!count) return "";
    const rows = (list || []).map((x) => [dateDe(x.date), eur(x.amount), esc(x.text || ""), dateDe(x.existing_date), esc(x.existing_text || "")]);
    return `<h3>Mögliche Dubletten (werden importiert)</h3><div class="muted">Diese Umsätze ähneln einem schon vorhandenen (gleicher Betrag, Datum höchstens 3 Tage versetzt, ähnlicher Text). Sie werden importiert und nichts wird verworfen; ist einer doppelt, lösche ihn unter „Umsätze“.</div>
      ${rows.length ? table([["Datum"], ["Betrag", "r"], ["Text"], ["Vorhanden vom"], ["Vorhandener Text"]], rows) : ""}${count > rows.length ? `<div class="muted">${esc(String(count))} mögliche Dubletten, angezeigt werden die ersten ${esc(String(rows.length))}.</div>` : ""}`;
  }

  /* Warum es nichts zu importieren gibt: gelöscht, schon vorhanden oder beides */
  noNewHtml(dry) {
    const gone = dry.geloescht_uebersprungen || 0, dup = dry.duplikate || 0, rows = [];
    if (gone) rows.push(`Keine neuen Umsätze: ${gone} von dir gelöschte Umsätze werden nicht wieder angelegt. Unter „Import“ → „Importprotokoll“ lassen sie sich mit „Gelöschte Umsätze vergessen“ wieder zulassen.`);
    if (dup) rows.push("Keine neuen Umsätze: dieser Auszug ist schon importiert.");
    if (!rows.length) rows.push("Keine neuen Umsätze in dieser Datei.");
    return rows.map((r) => `<div class="muted">${esc(r)}</div>`).join("");
  }

  /* CSV: Spalten automatisch erkennen, im Dialog korrigieren, dann wie beim PDF prüfen und importieren */
  async uploadCsv(files, mapping) {
    this.toast("CSV wird gelesen …");
    let r;
    try { r = await this.postUpload(files, { preview: "1", ...(mapping ? { mapping: JSON.stringify(mapping) } : {}) }); } catch (e) { this.toast(e.message || "Upload fehlgeschlagen", true); return; }
    this._csv = { files };
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    const a = r.analysis;
    if (!a || !a.columns) {
      this.showInfo("CSV nicht lesbar (nichts gespeichert)", `<div class="err">${esc(r.error || (r.problems || []).join(" "))}</div>`);
      return;
    }
    const labels = r.field_labels || {};
    const colOpts = (sel) => `<option value="">– nicht verwenden –</option>${a.columns.map((c, i) => `<option value="${i}" ${sel === i ? "selected" : ""}>${i + 1}: ${esc(c || "(leer)")}</option>`).join("")}`;
    const sel = (f) => {
      const v = a.fields[f];
      if (Array.isArray(v)) return `<select data-field="${f}" data-multi="${esc(JSON.stringify(v))}"><option value="multi" selected>Spalten ${v.map((i) => i + 1).join(" + ")}</option>${colOpts(-1)}</select>`;
      return `<select data-field="${f}">${colOpts(v)}</select>`;
    };
    const rows = (r.field_order || []).map((f) => `<tr><td>${esc(labels[f] || f)}</td><td>${sel(f)}</td></tr>`).join("");
    const problems = (a.problems || []).length ? `<div class="err">${(a.problems || []).map(esc).join("<br>")}</div>` : "";
    const src = { auto: "automatisch erkannt", profil: "aus gemerkter Zuordnung", manuell: "von Hand gesetzt" }[a.mapping_source] || "";
    const prev = table(a.columns.map((c) => [esc(String(c).slice(0, 18))]), (a.preview || []).map((row) => a.columns.map((_, i) => esc(String(row[i] ?? "").slice(0, 24)))));
    const names = (files || []).map((f) => esc(f.name)).join(", ");
    this.showInfo("CSV-Import: Spalten zuordnen", `<div class="muted">Datei: ${names} · Zuordnung ${src}. Kodierung ${esc(a.encoding || "")}, Trennzeichen „${esc(a.delimiter === "\t" ? "Tab" : a.delimiter || "")}“.</div>
      <h3>Erste Zeilen der Datei</h3><div style="overflow:auto">${prev}</div>
      <h3>Zuordnung</h3><table>${rows}</table>
      <div class="bar"><label>Datumsformat <select data-opt="date_order"><option value="dmy" ${a.options.date_order !== "mdy" ? "selected" : ""}>Tag.Monat.Jahr</option><option value="mdy" ${a.options.date_order === "mdy" ? "selected" : ""}>Monat/Tag/Jahr</option></select></label>
      <label><input type="checkbox" data-opt="invert" ${a.options.invert ? "checked" : ""}> Vorzeichen umkehren (Ausgaben stehen positiv in der Datei)</label></div>
      ${problems}
      ${(a.listing || []).length ? `<h3>Erkannte Umsätze (${a.count})</h3><div style="overflow:auto;max-height:260px">${table([["Datum"], ["Betrag", "r"], ["Text"]], a.listing.map((x) => [esc(dateDe(x[0])), esc(eur(x[1])), esc(x[2])]))}</div>${a.count > a.listing.length ? `<div class="muted">Angezeigt werden die ersten ${a.listing.length} von ${a.count}.</div>` : ""}` : ""}
      ${a.count ? `<div class="muted"><b>${a.count}</b> Umsätze von ${dateDe(a.von)} bis ${dateDe(a.bis)}, Summe ${eur(a.summe)}. Salden gibt es in CSV-Dateien meist nicht; sie werden nicht geprüft. Doppelte Umsätze erkennt der Import.</div>` : ""}`, btn("Neu prüfen", "csv-recheck") + (r.ok ? btn("Importdatei erstellen + Probelauf", "csv-go", {}, "p") : ""));
  }
  readCsvMapping() {
    const ov = Array.from(this.shadowRoot.querySelectorAll(".overlay")).pop();
    const fields = {};
    ov.querySelectorAll("select[data-field]").forEach((s) => {
      if (s.value === "") return;
      fields[s.dataset.field] = s.value === "multi" ? JSON.parse(s.dataset.multi) : Number(s.value);
    });
    return { fields, options: { date_order: ov.querySelector('[data-opt="date_order"]').value, invert: ov.querySelector('[data-opt="invert"]').checked } };
  }
  do_csv_recheck() { this.uploadCsv(this._csv.files, this.readCsvMapping()); }
  async do_csv_go() {
    const mapping = this.readCsvMapping();
    let r;
    try { r = await this.postUpload(this._csv.files, { mapping: JSON.stringify(mapping) }); } catch (e) { this.toast(e.message || "Upload fehlgeschlagen", true); return; }
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    return this.finishUpload(r);
  }

  /* ---------- Aktionen: Umsätze ---------- */
  async do_booking_quick() {
    const g = (id) => this.shadowRoot.querySelector("#" + id);
    const desc = g("q_desc")?.value.trim(), amount = Number(String(g("q_amount")?.value || "").replace(",", "."));
    if (!desc || !(amount > 0)) { this.toast("Bitte Beschreibung und einen Betrag größer 0 eingeben", true); return; }
    const data = { description: desc, amount, date: g("q_date").value, direction: g("q_dir").value };
    if (g("q_cat").value) data.category = g("q_cat").value;
    this._month = data.date.slice(0, 7);
    try { await this.call("add_booking", data); this.toast("Gespeichert"); } catch (e) { /* Toast kam schon */ }
  }
  itemOptionsAll() { return [["", "– kein Posten –"], ...Object.entries(this.D.items).filter(([, i]) => !i.archived).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, i]) => [id, i.name])]; }
  do_booking_edit(id) {
    const b = this.D.bookings[id], cats = this.catOptionsNew("– keine –");
    const accs = [["", "– kein Konto –"], ...Object.entries(this.D.accounts).filter(([, a]) => !a.archived).map(([aid, a]) => [aid, a.name])];
    const manual = b.source === "manual";
    this.openForm({ title: "Umsatz bearbeiten", note: manual ? "Manuell erfasster Umsatz" : `Bank-Umsatz vom ${dateDe(b.date)}: ${eur(b.amount)} (nur Zuordnung und Notiz änderbar)`, fields: [
      ...(manual ? [{ n: "description", l: "Beschreibung", v: b.counterparty }, { n: "amount", l: "Betrag (positiv)", t: "number", v: Math.abs(b.amount) },
        { n: "direction", l: "Art", t: "select", v: b.amount < 0 ? "expense" : "income", o: [["expense", "Ausgabe"], ["income", "Einnahme"]] }, { n: "date", l: "Datum", t: "date", v: b.date }] : []),
      { n: "category", l: "Kategorie", t: "select", v: b.category || "", o: cats },
      { n: "item", l: "Fixposten (Ist kommt dann aus diesem Umsatz)", t: "select", v: b.item || "", o: this.itemOptionsAll() },
      { n: "kind", l: "Art der Buchung", t: "select", v: b.kind || "normal", o: [["normal", "normal"], ["transfer", "Umbuchung auf eigenes Konto"]] },
      { n: "account", l: "Zielkonto (nur Umbuchung)", t: "select", v: b.account || "", o: accs }, { n: "note", l: "Notiz", v: b.note || "" }],
    onSubmit: (v) => this.call("update_booking", { id, ...(manual ? { description: v.description, amount: Number(v.amount), direction: v.direction, date: v.date } : {}),
      category: v.category || null, item: v.item || null, kind: v.kind, account: v.account || null, note: v.note }).then(() => { if ((v.category || v.item) && ((v.category || "") !== (b.category || "") || (v.item || "") !== (b.item || ""))) this.offerRule(id); }) });
  }
  do_booking_del(id) { if (ask("Diesen Umsatz wirklich löschen? (Bei Bank-Umsätzen merkt sich FinanzCheck das: Er wird beim nächsten Import nicht wieder angelegt.)")) this.call("delete_booking", { id }).catch(() => {}); }
  /* Regelformular (neu, aus Umsatz, bearbeiten). pre: Vorbelegung, rid: bei Änderung die Regel-ID */
  ruleForm(pre, rid = null, title = "Neue Regel", note = "", after = null) {
    const cats = this.catOptionsNew("– keine –");
    this.openForm({ title, note, submit: rid ? "Speichern" : "Regel anlegen", fields: [
      { n: "pattern", l: "WENN der Text des Umsatzes (Gegenseite oder Verwendungszweck) enthält:", v: pre.pattern || "", r: true, h: "z. B. edeka|rewe  –  Groß-/Kleinschreibung und Umlaute egal, ein Teil des Namens reicht, mehrere Begriffe mit | trennen (oder)." },
      { n: "category", l: "DANN ordne diesem Umsatz diese Kategorie zu:", t: "select", v: pre.category || "", o: cats },
      { n: "item", l: "oder ordne ihn diesem Fixposten zu (statt Kategorie):", t: "select", v: pre.item || "", o: this.itemOptionsAll() },
      { n: "sign", l: "Die Regel gilt für:", t: "select", v: pre.sign || "", o: [["out", "nur Ausgaben"], ["in", "nur Einnahmen"], ["", "alle"]] }],
    onSubmit: async (v) => {
      if (!v.pattern.replace(/\|/g, "").trim()) throw new Error("Bitte einen Suchtext eingeben");
      if (!v.category && !v.item) throw new Error("Bitte Kategorie oder Fixposten wählen");
      if (rid) await this.call("update_rule", { id: rid, pattern: v.pattern, category: v.category || null, item: v.item || null, sign: v.sign || null });
      else await this.call("add_rule", { pattern: v.pattern, ...(v.category ? { category: v.category } : {}), ...(v.item ? { item: v.item } : {}), ...(v.sign ? { sign: v.sign } : {}) });
      this.toast("Regel gespeichert. Auf vorhandene Umsätze wirkt sie erst mit „Regeln neu anwenden“.");
      if (after) setTimeout(after, 80);
    } });
  }
  do_rule_new() { this.ruleForm({}, null, "Neue Regel", "Wenn der Text eines Umsatzes den Suchtext enthält, wird ihm die gewählte Kategorie (oder der Fixposten) zugewiesen. Das Speichern ändert noch nichts: Neue Importe nutzen die Regel sofort, vorhandene Umsätze erst mit „Regeln neu anwenden“ (mit Vorschau). Deine Regeln haben Vorrang vor den Standardregeln."); }
  do_rule_edit(id) { const r = this.D.rules[id]; if (r) this.ruleForm(r, id, "Regel bearbeiten", "Das Speichern ändert noch keine vorhandenen Umsätze. Dafür „Regeln neu anwenden“ wählen: Du siehst vorher, was sich ändert."); }
  do_booking_rule(id) {
    const b = this.D.bookings[id], fold = (t) => String(t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
    this.ruleForm({ pattern: fold(b.counterparty).slice(0, 30), category: b.category, item: b.item, sign: b.amount < 0 ? "out" : "in" }, null, "Regel aus diesem Umsatz",
      "Wenn der Text eines Umsatzes den Suchtext enthält, wird ihm die gewählte Kategorie (oder der Fixposten) zugewiesen. Das Speichern ändert noch nichts: Neue Importe nutzen die Regel sofort, vorhandene Umsätze erst mit „Regeln neu anwenden“ (mit Vorschau). Deine Regeln haben Vorrang vor den Standardregeln.");
  }
  async do_rule_up(id) { try { await this.call("move_rule", { id, direction: "up" }); } catch (e) { /* Meldung kam schon */ } }
  async do_rule_down(id) { try { await this.call("move_rule", { id, direction: "down" }); } catch (e) { /* Meldung kam schon */ } }
  do_rule_del(id) { if (ask("Regel löschen?")) this.call("delete_rule", { id }).catch(() => {}); }
  /* Regeln neu anwenden: erst Probelauf, dann Fenster mit allen betroffenen Umsätzen (Häkchen je Zeile), nur Gewähltes wird geändert */
  /* ---------- Zeitraum-Auswahl: Vorlagen links, zwei Kalender (Start/Ende), Übernehmen/Abbrechen ---------- */
  rangePreset(kind, today) {
    const u = (iso) => { const [y, m, d] = iso.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d)); };
    const iso = (dt) => dt.toISOString().slice(0, 10);
    const add = (i, n) => iso(new Date(u(i).getTime() + n * 864e5));
    const dow = (u(today).getUTCDay() + 6) % 7, d = u(today), y = d.getUTCFullYear(), m = d.getUTCMonth();
    const r = (a, b) => ({ date_from: a, date_to: b });
    switch (kind) {
      case "today": return r(today, today);
      case "yesterday": return r(add(today, -1), add(today, -1));
      case "week": return r(add(today, -dow), add(today, 6 - dow));
      case "lastweek": return r(add(today, -dow - 7), add(today, -dow - 1));
      case "month": return r(iso(new Date(Date.UTC(y, m, 1))), iso(new Date(Date.UTC(y, m + 1, 0))));
      case "lastmonth": return r(iso(new Date(Date.UTC(y, m - 1, 1))), iso(new Date(Date.UTC(y, m, 0))));
      case "year": return r(`${y}-01-01`, `${y}-12-31`);
      case "lastyear": return r(`${y - 1}-01-01`, `${y - 1}-12-31`);
      default: return {};  // "all"
    }
  }
  static RP_PRESETS = [["today", "Heute"], ["yesterday", "Gestern"], ["week", "Aktuelle Woche"], ["lastweek", "Letzte Woche"], ["month", "Aktueller Monat"], ["lastmonth", "Letzter Monat"], ["year", "Aktuelles Jahr"], ["lastyear", "Letztes Jahr"], ["all", "Alle Umsätze"], ["custom", "Benutzerdefiniert"]];
  /* Zeitraum-Dialog: schmal mit "Zeitraum: <Auswahl>" und "Zeitraum ändern"; die Liste klappt darunter auf, jede Vorlage außer "Benutzerdefiniert" gilt sofort;
     nur "Benutzerdefiniert" macht den Dialog breit und zeigt zwei Kalender (Start, Ende). Standard: Aktuelles Jahr. */
  rpNew() {
    const t = todayIso(), ym = [Number(t.slice(0, 4)), Number(t.slice(5, 7)) - 1];
    const st = { kind: "year", open: false, editing: false, from: null, to: null, v: { s: ym.slice(), e: ym.slice() } };
    this.rpPreset(st, "year"); return st;
  }
  rpPreset(st, kind) {
    st.kind = kind;
    st.open = st.editing = kind === "custom";  // jede andere Vorlage gilt sofort und die Liste klappt zu; Benutzerdefiniert zeigt die Kalender bis "Übernehmen"
    if (kind !== "custom") { const r = this.rangePreset(kind, todayIso()); st.from = r.date_from || null; st.to = r.date_to || null; }
    const ym = (iso) => [Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1];
    if (st.from) st.v.s = ym(st.from);
    if (st.to) st.v.e = ym(st.to);
  }
  /* Eine Bedienung verarbeiten. ds: data-Attribute des Elements, value: Wert (Auswahlfelder). Rückgabe: "render" | "apply" | "cancel" | "none" */
  rpHandle(st, ds, value) {
    const side = ds.side;
    switch (ds.rp) {
      case "toggle": st.open = st.editing ? true : !st.open; return "render";
      case "accept": this.rpResult(st); st.editing = false; st.open = false; return "render";  // Zeitraum übernehmen: Kalender zu, Zeitraum steht oben
      case "preset": this.rpPreset(st, ds.k); return "render";
      case "day":  // nur im Kalender (Benutzerdefiniert)
        st.kind = "custom";
        if (side === "s") { st.from = ds.d; if (!st.to || st.to < ds.d) st.to = ds.d; } else { st.to = ds.d; if (!st.from || st.from > ds.d) st.from = ds.d; }
        return "render";
      case "nav": { const [y, m] = st.v[side]; const n = y * 12 + m + Number(ds.dir); st.v[side] = [Math.floor(n / 12), n % 12]; return "render"; }
      case "month": st.v[side] = [st.v[side][0], Number(value)]; return "render";
      case "year": st.v[side] = [Number(value), st.v[side][1]]; return "render";
      case "apply": return "apply";
      case "cancel": return "cancel";
      default: return "none";
    }
  }
  rpResult(st) {
    if (st.kind === "all") return {};
    if (!st.from || !st.to) throw new Error("Bitte Start und Ende wählen");
    return { date_from: st.from, date_to: st.to };
  }
  rpHtml(st, late = null) {  // late: sprachabhängige Texte (Datum, Monat, Wochentag) erst nach der Übersetzung einsetzen
    const L = (t) => (late ? `\u0001${late.push(t) - 1}\u0001` : t);
    const loc = LANG === "en" ? "en-GB" : "de-DE", today = todayIso(), custom = st.kind === "custom" && !!st.editing;
    const fmt = (iso, o) => new Date(`${iso}T00:00:00Z`).toLocaleDateString(loc, { ...o, timeZone: "UTC" });
    const long = (iso) => L(iso ? fmt(iso, { weekday: "long", day: "numeric", month: "long", year: "numeric" }) : "–");
    const monthName = (i) => L(fmt(`2026-${pad(i + 1)}-01`, { month: "short" }).replace(/\.$/, ""));
    const dayHead = ["05", "06", "07", "08", "09", "10", "11"].map((d) => L(fmt(`2026-01-${d}`, { weekday: "short" }).replace(/\.$/, "").slice(0, 2)));
    const week = (iso) => { const d = new Date(`${iso}T00:00:00Z`), k = (d.getUTCDay() + 6) % 7; const th = new Date(d.getTime() + (3 - k) * 864e5); const y0 = Date.UTC(th.getUTCFullYear(), 0, 1); return Math.ceil(((th.getTime() - y0) / 864e5 + 1) / 7); };
    const cal = (side) => {
      const [y, m] = st.v[side], first = Date.UTC(y, m, 1), k = (new Date(first).getUTCDay() + 6) % 7;
      let cells = "";
      for (let r = 0; r < 6; r++) {
        const mon = new Date(first + (r * 7 - k) * 864e5).toISOString().slice(0, 10);
        cells += `<span class="wk">${week(mon)}</span>`;
        for (let c = 0; c < 7; c++) {
          const dt = new Date(first + (r * 7 + c - k) * 864e5), iso = dt.toISOString().slice(0, 10);
          const cl = ["rp-d", dt.getUTCMonth() !== m ? "o" : "", st.from && st.to && iso >= st.from && iso <= st.to ? "in" : "", iso === st.from ? "s" : "", iso === st.to ? "e" : "", iso === today ? "t" : ""].filter(Boolean).join(" ");
          cells += `<button type="button" class="${cl}" data-rp="day" data-side="${side}" data-d="${iso}">${dt.getUTCDate()}</button>`;
        }
      }
      const yrs = []; for (let yy = new Date().getFullYear() - 8; yy <= new Date().getFullYear() + 1; yy++) yrs.push(yy); if (!yrs.includes(y)) yrs.push(y); yrs.sort((a, b) => a - b);
      return `<div class="rp-cal"><div class="rp-head"><b>${side === "s" ? "Start:" : "Ende:"}</b><span class="rp-badge">${long(side === "s" ? st.from : st.to)}</span></div>
        <div class="rp-nav"><button type="button" class="b" data-rp="nav" data-side="${side}" data-dir="-1">‹</button>
          <select data-rp="month" data-side="${side}">${Array.from({ length: 12 }, (_, i) => `<option value="${i}" ${i === m ? "selected" : ""}>${monthName(i)}</option>`).join("")}</select>
          <select data-rp="year" data-side="${side}">${yrs.map((v) => `<option value="${v}" ${v === y ? "selected" : ""}>${v}</option>`).join("")}</select>
          <button type="button" class="b" data-rp="nav" data-side="${side}" data-dir="1">›</button></div>
        <div class="rp-grid"><span class="wk">W</span>${dayHead.map((h) => `<span class="dh">${h}</span>`).join("")}${cells}</div></div>`;
    };
    const label = (FinanzCheckPanel.RP_PRESETS.find(([k]) => k === st.kind) || ["", ""])[1];
    const dates = st.kind === "all" ? "" : st.from && st.to ? `${dateDe(st.from)} – ${dateDe(st.to)}` : "–";
    const list = st.open || custom
      ? `<div class="rp-pre"><b>Vorlagen</b>${FinanzCheckPanel.RP_PRESETS.map(([k, l]) => `<button type="button" class="b ${st.kind === k ? "on" : ""}" data-rp="preset" data-k="${k}">${l}</button>`).join("")}</div>` : "";
    return `<h3>Regeln neu anwenden: Zeitraum wählen</h3><div class="hint">Du siehst zuerst, welche Umsätze sich ändern würden. Geändert wird erst nach deiner Bestätigung.</div>
      <div class="rp-sel"><b>Zeitraum:</b><span class="rp-badge"><span>${label}</span>${dates ? ` · <span>${L(dates)}</span>` : ""}</span><button type="button" class="b" data-rp="toggle">Zeitraum ändern</button></div>
      ${list || custom ? `<div class="rp-body">${list}${custom ? cal("s") + cal("e") : ""}</div>` : ""}
      <div class="err" hidden></div><div class="bar foot">${custom ? '<button type="button" class="b ok" data-rp="accept">Übernehmen</button>' : '<button type="button" class="b ok" data-rp="apply">Ausführen</button>'}<button type="button" class="b" data-rp="cancel">Abbrechen</button></div>`;
  }
  do_rules_apply() {
    const st = this.rpNew(), wrap = document.createElement("div"); wrap.className = "overlay";
    const draw = () => { const late = []; wrap.innerHTML = trHtml(`<div class="modal rp${st.kind === "custom" && st.editing ? " wide" : ""}">${this.rpHtml(st, late)}</div>`).replace(/\u0001(\d+)\u0001/g, (_m, i) => esc(late[i])); };
    draw();
    const act = async (ds, value) => {
      let res; try { res = this.rpHandle(st, ds, value); } catch (ex) { const er = wrap.querySelector(".err"); if (er) { er.hidden = false; er.textContent = trText(ex.message); } return; }
      if (res === "render") draw();
      else if (res === "cancel") wrap.remove();
      else if (res === "apply") {
        let range; try { range = this.rpResult(st); } catch (ex) { const er = wrap.querySelector(".err"); if (er) { er.hidden = false; er.textContent = trText(ex.message); } return; }
        wrap.remove(); await this.runRulesPlan(range);
      }
    };
    wrap.addEventListener("click", (e) => { if (e.target === wrap) { wrap.remove(); return; } const ds = e.target.dataset; if (ds?.rp && e.target.tagName !== "SELECT") act(ds); });
    wrap.addEventListener("change", (e) => { const ds = e.target.dataset; if (ds?.rp && e.target.tagName === "SELECT") act(ds, e.target.value); });
    this.shadowRoot.appendChild(wrap);
  }
  async runRulesPlan(range) {
    const r = await this.call("apply_rules", { dry_run: true, ...range });
    const list = r.aenderungen || [];
    if (!list.length) { this.toast("Keine Umsätze betroffen: Die Regeln würden nichts ändern."); return; }
    const accName = (id) => this.D.accounts[id]?.name || "Konto";
    const what = (x, newSide) => {
      if (x.kind === "transfer") return `Umbuchung → ${esc(accName(x.account))}`;
      if (x.item) return `Posten: ${esc(this.D.items[x.item]?.name || "?")}`;
      const name = x.category ? this.D.categories[x.category]?.name : (newSide ? x.category_name : null);
      return name ? esc(name) + (newSide && !x.category ? ' <span class="chip">neu</span>' : "") : '<span class="muted" style="padding:0">ohne Kategorie</span>';
    };
    const rows = list.map((x) => [`<input type="checkbox" data-pick="${esc(x.id)}" checked>`, dateDe(x.date),
      `<span title="${esc(x.purpose)}">${esc((x.counterparty || "").slice(0, 38))}</span><div class="muted" style="padding:0">${esc((x.purpose || "").slice(0, 60))}</div>`,
      `<span class="${cls(x.amount)}">${eur(x.amount)}</span>`, what(x.von, false), what(x.nach, true), esc(x.rule || "")]);
    const wrap = this.showInfo("Regeln neu anwenden: Vorschau", `<div class="muted">${list.length === 1 ? "Die Regeln würden 1 Umsatz ändern." : `Die Regeln würden ${list.length} Umsätze ändern.`}</div>${range.date_from ? `<div class="muted">Zeitraum: ${dateDe(range.date_from)} bis ${dateDe(range.date_to)}</div>` : ""}
      <div class="muted">Nimm das Häkchen bei Umsätzen weg, die unverändert bleiben sollen. Von Hand gesetzte Umsätze sind nicht dabei.</div>
      <div class="bar"><button class="b" data-ra="all">Alle auswählen</button><button class="b" data-ra="none">Keine auswählen</button><span class="muted" data-ra-count></span></div>
      <div style="max-height:55vh;overflow:auto">${table([[""], ["Datum"], ["Gegenseite / Verwendungszweck"], ["Betrag", "r"], ["Aktuell"], ["Wird geändert zu"], ["Regel"]], rows)}</div>`, '<button class="b p" data-ra="go">Ausgewählte ändern</button>');
    const boxes = () => Array.from(wrap.querySelectorAll("input[data-pick]"));
    const update = () => { const n = boxes().filter((c) => c.checked).length; const c = wrap.querySelector("[data-ra-count]"); if (c) c.textContent = trText(`Ausgewählt: ${n}`); const g = wrap.querySelector('[data-ra="go"]'); if (g) g.disabled = !n; };
    wrap.addEventListener("change", update); update();
    wrap.addEventListener("click", async (e) => {
      const k = e.target.dataset?.ra;
      if (k === "all" || k === "none") { boxes().forEach((c) => { c.checked = k === "all"; }); update(); }
      else if (k === "go") { const ids = boxes().filter((c) => c.checked).map((c) => c.dataset.pick); if (await this.applyRulesTo(ids)) wrap.remove(); }
    });
  }
  async applyRulesTo(ids) {
    if (!ids.length) return false;
    try { const r = await this.call("apply_rules", { ids }); this.toast(`${r.geaendert} Umsätze geändert`); return true; } catch (e) { return false; /* Toast kam schon */ }
  }
  async do_transfers_dry() {
    try { const r = await this.call("post_transfers", { dry_run: true });
      this.showInfo("Umbuchungen verbuchen (Probelauf)", `<div class="muted">Es werden nur Umbuchungen verbucht, die <b>neuer</b> sind als der zuletzt eingetragene Kontostand. „enthalten“ = steckt schon im Stand.</div><pre>${esc(JSON.stringify(r, null, 1))}</pre>`, r.verbuchen ? btn("Jetzt verbuchen", "transfers-real", {}, "p") : "");
    } catch (e) { /* Toast kam schon */ }
  }
  async do_transfers_real() { try { const r = await this.call("post_transfers", { dry_run: false }); this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); this.toast(`${r.verbuchen || 0} Umbuchungen verbucht`); } catch (e) { /* Toast kam schon */ } }
  async do_bimport_dry() {
    try { const r = await this.call("import_bookings", { dry_run: true });
      this.showInfo("Kontoauszug-Import (Probelauf)", `<pre>${esc(JSON.stringify(r, null, 1))}</pre>`, r.neu ? btn("Jetzt importieren", "bimport-real", {}, "p") : "");
    } catch (e) { /* Toast kam schon */ }
  }
  async do_bimport_real() {
    if (!ask("Kontoumsätze jetzt wirklich importieren? Die Importdatei wird danach gelöscht.")) return;
    try { const r = await this.call("import_bookings", { dry_run: false }); this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); this.showInfo("Import", `<pre>${esc(JSON.stringify(r, null, 1))}</pre>`); } catch (e) { /* Toast kam schon */ }
  }

  /* ---------- Aktionen: Einstellungen ---------- */
  async do_refresh() {
    if (!this.D.online_prices) { this.toast("Die Online-Kursabfrage ist ausgeschaltet. Unter „Einstellungen“ einschalten oder Kurse von Hand/per CSV eintragen."); return; }
    this.toast("Kurse werden abgerufen …");
    try { const r = await this.call("refresh_prices", {});
      this.showInfo("Kursabruf", `<pre>${esc(Object.entries(r.report || {}).map(([id, m]) => `${this.D.positions[id]?.name || id}: ${m}`).join("\n") || "Keine Positionen mit ISIN.")}</pre><div class="muted">${r.booked || 0} Plan-Buchungen erzeugt.</div>`);
    } catch (e) { /* Toast kam schon */ }
  }
  async do_export() {
    this.toast("Export wird erstellt …");
    try {
      const resp = this._hass.fetchWithAuth
        ? await this._hass.fetchWithAuth("/api/finanzcheck/export")
        : await fetch("/api/finanzcheck/export", { headers: { Authorization: `Bearer ${this._hass.auth.data.access_token}` } });
      if (!resp.ok) throw new Error(resp.status === 403 ? "Nicht freigegeben" : "Export fehlgeschlagen");
      const url = URL.createObjectURL(await resp.blob());
      const a = document.createElement("a");
      a.href = url; a.download = `finanzcheck_export_${new Date().toISOString().slice(0, 10)}.zip`;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
      this.toast("Export heruntergeladen");
    } catch (e) { this.toast(e.message || "Export fehlgeschlagen", true); }
  }
  /* Wiederherstellung aus einem Export: erst Vorschau (ändert nichts), dann Anwenden mit Sicherung des jetzigen Stands */
  do_restore() {
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".zip,application/zip";
    inp.addEventListener("change", () => this.restorePreview((inp.files || [])[0]));
    inp.click();
  }
  async postRestore(file, apply) {
    const fd = new FormData();
    fd.append("file", file, file.name);
    if (apply) fd.append("apply", "1");
    const resp = this._hass.fetchWithAuth
      ? await this._hass.fetchWithAuth("/api/finanzcheck/restore", { method: "POST", body: fd })
      : await fetch("/api/finanzcheck/restore", { method: "POST", body: fd, headers: { Authorization: `Bearer ${this._hass.auth.data.access_token}` } });
    return resp.json();
  }
  async restorePreview(file) {
    if (!file) return;
    this.toast("Export wird geprüft …");
    let r;
    try { r = await this.postRestore(file, false); } catch (e) { this.toast(e.message || "Wiederherstellung fehlgeschlagen", true); return; }
    if (!r.ok) { this.showInfo("Wiederherstellung abgelehnt (nichts geändert)", `<div class="err">${esc(r.error || "")}</div>`); return; }
    this._restore = { file };
    const rows = (r.rows || []).map((x) => [esc(x.label), numF(x.now, 0), numF(x.export, 0)]);
    this.showInfo("Wiederherstellung: Vorschau (noch nichts geändert)", `<div class="muted">Export vom ${r.exported ? esc(dateDe(String(r.exported).slice(0, 10))) : "?"}, erstellt mit FinanzCheck ${esc(r.app_version || "?")}.</div>
      ${table([["Bereich"], ["Jetzt", "r"], ["Im Export", "r"]], rows)}
      <div class="err">Beim Wiederherstellen werden alle jetzigen Daten durch den Export ersetzt. Der jetzige Stand wird vorher automatisch als ZIP im Ordner finanzcheck_export gesichert.</div>`, btn("Jetzt wiederherstellen", "restore-go", {}, "d"));
  }
  async do_restore_go() {
    const file = this._restore && this._restore.file;
    if (!file) return;
    if (!ask("Wirklich alle jetzigen Daten durch den Export ersetzen?")) return;
    this.toast("Wiederherstellung läuft …");
    let r;
    try { r = await this.postRestore(file, true); } catch (e) { this.toast(e.message || "Wiederherstellung fehlgeschlagen", true); return; }
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    if (!r.ok) { this.showInfo("Wiederherstellung fehlgeschlagen", `<div class="err">${esc(r.error || "")}</div>`); return; }
    this._restore = null;
    await this.load();
    this.showInfo("Wiederherstellung abgeschlossen", `<div>Die Daten wurden aus dem Export übernommen.</div><div class="muted">Der vorherige Stand liegt als ${esc(r.backup || "")} im Ordner finanzcheck_export im Home-Assistant-Konfigurationsordner.</div>`);
  }
  async do_stats() { try { const r = await this.call("rebuild_statistics", {}); this.showInfo("Statistik", `<pre>${esc(JSON.stringify(r.points || {}, null, 1))}</pre>`); } catch (e) {} }
  async do_import_dry() { try { const r = await this._hass.callWS({ type: "finanzcheck/call", service: "import_plan", data: { dry_run: true } }); this.showInfo("Import – Probelauf", `<pre>${esc(JSON.stringify(r, null, 1))}</pre>`); } catch (e) { this.toast(e.message || "Fehler", true); } }
  async do_import_real() {
    if (!ask("Importplan jetzt wirklich einspielen? Die Plan-Datei wird danach gelöscht.")) return;
    try { const r = await this.call("import_plan", { dry_run: false }); this.showInfo("Import", `<pre>${esc(JSON.stringify(r, null, 1))}</pre>`); } catch (e) {}
  }
}

/* Klick auf „Löschen“ im Verlauf-Dialog trägt das Datum im data-Attribut: separat behandeln */
const origClick = FinanzCheckPanel.prototype._onClick;
FinanzCheckPanel.prototype._onClick = function (e) {
  const el = e.target.closest('[data-act="bal-del"]');
  if (el) {
    if (ask("Diesen Stand aus dem Verlauf löschen?")) {
      this.call("delete_balance", { account: el.dataset.id, date: el.dataset.date }).then(() => this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove())).catch(() => {});
    }
    return;
  }
  return origClick.call(this, e);
};

/* ---------- Englische Texte (Schlüssel = deutscher Text; {x} = Platzhalter) ---------- */
const EN = {
  // --- Reiter, Überschriften
  "Übersicht": "Overview", "Monat": "Month", "Umsätze": "Transactions", "Posten": "Items", "Depot": "Portfolio", "Konten": "Accounts",
  "↻ Neu laden": "↻ Reload", "Neu laden": "Reload", "Lade …": "Loading …", "Keine Einträge": "No entries",
  "FinanzCheck": "FinanzCheck", "Vermögen gesamt": "Total net worth", "Depotwert": "Portfolio value", "Kontostände": "Account balances",
  "Einstand Depot": "Portfolio cost basis", "G/V seit Kauf gesamt": "Total gain/loss since purchase",
  "Gewinn/Verlust offen (ab {d})": "Unrealized gain/loss (from {d})", "Gewinn realisiert (ab {d})": "Realized gain (from {d})", "G/V historisch (bis {d})": "Historic gain/loss (until {d})",
  "Ausgaben Plan (Monat)": "Planned expenses (month)", "Ausgaben Ist (Monat)": "Actual expenses (month)", "Einnahmen Plan (Monat)": "Planned income (month)", "Saldo Plan (Monat)": "Planned balance (month)",
  "Sparen/Vorsorge Plan": "Planned savings/provision", "Laufende Ausgaben (Monat)": "Running expenses (month)", "Zu bestätigende Buchungen": "Bookings to confirm",
  "Vermögensverlauf": "Net worth history", "Depot nach Inhaber": "Portfolio by owner", "Depot nach Depot": "Portfolio by depot", "Ohne Kurs": "No price",
  "Noch zu wenige Daten für einen Verlauf.": "Not enough data for a history yet.",
  "Kurs unter „Depot“ von Hand setzen.": "set the price by hand under “Portfolio”.",

  // --- Tabellenköpfe
  "Datum": "Date", "Betrag": "Amount", "Kategorie": "Category", "Kategorie / Posten": "Category / item", "Gegenseite / Beschreibung": "Counterparty / description", "Verwendungszweck": "Purpose",
  "Herkunft": "Source", "Inhaber": "Owner", "Wert": "Value", "Einstand": "Cost basis", "Gewinn/Verlust": "Gain/loss", "Nummer": "Number", "Name": "Name", "ISIN": "ISIN", "UD": "Sub-depot",
  "Stück": "Units", "Kurs": "Price", "G/V offen": "Open G/L", "G/V historisch": "Historic G/L", "G/V gesamt": "Total G/L", "Art": "Type", "Position": "Position", "Gebühr": "Fee", "Steuer": "Tax",
  "Status": "Status", "Notiz": "Note", "Menge": "Quantity", "Termin": "Schedule", "Fällig": "Due", "Plan": "Plan", "Ist": "Actual", "Ist (erfasst)": "Actual (recorded)", "Richtung": "Direction",
  "Rhythmus": "Rhythm", "Wer / Vertrag": "Who / contract", "Konto": "Account", "Bank": "Bank", "Stand": "Balance", "Stand vom": "Balance as of", "Änderung": "Change", "Verlauf": "History",
  "Anzahl": "Count", "Summe": "Total", "Summe: {a}": "Total: {a}", "Datei": "File", "Zeitraum": "Period", "Spalte": "Column",
  "{a} ▲": "{a} ▲", "{a} ▼": "{a} ▼", "Nach dieser Spalte sortieren": "Sort by this column",
  "Wenn der Text enthält": "If the text contains", "gilt für": "applies to", "oder Fixposten": "or fixed item",
  // --- Auswahlwerte
  "Ausgabe": "Expense", "Einnahme": "Income", "Sparen": "Savings", "Vorsorge": "Provision", "Kauf": "Buy", "Verkauf": "Sell", "Umschichtung": "Switch",
  "{a} (Ausgabe)": "{a} (expense)", "{a} (Einnahme)": "{a} (income)", "{a} (Sparen)": "{a} (savings)", "{a} (Vorsorge)": "{a} (provision)",
  "Schlusskurs gleicher Tag": "Closing price same day", "Schlusskurs Vortag": "Closing price previous day", "letzter bekannter Kurs": "last known price",
  "monatlich": "monthly", "alle N Monate": "every N months", "feste Monate": "fixed months", "alle": "all", "nur Ausgaben": "expenses only", "nur Einnahmen": "income only",
  "– keine –": "– none –", "– bitte wählen –": "– please choose –", "– kein Depot –": "– no depot –", "– kein Konto –": "– no account –", "– kein Posten –": "– no item –", "wie Kategorie": "as category",
  "ja – gilt ab Fälligkeit als Ist": "yes – counts as actual from the due date", "nein – Ist selbst eintragen": "no – enter the actual yourself", "normal": "normal", "Umbuchung auf eigenes Konto": "Transfer to own account",
  "Betrag": "Amount", "Stückzahl": "Number of units", "Prozent des Bestands": "Percent of holding", "wiederkehrend": "recurring", "einmalig": "one-time", "Monatsende": "end of month",
  "Monate {m}": "Months {m}", "alle {n} Monate ab {d}": "every {n} months from {d}", "einmalig {d}": "one-time {d}", "{r}, Tag {d}, ab {s}": "{r}, day {d}, from {s}", "{r}, Tag {d}, ab {s} bis {e}": "{r}, day {d}, from {s} until {e}",
  "automatisch": "automatic", "archiviert": "archived", "Bank-Umsatz": "Bank transaction", "manuell": "manual", "offen": "open", "Fixposten": "Fixed item", "Ist automatisch": "Actual automatic", "Gruppe · {n} Positionen": "Group · {n} positions",
  // --- Umsätze
  "Ausgabe oder Einnahme erfassen": "Record an expense or income", "Hinzufügen": "Add", "Laufende Ausgaben und Einnahmen nach Kategorie": "Running expenses and income by category",
  "Kontoauszug und Werkzeuge": "Bank statement and tools", "Eigene Regeln": "Own rules", "{n} Umsätze im Monat": "{n} transactions this month", "Anzeige": "View",
  "Alle": "All", "Offen (ohne Zuordnung)": "Open (unassigned)", "Laufende Ausgaben": "Running expenses", "Fixposten (Bank)": "Fixed items (bank)", "Umbuchungen": "Transfers", "Umbuchungen (abgehend)": "Transfers (outgoing)",
  "Sonstige Einnahmen": "Other income", "Manuell erfasst": "Recorded by hand", "Offen": "Open", "Beschreibung, z. B. Einkaufen Edeka": "Description, e.g. Groceries",
  "Regel": "Rule", "Bearbeiten": "Edit", "Löschen": "Delete", "Archivieren": "Archive", "Aktivieren": "Activate", "Korrigieren": "Correct", "Buchung": "Booking", "Buchungen": "Bookings", "Kurs": "Price",
  "Umbuchung → {a}": "Transfer → {a}", "Umbuchung → {a} ✓": "Transfer → {a} ✓", "ohne Kategorie": "no category", "Bank": "Bank",
  "Kontoauszug hochladen (PDF oder CSV)": "Upload bank statement (PDF or CSV)", "Datei(en)": "File(s)", "Erkannte Umsätze ({n})": "Detected transactions ({n})", "Angezeigt werden die ersten {a} von {b}.": "Showing the first {a} of {b}.", "CSV-Profile": "CSV profiles", "Spalten": "Columns", "Zuletzt genutzt": "Last used", "(ohne Name)": "(no name)", "Umbenennen": "Rename", "Noch keine CSV-Zuordnung gemerkt.": "No CSV mapping remembered yet.", "Beim ersten Import einer CSV-Datei merkt sich FinanzCheck die Zuordnung der Spalten. Eine Datei mit denselben Spaltenköpfen wird danach automatisch so gelesen. Hier kannst du einem Profil einen Namen geben oder es löschen, wenn die Zuordnung nicht mehr stimmt (die nächste Datei wird dann wieder neu erkannt). Es bleiben höchstens 10 Profile.": "When you first import a CSV file, FinanzCheck remembers the column mapping. A file with the same column headers is then read that way automatically. Here you can name a profile or delete it if the mapping is no longer right (the next file is then detected afresh). At most 10 profiles are kept.", "CSV-Profil umbenennen": "Rename CSV profile", "Name (z. B. die Bank)": "Name (e.g. the bank)", "Bitte einen Namen eingeben": "Please enter a name", "Dieses CSV-Profil löschen? Die nächste Datei mit diesen Spalten wird wieder automatisch erkannt.": "Delete this CSV profile? The next file with these columns will be detected automatically again.", "unbekannt": "unknown", "Dateien": "Files", "Format": "Format", "Dateiname nicht gespeichert (Import vor dieser Version).": "File name not saved (import before this version).", "CSV": "CSV", "PDF": "PDF", "PDF (VR-Bank)": "PDF (VR bank)", "PDF (Sparkasse)": "PDF (Sparkasse)", "Regeln neu anwenden": "Re-apply rules", "Umbuchungen auf Konten verbuchen …": "Post transfers to accounts …",
  "Import der hochgeladenen Datei: Probelauf": "Import of the uploaded file: dry run",
  "CSV (jede Bank, empfohlen): Spalten werden erkannt und lassen sich zuordnen. PDF nur für bekannte Layouts (VR-Banken, Sparkasse mit Spalten Soll/Haben), streng geprüft: die Salden müssen aufgehen. PDF-Auszüge sind von Bank zu Bank und von Filiale zu Filiale verschieden aufgebaut; wird deines nicht erkannt, nutze CSV oder wandle das PDF mit einem Konverter in CSV um. Danach folgt gleich der Probelauf.": "CSV (any bank, recommended): columns are detected and can be mapped. PDF only for known layouts (VR banks, Sparkasse with separate debit/credit columns), strictly checked: the balances must add up. PDF statements are built differently from bank to bank and from branch to branch; if yours is not recognised, use CSV or convert the PDF to CSV with a converter. A dry run follows right away.",
  "Wenn Gegenseite/Verwendungszweck enthält": "If counterparty/purpose contains",
  "Groß-/Kleinschreibung und Umlaute egal; ein Teil des Namens reicht": "Case and umlauts do not matter; part of the name is enough",
  "Regel aus diesem Umsatz": "Rule from this transaction", "Wenn der Text eines Umsatzes den Suchtext enthält, wird ihm die gewählte Kategorie (oder der Fixposten) zugewiesen. Das Speichern ändert noch nichts: Neue Importe nutzen die Regel sofort, vorhandene Umsätze erst mit „Regeln neu anwenden“ (mit Vorschau). Deine Regeln haben Vorrang vor den Standardregeln.": "If a transaction’s text contains the search text, the chosen category (or fixed item) is assigned to it. Saving changes nothing yet: new imports use the rule immediately, existing transactions only with “Re-apply rules” (with preview). Your rules take precedence over the default rules.",
  "Bitte Kategorie oder Fixposten wählen": "Please choose a category or fixed item", "Kategorie gespeichert": "Category saved",
  "{a} von {b} Umsätzen neu zugeordnet": "{a} of {b} transactions reassigned", "WENN der Text des Umsatzes (Gegenseite oder Verwendungszweck) enthält:": "IF the transaction text (counterparty or purpose) contains:", "DANN ordne diesem Umsatz diese Kategorie zu:": "THEN assign this category to the transaction:", "oder ordne ihn diesem Fixposten zu (statt Kategorie):": "or assign it to this fixed item (instead of a category):", "Die Regel gilt für:": "The rule applies to:",
  "z. B. edeka|rewe  –  Groß-/Kleinschreibung und Umlaute egal, ein Teil des Namens reicht, mehrere Begriffe mit | trennen (oder).": "e.g. edeka|rewe – case and umlauts do not matter, part of the name is enough, separate several terms with | (or).",
  "Kurse importieren": "Import prices", "Kurse aus CSV-Datei …": "Prices from CSV file …", "Kurse aus CSV-Datei": "Prices from CSV file", "Datei wählen …": "Choose file …", "Für welche Position?": "For which position?", "Noch keine Positionen im Depot angelegt.": "No positions in the portfolio yet.", "Online-Kursabfrage": "Online price lookup",
  "Keine Umsätze betroffen: Die Regeln würden nichts ändern.": "No transactions affected: the rules would change nothing.", "Regel gespeichert. Auf vorhandene Umsätze wirkt sie erst mit „Regeln neu anwenden“.": "Rule saved. It only affects existing transactions once you choose “Re-apply rules”.", "Regeln neu anwenden: Vorschau": "Re-apply rules: preview", "Die Regeln würden 1 Umsatz ändern.": "The rules would change 1 transaction.", "Die Regeln würden {n} Umsätze ändern.": "The rules would change {n} transactions.", "Nimm das Häkchen bei Umsätzen weg, die unverändert bleiben sollen. Von Hand gesetzte Umsätze sind nicht dabei.": "Untick transactions that should stay unchanged. Transactions set by hand are not included.", "Alle auswählen": "Select all", "Keine auswählen": "Select none", "Ausgewählt: {n}": "Selected: {n}", "Ausgewählte ändern": "Change selected", "Wird geändert zu": "Will be changed to", "Aktuell": "Current", "neu": "new", "Posten: {a}": "Item: {a}", "{n} Umsätze geändert": "{n} transactions changed", "Gegenseite / Verwendungszweck": "Counterparty / purpose",
  "Du siehst zuerst, welche Umsätze sich ändern würden. Geändert wird erst nach deiner Bestätigung.": "First you see which transactions would change. Nothing is changed until you confirm.", "Für welchen Zeitraum?": "For which period?", "Alle Umsätze": "All transactions", "Ein Tag": "One day", "Eine Woche (Mo–So)": "One week (Mon–Sun)", "Ein Monat": "One month", "Ein Jahr": "One year", "Frei von … bis": "Custom from … to", "Datum (Tag, oder ein Tag in der Woche/im Monat/im Jahr; bei „Frei“: von)": "Date (the day, or any day in the week/month/year; for “Custom”: from)", "Bis (nur bei „Frei“)": "To (only for “Custom”)", "Vorschau anzeigen": "Show preview", "Bitte ein Datum angeben": "Please enter a date", "Bitte „Bis“ angeben": "Please enter “To”", "„Bis“ liegt vor „Von“": "“To” is before “From”", "Zeitraum: {a} bis {b}": "Period: {a} to {b}",
  "Regel {a}": "Rule {a}", "Standard {a}": "Default {a}", "IBAN eigenes Konto": "own account IBAN", "keine Regel": "no rule",
  "Vorlagen": "Templates", "Übernehmen": "Apply", "Start:": "Start:", "Ende:": "End:", "Heute": "Today", "Gestern": "Yesterday", "Aktuelle Woche": "Current week", "Letzte Woche": "Last week", "Letzter Monat": "Last month", "Aktuelles Jahr": "Current year", "Letztes Jahr": "Last year", "Benutzerdefiniert": "Custom", "Regeln neu anwenden: Zeitraum wählen": "Re-apply rules: choose period", "Bitte Start und Ende wählen": "Please choose start and end",
  "Tag:": "Day:", "Zeitraum:": "Period:", "Alle Umsätze werden geprüft, es gibt keinen Zeitraum.": "All transactions are checked, there is no period.",
  "Zeitraum ändern": "Change period", "Ausführen": "Run",
  "Kontoauszug importieren": "Import bank statement", "Neue Regel": "New rule", "Wartung": "Maintenance", "Regel anlegen": "Create rule", "Regel bearbeiten": "Edit rule", "Einstellungen öffnen": "Open settings",
  "Mehrere Begriffe trennst du mit | (oder). Deine Regeln haben Vorrang vor den Standardregeln; von Hand gesetzte Kategorien werden nie überschrieben.": "Separate several terms with | (or). Your rules take precedence over the default rules; categories you set by hand are never overwritten.",
  "Die Statistik für Grafana läuft sonst automatisch 60 s nach jeder Änderung.": "The statistics for Grafana otherwise run automatically 60 s after every change.",
  "Groß-/Kleinschreibung und Umlaute egal; ein Teil des Namens reicht. Mehrere Begriffe mit | trennen (oder).": "Case and umlauts do not matter; part of the name is enough. Separate several terms with | (or).",
  "Bitte einen Suchtext eingeben": "Please enter a search text",
  "Das Speichern ändert noch keine vorhandenen Umsätze. Dafür „Regeln neu anwenden“ wählen: Du siehst vorher, was sich ändert.": "Saving does not change existing transactions yet. Choose “Re-apply rules” for that: you see beforehand what changes.",
 
  "Umsatz bearbeiten": "Edit transaction", "Manuell erfasster Umsatz": "Transaction recorded by hand", "Bank-Umsatz vom {a}: {b} (nur Zuordnung und Notiz änderbar)": "Bank transaction from {a}: {b} (only assignment and note can be changed)",
  "Beschreibung": "Description", "Betrag (positiv)": "Amount (positive)", "Bezeichnung": "Name", "Fixposten (Ist kommt dann aus diesem Umsatz)": "Fixed item (the actual then comes from this transaction)",
  "Art der Buchung": "Booking type", "Zielkonto (nur Umbuchung)": "Target account (transfers only)", "Bitte Beschreibung und einen Betrag größer 0 eingeben": "Please enter a description and an amount greater than 0",
  "Gespeichert": "Saved", "Regel löschen?": "Delete rule?",
  // --- Monat
  "◀ Vormonat": "◀ Previous month", "Aktueller Monat": "Current month", "Nächster Monat ▶": "Next month ▶", "Ist-Betrag gespeichert": "Actual amount saved",
  "Ist-Beträge eintragen und mit Enter/Tab speichern. „Bank“ = aus zugeordneten Kontoumsätzen, „automatisch“ = gilt ab Fälligkeit als Ist. Ein eigener Wert hat immer Vorrang. Leer speichern löscht den eigenen Wert.": "Enter actual amounts and save with Enter/Tab. “Bank” = from assigned transactions, “automatic” = counts as actual from the due date. Your own value always takes precedence. Saving empty removes it.",
  // --- Posten
  "+ Neuer Posten": "+ New item", "+ Neue Kategorie": "+ New category", "+ Neue Kategorie …": "+ New category …", "Archivierte zeigen": "Show archived", "Kategorie bearbeiten": "Edit category", "Betrag ändern": "Change amount",
  "Neue Kategorie": "New category", "Neuer Posten": "New item", "Posten bearbeiten": "Edit item", "Betrag ändern: {a}": "Change amount: {a}",
  "Symbol (z. B. mdi:home)": "Icon (e.g. mdi:home)", "optional": "optional", "Beträge gelten ab Fälligkeit automatisch als Ist (Gehalt, Rente, Dauerauftrag)": "Amounts count as actual automatically from the due date (salary, pension, standing order)",
  "Beträge gelten ab Fälligkeit automatisch als Ist": "Amounts count as actual automatically from the due date", "Archiviert": "Archived", "Symbol": "Icon", "Name der Kategorie": "Category name",
  "Betrag pro Fälligkeit ({c})": "Amount per due date ({c})", "gilt ab Monat": "valid from month", "Gültig ab Monat": "Valid from month", "Vor diesem Monat wird nichts geplant": "Nothing is planned before this month",
  "Gültig bis Monat (leer = unbefristet)": "Valid until month (empty = open-ended)", "Fälligkeitstag im Monat": "Due day of the month", "1–31 oder „end“ für Monatsende": "1–31 or “end” for end of month",
  "Ist automatisch (Gehalt, Dauerauftrag …)": "Actual automatic (salary, standing order …)", "Wer (Name)": "Who (name)", "Vertragsnummer": "Contract number", "Rhythmus": "Rhythm",
  "Alle wie viele Monate?": "Every how many months?", "Erste Fälligkeit im Monat": "First due month", "Monate, z. B. 2,5,8,11": "Months, e.g. 2,5,8,11",
  "Neuer Betrag gilt ab Monat": "New amount valid from month", "Neuer Betrag ({c})": "New amount ({c})", "Aktuell {a}. Frühere Monate bleiben unverändert.": "Currently {a}. Earlier months stay unchanged.",
  "Posten archivieren?": "Archive item?",

  // --- Depot
  "+ Neue Position": "+ New position", "+ Neue Buchung": "+ New booking", "+ Neues Depot": "+ New depot", "+ Neuer Plan": "+ New plan", "Depots": "Depots", "Positionen": "Positions",
  "Positionen mit 0 Stück ausblenden": "Hide positions with 0 units", "Gewinnrechnung ab": "Gain calculation from",
  "Bestand zu diesem Tag = Einstand (neutral); davor zählt nichts. Änderung rechnet alles neu.": "Holding on this day = cost basis (neutral); nothing counts before. Changing it recalculates everything.",
  "Pläne (Sparpläne, Umschichtungen)": "Plans (savings plans, switches)", "Filter aufheben": "Clear filter", "Alle Buchungen zeigen": "Show all bookings", "Buchungen": "Bookings",
  "Neue Position": "New position", "Position bearbeiten": "Edit position", "Name der Position": "Position name", "Depot bearbeiten": "Edit depot", "Neues Depot": "New depot",
  "Name": "Name", "Inhaber (mit Komma trennen)": "Owners (separate with commas)", "Depotnummer": "Depot number", "Unterdepot": "Sub-depot", "Gruppe (z. B. VermögenPlus)": "Group (e.g. Growth Plus)",
  "für die automatische Kursabfrage (optional)": "for automatic price lookup (optional)", "Für die automatische Kursabfrage": "For automatic price lookup",
  "Gewinn/Verlust bis Startdatum ({c}, historisch)": "Gain/loss until start date ({c}, historic)",
  "Gesamt seit Kauf bis zum Tag vor dem Startdatum der Gewinnrechnung (Verlust mit Minus). Leer = kein Wert.": "Total since purchase until the day before the start date of the gain calculation (loss as negative). Empty = no value.",
  "Kurssymbol (leer = neu suchen)": "Price symbol (empty = search again)", "Kurs setzen: {a}": "Set price: {a}", "Letzter Kurs: {a} vom {b}": "Latest price: {a} from {b}", "Noch kein Kurs vorhanden.": "No price yet.",
  "Kurs ({c})": "Price ({c})", "Neue Buchung": "New booking", "Nur ein Eintrag in FinanzCheck, es wird keine Order ausgelöst.": "Only an entry in FinanzCheck; no order is placed.",
  "Position (Kauf/Verkauf bzw. Quelle)": "Position (buy/sell or source)", "Stück / Anteile": "Units / shares", "Gebühren ({c})": "Fees ({c})", "Steuern ({c}, nur Info)": "Taxes ({c}, info only)",
  "Buchung korrigieren": "Correct booking", "Kaufteil der Umschichtung neu berechnen (wenn nicht bestätigt)": "Recalculate the buy part of the switch (if not confirmed)",
  "Neuer Plan": "New plan", "Plan bearbeiten": "Edit plan", "Bucht am Fälligkeitstag automatisch mit dem Kurs nach Einstellung (nur Eintrag in FinanzCheck).": "Books automatically on the due date at the price per setting (only an entry in FinanzCheck).",
  "Bereits gebuchte Termine bleiben unverändert.": "Dates already booked stay unchanged.", "Menge als": "Quantity as", "Betrag ({c})": "Amount ({c})", "Gebühren je Buchung ({c})": "Fees per booking ({c})",
  "Ziel-Position (nur Umschichtung)": "Target position (switch only)", "Tag im Monat": "Day of the month", "Start (nur wiederkehrend)": "Start (recurring only)", "Ende (optional)": "End (optional)",
  "Datum (nur einmalig)": "Date (one-time only)", "alle N Monate (nur wiederkehrend)": "every N months (recurring only)", "Einzeltermine (JSON)": "Individual dates (JSON)", "Einzeltermine: kein gültiges JSON": "Individual dates: not valid JSON",
  "Diese Buchung wirklich löschen?": "Really delete this booking?", "Startdatum gespeichert, alles wird neu berechnet": "Start date saved, everything is being recalculated",
  "G/V historisch und G/V gesamt in der Summenzeile enthalten auch ausgeblendete oder archivierte Positionen ({a}).": "Historic G/L and total G/L in the total row also include hidden or archived positions ({a}).",
  "Klicken für Details": "Click for details", "Kurse (CSV)": "Prices (CSV)", "live {a}": "live {a}",
  // --- Konten
  "+ Neues Konto": "+ New account", "Neuer Stand": "New balance", "Konto bearbeiten": "Edit account", "Neues Konto": "New account", "Konto archivieren? Es zählt dann nicht mehr in Summen und Verläufen.": "Archive account? It will no longer count in totals and histories.",
  "Kontonummer / IBAN": "Account number / IBAN", "Inhaber": "Owner", "Art (z. B. Sparkonto)": "Type (e.g. savings account)", "Aktueller Stand ({c})": "Current balance ({c})", "Kontostand ({c})": "Balance ({c})",
  "Neuer Stand: {a}": "New balance: {a}", "Bisher {a} vom {b}. Der alte Stand bleibt im Verlauf erhalten.": "Previously {a} as of {b}. The old balance stays in the history.", "Diesen Stand aus dem Verlauf löschen?": "Delete this balance from the history?",
  "Verlauf: {a}": "History: {a}", "Summe": "Total", "Stand ({c})": "Balance ({c})",
  // --- Einstellungen
  "Kurse": "Prices", "Kurse jetzt abrufen": "Fetch prices now", "Kurse werden abgerufen …": "Fetching prices …", "Kursabruf": "Price fetch", "Ohne Kurs: {a}": "No price: {a}",
  "Statistik für Grafana": "Statistics for Grafana", "Statistik neu aufbauen": "Rebuild statistics", "Statistik": "Statistics", "Läuft sonst automatisch 60 s nach jeder Änderung.": "Otherwise runs automatically 60 s after every change.",
  "Import": "Import", "Probelauf": "Dry run", "Importieren": "Import", "Import – Probelauf": "Import – dry run", "Jetzt importieren": "Import now", "Neu prüfen": "Check again", "Jetzt verbuchen": "Post now",
  "Liest": "Reads", "Nur für fertige Importpläne: liest": "Only for ready-made import plans: reads", "im HA-Konfigurationsordner (der Probelauf schreibt nichts). Kontoauszüge importierst du im Reiter „Import“ mit „Kontoauszug hochladen“.": "in the HA configuration folder (the dry run writes nothing). Import bank statements in the “Import” tab with “Upload bank statement”.",
  "Importplan jetzt wirklich einspielen? Die Plan-Datei wird danach gelöscht.": "Really apply the import plan now? The plan file is deleted afterwards.",
  "Kontoumsätze jetzt wirklich importieren? Die Importdatei wird danach gelöscht.": "Really import the transactions now? The import file is deleted afterwards.",
  "Umbuchungen verbuchen (Probelauf)": "Post transfers (dry run)", "Es werden nur Umbuchungen verbucht, die": "Only transfers are posted that are", "neuer": "newer",
  "sind als der zuletzt eingetragene Kontostand. „enthalten“ = steckt schon im Stand.": "than the most recently entered balance. “included” = already part of the balance.",
  "Importdatei erstellen + Probelauf": "Create import file + dry run",
  "Einrichtung": "Setup", "Geführte Einrichtung": "Guided setup", "Starterpaket (Kategorien) anlegen": "Create starter pack (categories)", "Demo-Daten laden": "Load demo data", "Demo-Daten entfernen": "Remove demo data",
  "Checkliste „Erste Schritte“ einblenden": "Show “First steps” checklist", "Standardregeln für deutsche Händler verwenden": "Use default rules for German merchants",
  "Daten exportieren": "Export data",
  "Alle Daten exportieren (ZIP)": "Export all data (ZIP)",
  "Enthält alle Daten als JSON und je Tabelle als CSV (Semikolon, UTF-8). Die Datei ist nicht verschlüsselt: sicher aufbewahren.": "Contains all data as JSON and one CSV per table (semicolon, UTF-8). The file is not encrypted: keep it safe.",
  "Export wird erstellt …": "Creating export …",
  "Export heruntergeladen": "Export downloaded",
  "Export fehlgeschlagen": "Export failed",
  "Der vorherige Stand liegt als {f} im Ordner finanzcheck_export im Home-Assistant-Konfigurationsordner.": "The previous state is saved as {f} in the folder finanzcheck_export in the Home Assistant configuration folder.",
  "Export vom {d}, erstellt mit FinanzCheck {v}.": "Export from {d}, created with FinanzCheck {v}.",
  "Kurs-Hinweis": "Price notice",
  "Kein Kurs, die Position fehlt in Depotwert und Vermögen: {n}. Kurs unter „Depot“ von Hand oder per CSV setzen.": "No price, the position is missing from portfolio value and net worth: {n}. Set a price by hand or via CSV under “Portfolio”.",
  "Kurs veraltet (älter als {d} Tage): {n}. Online-Abruf prüfen oder Kurs von Hand oder per CSV setzen.": "Price out of date (older than {d} days): {n}. Check the online lookup or set a price by hand or via CSV.",
  "Beim letzten Kursabruf ({t}) kam kein neuer Kurs für: {n}. Es gilt der letzte bekannte Kurs.": "The last price lookup ({t}) returned no new price for: {n}. The last known price applies.",
  "Text": "Text",
  "Importprotokoll": "Import log", "Noch kein Import protokolliert.": "No import logged yet.", "Zeit": "Time", "Neu": "New", "Dubletten": "Duplicates", "Gelöscht übersprungen": "Skipped (deleted)", "Manuell zugeordnet": "Manually matched",
  "Details": "Details", "Rückgängig …": "Undo …", "rückgängig {t}": "undone {t}",
  "Gelöschte Bank-Umsätze, die beim Import nicht wieder angelegt werden: {n}.": "Deleted bank transactions that are not re-created on import: {n}.", "Gelöschte Umsätze vergessen": "Forget deleted transactions",
  "Ergebnis": "Result", "Anzahl": "Count", "Neu importiert": "Newly imported", "Dubletten (schon vorhanden)": "Duplicates (already present)", "Von dir gelöscht, übersprungen": "Deleted by you, skipped",
  "Manuelle Einträge zugeordnet": "Manual entries matched", "Umbuchungen": "Transfers", "Fixposten zugeordnet": "Fixed items matched", "Übersprungene Umsätze (bis zu 30)": "Skipped transactions (up to 30)", "Grund": "Reason",
  "Es wurde nichts übersprungen.": "Nothing was skipped.", "Bitte entweder den aktuellen Kurs pro Stück oder den aktuellen Gesamtwert eintragen, nicht beides": "Please enter either the current price per unit or the current total value, not both",
  "Für den Gesamtwert wird die Stückzahl gebraucht": "The number of units is needed for the total value", "Der aktuelle Wert kann nicht vor dem Stichtag liegen": "The current value cannot be before the reference date",
  "Bitte den Kurs oder den Gesamtwert eintragen": "Please enter the price or the total value", "Aktueller Kurs pro Stück ({c}, optional)": "Current price per unit ({c}, optional)",
  "oder den Gesamtwert eintragen": "or enter the total value", "oder aktueller Gesamtwert der Position ({c}, optional)": "or current total value of the position ({c}, optional)", "wird durch die Stückzahl geteilt": "is divided by the number of units",
  "Der aktuelle Wert gilt für den": "The current value applies to", "Der aktuelle Kurs gilt für den": "The current price applies to", "Ohne ISIN lässt sich der Kurs später mit „Kurs setzen“ ergänzen.": "Without an ISIN you can add the price later with “Set price”.",
  "Kurs pro Stück ({c})": "Price per unit ({c})", "oder aktueller Gesamtwert der Position ({c})": "or current total value of the position ({c})", "wird durch die Stückzahl ({n}) geteilt": "is divided by the number of units ({n})", "Regel für ähnliche Umsätze anlegen?": "Create a rule for similar transactions?", "Regel aus deiner Zuordnung": "Rule from your assignment",
  "Du hast die Zuordnung eines Umsatzes geändert. Es gibt {n} weitere Umsätze mit „{p}“.": "You changed the assignment of a transaction. There are {n} more transactions with “{p}”.",
  "{n} davon haben eine andere Zuordnung und würden mit der Regel geändert (von Hand gesetzte nie).": "{n} of them have a different assignment and would be changed by the rule (ones set by hand never).",
  "Alle haben schon diese Zuordnung; die Regel gilt künftig für neue Importe.": "All of them already have this assignment; the rule will apply to future imports.",
  "Vorgeschlagene Regel": "Suggested rule", "Wenn der Text „{p}“ enthält, dann „{k}“.": "If the text contains “{p}”, then “{k}”.", "Beispiele (würden geändert)": "Examples (would be changed)",
  "Mit „Regel anlegen“ siehst du die Regel noch einmal und kannst sie ändern. Danach kannst du sie mit Vorschau auf vorhandene Umsätze anwenden.": "With “Create rule” you see the rule once more and can change it. After that you can apply it to existing transactions with a preview.",
  "Wenn der Text eines Umsatzes den Suchtext enthält, wird ihm die gewählte Kategorie (oder der Fixposten) zugewiesen. Nach dem Speichern öffnet sich „Regeln neu anwenden“: dort wählst du den Zeitraum und siehst vorher, was sich ändert.": "If the text of a transaction contains the search text, the chosen category (or fixed item) is assigned to it. After saving, “Re-apply rules” opens: there you choose the period and see beforehand what changes.", "Nr.": "No.", "▲ Hoch": "▲ Up", "▼ Runter": "▼ Down", "erst nach Fixposten": "only after fixed items",
  "von Hand": "by hand", "Regel: {p}": "Rule: {p}", "Standard: {c}": "Default: {c}",
  "Kategorie oder Posten wurde von dir gesetzt und wird von Regeln nie überschrieben": "Category or item was set by you and is never overwritten by rules", "Zugeordnet durch deine Regel": "Assigned by your rule",
  "Zugeordnet durch eine eingebaute Standardregel": "Assigned by a built-in default rule",
  "Mehrere Begriffe trennst du mit | (oder). Die erste passende Regel in dieser Reihenfolge gilt; mit „Hoch“ und „Runter“ änderst du sie. Danach folgen deine Fixposten, dann die Standardregeln. Von Hand gesetzte Kategorien werden nie überschrieben. Welche Regel einen Umsatz zugeordnet hat, steht im Reiter Umsätze in der Spalte „Herkunft“.": "Separate several terms with | (or). The first matching rule in this order applies; use “Up” and “Down” to change it. After that come your fixed items, then the default rules. Categories set by hand are never overwritten. Which rule assigned a transaction is shown in the Transactions tab, column “Source”.", "Mögliche Dubletten (importiert)": "Possible duplicates (imported)", "Mögliche Dubletten (werden importiert)": "Possible duplicates (will be imported)",
  "Diese Umsätze ähneln einem schon vorhandenen (gleicher Betrag, Datum höchstens 3 Tage versetzt, ähnlicher Text). Sie werden importiert und nichts wird verworfen; ist einer doppelt, lösche ihn unter „Umsätze“.": "These transactions resemble an existing one (same amount, date at most 3 days apart, similar text). They are imported and nothing is discarded; if one is a duplicate, delete it under “Transactions”.",
  "{n} mögliche Dubletten, angezeigt werden die ersten {m}.": "{n} possible duplicates, the first {m} are shown.", "Vorhanden vom": "Existing from", "Vorhandener Text": "Existing text",
  "bereits vorhanden (gleicher Umsatz, Text anders geschrieben)": "already present (same transaction, text written differently)", "bereits vorhanden (gleiche Kennung)": "already present (same ID)", "bereits vorhanden (gleicher Umsatz)": "already present (same transaction)", "von dir gelöscht": "deleted by you",
  "Import rückgängig machen (Vorschau)": "Undo import (preview)",
  "Es werden {n} Umsätze dieses Imports entfernt.": "{n} transactions of this import will be removed.",
  "Es werden {n} Umsätze dieses Imports entfernt und {m} manuelle Einträge wiederhergestellt.": "{n} transactions of this import will be removed and {m} manual entries restored.", "Jetzt rückgängig machen": "Undo now", "Diesen Import wirklich rückgängig machen?": "Really undo this import?",
  "Die Umsätze lassen sich danach durch erneutes Einlesen der Datei wieder importieren. Der Stand der Lückenprüfung bleibt unverändert.": "Afterwards the transactions can be imported again by reading the file again. The gap check state stays unchanged.",
  "{n} davon hast du von Hand zugeordnet; diese Zuordnung geht verloren.": "{n} of them you assigned by hand; that assignment is lost.",
  "{n} davon sind schon im Kontostand verbucht; der Kontostand wird nicht zurückgesetzt.": "{n} of them are already posted to the account balance; the balance is not reset.",
  "{n} Umsätze entfernt": "{n} transactions removed", "{n} gemerkte Umsätze vergessen": "{n} remembered transactions forgotten",
  "Gemerkte gelöschte Umsätze vergessen? Sie kommen beim nächsten Import derselben Datei wieder.": "Forget remembered deleted transactions? They come back with the next import of the same file.",
  "Diesen Umsatz wirklich löschen? (Bei Bank-Umsätzen merkt sich FinanzCheck das: Er wird beim nächsten Import nicht wieder angelegt.)": "Really delete this transaction? (For bank transactions FinanzCheck remembers this: it will not be re-created on the next import.)",
  "Daten wiederherstellen": "Restore data", "Aus Export wiederherstellen …": "Restore from export …",
  "Ersetzt alle jetzigen Daten durch den Inhalt eines Exports (ZIP). Zuerst gibt es eine Vorschau; der jetzige Stand wird vor dem Ersetzen automatisch gesichert.": "Replaces all current data with the contents of an export (ZIP). A preview comes first; the current state is backed up automatically before replacing.",
  "Export wird geprüft …": "Checking export …", "Wiederherstellung fehlgeschlagen": "Restore failed", "Wiederherstellung läuft …": "Restore in progress …",
  "Wiederherstellung abgelehnt (nichts geändert)": "Restore rejected (nothing changed)", "Wiederherstellung: Vorschau (noch nichts geändert)": "Restore: preview (nothing changed yet)",
  "Wiederherstellung abgeschlossen": "Restore complete", "Jetzt wiederherstellen": "Restore now", "Bereich": "Area", "Jetzt": "Now", "Im Export": "In export",
  "Beim Wiederherstellen werden alle jetzigen Daten durch den Export ersetzt. Der jetzige Stand wird vorher automatisch als ZIP im Ordner finanzcheck_export gesichert.": "Restoring replaces all current data with the export. The current state is first backed up automatically as a ZIP in the folder finanzcheck_export.",
  "Wirklich alle jetzigen Daten durch den Export ersetzen?": "Really replace all current data with the export?",
  "Die Daten wurden aus dem Export übernommen.": "The data was taken over from the export.",
  "Kategorien": "Categories", "Posten": "Items", "Ist-Beträge": "Actual amounts", "Konten": "Accounts", "Kontostände": "Account balances", "Umsätze": "Transactions", "Regeln": "Rules",
  "Depots": "Depots", "Positionen": "Positions", "Depot-Transaktionen": "Depot transactions", "Sparpläne": "Savings plans", "Kurse": "Prices", "Live-Kurs-Markierungen": "Live price markers", "Einstellungen": "Settings",
  "Das ist kein FinanzCheck-Export (Formatkennung fehlt oder stimmt nicht).": "This is not a FinanzCheck export (format ID missing or wrong).",
  "Die Datei ist kein gültiges ZIP. Bitte den Export von FinanzCheck (finanzcheck_export_….zip) wählen.": "The file is not a valid ZIP. Please choose a FinanzCheck export (finanzcheck_export_….zip).",
  "Der Export enthält keine bekannten Daten.": "The export contains no known data.", "Die Daten im Export fehlen.": "The data in the export is missing.", "Die Exportversion fehlt oder ist ungültig.": "The export version is missing or invalid.",
  "Der Export ist unplausibel groß und wird nicht gelesen.": "The export is implausibly large and is not read.", "finanzcheck.json ist beschädigt und nicht lesbar.": "finanzcheck.json is damaged and unreadable.",
  "Online-Kursabfrage verwenden (Yahoo, OpenFIGI, optional Alpha Vantage)": "Use online price lookup (Yahoo, OpenFIGI, optionally Alpha Vantage)",
  "Ausgeschaltet geht nichts ins Internet; Kurse dann von Hand oder per CSV eintragen. Was gesendet wird: „docs/DATENSCHUTZ.md“ im Repository.": "When off, nothing goes to the internet; enter prices by hand or via CSV. What is sent: “docs/PRIVACY.md” in the repository.",
  "Online-Kursabfrage eingeschaltet, Kurse werden abgerufen.": "Online price lookup switched on, prices are being fetched.",
  "Online-Kursabfrage ausgeschaltet. Es wird nichts mehr ins Internet gesendet.": "Online price lookup switched off. Nothing is sent to the internet anymore.",
  "Die Online-Kursabfrage ist ausgeschaltet. Unter „Einstellungen“ einschalten oder Kurse von Hand/per CSV eintragen.": "The online price lookup is switched off. Switch it on under “Settings” or enter prices by hand or via CSV.",
  "Das Starterpaket legt fehlende Kategorien an und ändert vorhandene nicht. Demo-Daten gehen nur in einer leeren Installation.": "The starter pack creates missing categories and does not change existing ones. Demo data only works in an empty installation.",
  "Gespeichert. Mit „Regeln neu anwenden“ (Reiter Umsätze) auch für vorhandene Umsätze übernehmen.": "Saved. Use “Re-apply rules” (Transactions tab) to apply it to existing transactions too.",
  "Automatisch alle 3 Stunden (Aktien und ETFs tagsüber live, Fonds einmal täglich als Schlusskurs). Zweite Quelle: Alpha-Vantage-Schlüssel in den Optionen der Integration. Fonds ohne Online-Kurs: „Kurse aus CSV-Datei …“ oder im Reiter Depot „Kurse (CSV)“ an der Position. Letzter Kurs: {d}":
    "Automatically every 3 hours (stocks and ETFs live during the day, funds once a day as closing price). Second source: Alpha Vantage key in the integration options. Funds without an online price: use “Prices from CSV file …” or “Prices (CSV)” on the position in the Portfolio tab. Latest price: {d}",
  "Automatisch alle 3 Stunden (Aktien und ETFs tagsüber live, Fonds einmal täglich als Schlusskurs). Zweite Quelle: Alpha-Vantage-Schlüssel in den Optionen der Integration. Fonds ohne Online-Kurs: „Kurse aus CSV-Datei …“ oder im Reiter Depot „Kurse (CSV)“ an der Position. Letzter Kurs: {d}, {n} live":
    "Automatically every 3 hours (stocks and ETFs live during the day, funds once a day as closing price). Second source: Alpha Vantage key in the integration options. Funds without an online price: use “Prices from CSV file …” or “Prices (CSV)” on the position in the Portfolio tab. Latest price: {d}, {n} live",
  // --- Kontoauszug-Upload / CSV
  "Kontoauszug wird gelesen und geprüft …": "Reading and checking the bank statement …", "CSV wird gelesen …": "Reading CSV …", "Bitte entweder nur PDF- oder nur CSV-Dateien wählen": "Please choose either only PDF or only CSV files",
  "Kontoauszug abgelehnt (nichts gespeichert)": "Bank statement rejected (nothing saved)", "Kontoauszug geprüft": "Bank statement checked", "Kontoauszug-Import (Probelauf)": "Bank statement import (dry run)",
  "ABWEICHUNG": "MISMATCH", "LÜCKE": "GAP", "nicht geprüft": "not checked", "ok": "ok", "Liest": "Reads", "Spalte mit dem Datum": "Date column", "Spalte mit dem Kurs": "Price column", "Datumsformat": "Date format",
  "Tag.Monat.Jahr (31.01.2026)": "Day.Month.Year (31.01.2026)", "Monat/Tag/Jahr (01/31/2026)": "Month/Day/Year (01/31/2026)", "(ohne Name)": "(no name)",
  "Kurse importieren: {a}": "Import prices: {a}", "Datei zu groß (höchstens 2,5 MB)": "File too large (2.5 MB at most)",
  "{n} Kurse vom {a} bis {b} gefunden ({c} neu, {d} ändern vorhandene Kurse). Zuletzt: {e}": "{n} prices from {a} to {b} found ({c} new, {d} change existing prices). Latest: {e}",
  "{n} Kurse vom {a} bis {b} gefunden ({c} neu, {d} ändern vorhandene Kurse, {s} Zeilen übersprungen). Zuletzt: {e}": "{n} prices from {a} to {b} found ({c} new, {d} change existing prices, {s} rows skipped). Latest: {e}",
  "{n} neue und {c} geänderte Kurse übernommen ({a} bis {b})": "{n} new and {c} changed prices imported ({a} to {b})",
  // --- Einrichtung / Assistent / Demo
  "Willkommen bei FinanzCheck": "Welcome to FinanzCheck", "Es sind noch keine Daten vorhanden. So kommst du am schnellsten los:": "There is no data yet. This is the fastest way to get started:",
  "Geführte Einrichtung starten": "Start guided setup", "Starterpaket anlegen": "Create starter pack", "Demo-Daten laden": "Load demo data", "Selbst anfangen": "Start on my own", "Erste Schritte": "First steps",
  "Kategorien anlegen (Starterpaket oder eigene)": "Create categories (starter pack or your own)", "Konten mit aktuellem Stand eintragen": "Enter accounts with their current balance",
  "Feste Posten anlegen (Miete, Gehalt, Versicherungen …)": "Create fixed items (rent, salary, insurance …)", "Kontoumsätze importieren (PDF oder CSV) oder Ausgaben von Hand erfassen": "Import bank transactions (PDF or CSV) or enter expenses by hand",
  "Depot und Positionen anlegen (optional)": "Create portfolio and positions (optional)", "Kurse abrufen (optional)": "Fetch prices (optional)",
  "Assistent starten": "Start assistant", "Ausblenden": "Hide", "Öffnen": "Open", "Unter „Einstellungen“ → Einrichtung wieder einblenden.": "Show again under “Settings” → Setup.", "Unter „Einstellungen“ → Einrichtung wieder einblendbar.": "Can be shown again under “Settings” → Setup.",
  "Geführte Einrichtung: der Assistent fragt Schritt für Schritt nach Kategorien, Konten samt Stand, Depot mit Anfangsbeständen, festen Posten und den Kontoumsätzen. Jeder Schritt lässt sich überspringen.": "Guided setup: the assistant asks step by step for categories, accounts with balances, a depot with initial holdings, fixed items and the bank transactions. Every step can be skipped.",
  "Starterpaket: {n} gängige Kategorien (Lebensmittel, Energie, Gehalt …) anlegen. Du kannst sie jederzeit ändern, löschen oder eigene ergänzen.": "Starter pack: create {n} common categories (groceries, energy, salary …). You can change or delete them at any time or add your own.",
  "Oder erst alles ansehen: Demo-Daten laden (frei erfunden, mit einem Klick wieder entfernbar).": "Or look around first: load demo data (made up, removable with one click).",
  "Oder ganz von vorn: eigene Kategorien, Konten und Posten selbst anlegen.": "Or start from scratch: create your own categories, accounts and items.",
  "Demo-Daten aktiv.": "Demo data active.", "Alles hier ist erfunden. Die Langzeitstatistik (Grafana) wird solange nicht beschrieben.": "Everything here is made up. Long-term statistics (Grafana) are not written meanwhile.",
  "Demo-Daten geladen": "Demo data loaded", "Demo-Daten entfernt": "Demo data removed",
  "Erfundene Demo-Daten laden? Sie lassen sich mit einem Klick wieder entfernen (Banner oben). Solange sie aktiv sind, wird die Langzeitstatistik nicht beschrieben.": "Load made-up demo data? They can be removed with one click (banner at the top). While they are active, long-term statistics are not written.",
  "Alle Demo-Daten entfernen? Eigene Einträge bleiben erhalten.": "Remove all demo data? Your own entries are kept.",
  "Bitte zuerst die Demo-Daten entfernen (Banner oben).": "Please remove the demo data first (banner at the top).",
  "{a} Kategorien angelegt": "{a} categories created", "{a} Kategorien angelegt, {b} waren schon da": "{a} categories created, {b} already existed",
  "Einrichtung, Schritt {a} von {b}: {c}": "Setup, step {a} of {b}: {c}", "Kategorien": "Categories", "Konten": "Accounts", "Depot": "Portfolio", "Positionen und Anfangsbestände": "Positions and initial holdings", "Feste Posten": "Fixed items", "Kontoumsätze": "Bank transactions",
  "Speichern und weiter": "Save and continue", "Überspringen": "Skip", "Assistent beenden": "Quit assistant", "Speichern": "Save", "Abbrechen": "Cancel", "Schließen": "Close",
  "Assistent beendet": "Assistant ended", "Einrichtung abgeschlossen": "Setup complete",
  "Offene Punkte findest du jederzeit in der Checkliste „Erste Schritte“ auf der Übersicht. Den Assistenten kannst du unter „Einstellungen“ → Einrichtung erneut starten; er legt nur neue Einträge an und ändert nichts Vorhandenes.": "You can find open points at any time in the “First steps” checklist on the overview. You can restart the assistant under “Settings” → Setup; it only creates new entries and changes nothing existing.",
  "Kategorien sortieren Posten und Umsätze (Lebensmittel, Energie, Gehalt …). Das Starterpaket legt gängige an; du kannst sie später ändern, löschen oder eigene ergänzen.": "Categories organize items and transactions (groceries, energy, salary …). The starter pack creates common ones; you can change or delete them later or add your own.",
  "Starterpaket anlegen ({n} Kategorien)": "Create starter pack ({n} categories)",
  "Girokonto, Tagesgeld, Sparkonto … Der Stand von heute ist der Anfangsbestand; spätere Stände trägst du im Reiter Konten ein, der Verlauf bleibt erhalten.": "Checking account, savings … Today's balance is the initial balance; enter later balances in the Accounts tab, the history is kept.",
  "Danach noch ein Konto anlegen": "Then create another account", "Danach noch ein Depot anlegen": "Then create another depot", "Danach noch eine Position anlegen": "Then create another position", "Danach noch einen Posten anlegen": "Then create another item",
  "Girokonto": "Checking account", "Tagesgeld": "Savings account (instant access)", "Festgeld / Kündigungsgeld": "Fixed-term / notice deposit", "Sparkonto": "Savings account", "Bausparvertrag": "Building society contract", "Vorsorge / Rente": "Pension / retirement", "Bargeld": "Cash", "Sonstiges": "Other",
  "Stand ({c}) *": "Balance ({c}) *", "Hast du ein Wertpapierdepot? Sonst überspringen. Positionen (Fonds, ETFs, Aktien) folgen im nächsten Schritt.": "Do you have a securities depot? Otherwise skip. Positions (funds, ETFs, stocks) follow in the next step.",
  "Trage den Bestand von heute ein. Der Einstandskurs ist der Kurs pro Stück, ab dem die Gewinnrechnung zählt: nimm den heutigen Kurs, dann beginnt sie bei null (früheres Ergebnis unten als historischen Gewinn/Verlust eintragen). Mit ISIN holt FinanzCheck den Kursverlauf automatisch. Kennst du den aktuellen Wert, trage ihn unten ein, sonst gilt der Einstandskurs als aktueller Kurs und du kannst ihn später mit „Kurs setzen“ (Reiter Depot) ergänzen.": "Enter today's holding. The entry price is the price per unit from which the gain calculation counts: use today's price and it starts at zero (enter earlier results below as historic gain/loss). With an ISIN, FinanzCheck fetches the price history automatically. If you know the current value, enter it below; otherwise the entry price counts as the current price and you can add it later with “Set price” (Depot tab).",
  "Einstandskurs pro Stück ({c})": "Entry price per unit ({c})", "Stichtag": "Reference date", "Gewinn/Verlust bis zum Stichtag ({c}, optional)": "Gain/loss until the reference date ({c}, optional)", "Verlust mit Minus; leer = kein Wert": "Loss as negative; empty = no value",
  "Feste Posten sind regelmäßige Einnahmen und Ausgaben (Miete, Gehalt, Versicherung …). Sie bilden den Plan; die Kategorie bestimmt, ob es eine Einnahme oder Ausgabe ist.": "Fixed items are regular income and expenses (rent, salary, insurance …). They form the plan; the category determines whether it is income or an expense.",
  "Lade einen Kontoauszug (PDF der VR-Bank) oder eine CSV-Datei deiner Bank hoch. Du siehst zuerst einen Probelauf; erst danach wird importiert. Doppelte Umsätze erkennt FinanzCheck selbst, du kannst später jederzeit weitere Auszüge laden.": "Upload a bank statement (PDF of a VR bank) or a CSV file from your bank. You see a dry run first; only then is it imported. FinanzCheck detects duplicates itself, and you can load more statements at any time later.",
  "Kontoauszug jetzt hochladen": "Upload bank statement now",
  "Bitte eine Bezeichnung eintragen": "Please enter a name", "Bitte Name und Inhaber eintragen": "Please enter name and owner", "Bitte den Namen der Position eintragen": "Please enter the position name", "Bitte einen Namen eintragen": "Please enter a name",
  "Bitte eine Kategorie wählen (oder „+ Neue Kategorie …“)": "Please choose a category (or “+ New category …”)",
  "Bitte {a} als Zahl eintragen": "Please enter {a} as a number", "Bitte {a} als Zahl eintragen (größer als {b})": "Please enter {a} as a number (greater than {b})",
  "den Stand": "the balance", "die Stückzahl": "the number of units", "den Einstandskurs": "the entry price", "den historischen Gewinn/Verlust": "the historic gain/loss", "den Betrag": "the amount",
  "Kategorie angelegt: {a}": "Category created: {a}", "Kategorie „{a}“ angelegt": "Category “{a}” created",
  // --- Allgemein
  "Ausgaben": "Expenses", "Einnahmen": "Income", "Prozent": "Percent", "{n} Stk": "{n} units", "ohne Depot": "no depot", "Kurse abgerufen": "Prices fetched", "Keine Positionen mit ISIN.": "No positions with an ISIN.", "{n} Plan-Buchungen erzeugt.": "{n} plan bookings created.", "finanzcheck_import/import_plan.json": "finanzcheck_import/import_plan.json",
  "Fehler beim Laden:": "Error while loading:", "Fehler": "Error", "Nummer": "Number", "Aktueller Monat": "Current month", "Monat": "Month", "Plan": "Plan", "Status": "Status",
  // --- Upload / CSV-Zuordnung (Oberfläche)
  "Datei": "File", "Zeitraum": "Period", "Saldo": "Balance check", "Anschluss": "Continuity", "Probelauf Import": "Import dry run", "Hinweis:": "Note:",
  "Keine neuen Umsätze: dieser Auszug ist schon importiert.": "No new transactions: this statement has already been imported.",
  "Keine neuen Umsätze in dieser Datei.": "No new transactions in this file.",
  "Keine neuen Umsätze: {n} von dir gelöschte Umsätze werden nicht wieder angelegt. Unter „Import“ → „Importprotokoll“ lassen sie sich mit „Gelöschte Umsätze vergessen“ wieder zulassen.": "No new transactions: {n} transactions you deleted are not re-created. Under “Import” → “Import log” you can allow them again with “Forget deleted transactions”.", "Upload fehlgeschlagen": "Upload failed",
  "CSV nicht lesbar (nichts gespeichert)": "CSV not readable (nothing saved)", "CSV-Import: Spalten zuordnen": "CSV import: map columns", "Erste Zeilen der Datei": "First rows of the file", "Zuordnung": "Mapping",
  "Datei: {a} · Zuordnung {b}. Kodierung {c}, Trennzeichen „{d}“.": "File: {a} · mapping {b}. Encoding {c}, delimiter “{d}”.", "automatisch erkannt": "detected automatically", "aus gemerkter Zuordnung": "from remembered mapping", "von Hand gesetzt": "set by hand",
  "Tab": "tab", "– nicht verwenden –": "– do not use –", "(leer)": "(empty)", "Spalten {a}": "Columns {a}", "Tag.Monat.Jahr": "Day.Month.Year", "Monat/Tag/Jahr": "Month/Day/Year",
  "Vorzeichen umkehren (Ausgaben stehen positiv in der Datei)": "Reverse sign (expenses are positive in the file)",
  "Umsätze von {a} bis {b}, Summe {c}. Salden gibt es in CSV-Dateien meist nicht; sie werden nicht geprüft. Doppelte Umsätze erkennt der Import.": "transactions from {a} to {b}, total {c}. CSV files usually have no balances; they are not checked. The import detects duplicates.",
  "Importieren": "Import", "Zusammenfassung": "Summary",
  // --- Meldungen vom Server (Dienste, Upload, Prüfungen)
  "FinanzCheck ist nicht geladen": "FinanzCheck is not loaded", "Nicht freigegeben": "Not authorized", "Unbekannter Dienst {a}": "Unknown service {a}",
  "Der Upload konnte nicht gelesen werden": "The upload could not be read", "Keine Datei erhalten": "No file received", "Bitte entweder nur PDF-Dateien oder nur CSV-Dateien hochladen": "Please upload either only PDF files or only CSV files",
  "CSV-Datei zu groß (mehr als 10 MB)": "CSV file too large (more than 10 MB)", "Ungültige Spaltenzuordnung": "Invalid column mapping", "CSV konnte nicht gelesen werden ({a})": "CSV could not be read ({a})", "PDF konnte nicht gelesen werden ({a})": "PDF could not be read ({a})",
  "Das ist keine Textdatei (CSV).": "This is not a text file (CSV).", "Keine Kopfzeile mit Datum und Betrag gefunden. Bitte die Spalten von Hand zuordnen.": "No header row with date and amount found. Please map the columns by hand.",
  "Es ist keine Spalte für das Buchungsdatum zugeordnet.": "No column is mapped for the booking date.", "Es ist keine Spalte für den Betrag (oder Soll/Haben) zugeordnet.": "No column is mapped for the amount (or debit/credit).", "Keine Umsätze gefunden.": "No transactions found.",
  "Zeile {a}: Betrag nicht lesbar ({b})": "Row {a}: amount not readable ({b})", "… und {n} weitere Zeilen mit nicht lesbarem Betrag": "… and {n} more rows with unreadable amounts",
  "{a}: Dieses PDF-Layout wird nicht erkannt. PDF-Auszüge sind von Bank zu Bank und sogar zwischen Filialen derselben Bank unterschiedlich aufgebaut; gelesen werden nur die bekannten Layouts (VR-Banken, Sparkasse mit getrennten Spalten Soll/Haben). Bitte die Umsätze als CSV aus dem Online-Banking exportieren oder das PDF mit einem Konverter in CSV umwandeln und die CSV hochladen.": "{a}: This PDF layout is not recognised. PDF statements are built differently from bank to bank and even between branches of the same bank; only the known layouts are read (VR banks, Sparkasse with separate debit/credit columns). Please export the transactions as CSV from online banking, or convert the PDF to CSV with a converter and upload the CSV.", "{a}: Saldo weicht um {b} EUR ab": "{a}: balance differs by {b} EUR", "{a}: schließt nicht am vorherigen Auszug an": "{a}: does not connect to the previous statement",
  "{a}: nicht lesbar": "{a}: not readable",
  "Buchungsdatum": "Booking date", "Wertstellung (optional)": "Value date (optional)", "Betrag (mit Vorzeichen)": "Amount (signed)", "Ausgabe/Soll (eigene Spalte)": "Expense/debit (own column)", "Einnahme/Haben (eigene Spalte)": "Income/credit (own column)",
  "Soll/Haben-Kennzeichen": "Debit/credit indicator", "Art/Buchungstext": "Type/booking text", "Name Gegenseite": "Counterparty name", "Empfänger (bei Ausgaben)": "Payee (for expenses)", "Auftraggeber/Zahler (bei Einnahmen)": "Payer (for income)", "IBAN Gegenseite": "Counterparty IBAN", "Kontonummer Gegenseite (ohne IBAN)": "Counterparty account number (no IBAN)", "Bankleitzahl Gegenseite (ohne IBAN)": "Counterparty bank code (no IBAN)", "Status (vorgemerkt/gebucht)": "Status (pending/booked)",
  "Umschichtung braucht 'to_position'": "A switch needs 'to_position'", "Kauf unterstützt 'percent' nicht": "A buy does not support 'percent'", "Plan braucht 'date' (einmalig) oder 'rhythm' + 'start' (zyklisch)": "A plan needs 'date' (one-time) or 'rhythm' + 'start' (recurring)",
  "Plan ist entweder einmalig oder zyklisch": "A plan is either one-time or recurring", "Ungültiger price_mode": "Invalid price_mode",
  "Es liegt kein Importplan bereit (Datei finanzcheck_import/import_plan.json fehlt). Dieser Knopf ist nur für fertige Importpläne. Kontoauszüge importierst du im Reiter „Import“ mit „Kontoauszug hochladen“.": "No import plan is available (file finanzcheck_import/import_plan.json is missing). This button is only for ready-made import plans. Import bank statements in the “Import” tab with “Upload bank statement”.", "import_plan.json ist kein gültiges JSON": "import_plan.json is not valid JSON", "Import abgebrochen, nichts geschrieben: {a}": "Import aborted, nothing written: {a}",
  "Datei finanzcheck_import/bookings.json nicht gefunden": "File finanzcheck_import/bookings.json not found", "bookings.json ist kein gültiges JSON": "bookings.json is not valid JSON",
  "Bank-Umsätze: nur Kategorie, Posten, Art, Konto und Notiz sind änderbar": "Bank transactions: only category, item, type, account and note can be changed", "Regel braucht eine Kategorie oder einen Posten": "A rule needs a category or an item",
  "Demo-Daten sind aktiv: Die Langzeitstatistik wird erst nach dem Entfernen der Demo-Daten aufgebaut.": "Demo data is active: long-term statistics are only built after the demo data is removed.",
  "Unbekannte Kategorie im Starterpaket: {a}": "Unknown category in the starter pack: {a}", "Die Demo-Daten sind schon geladen.": "The demo data is already loaded.",
  "Demo-Daten lassen sich nur in einer leeren Installation laden, damit nichts vermischt wird.": "Demo data can only be loaded in an empty installation so nothing gets mixed up.", "Es sind keine Demo-Daten geladen.": "No demo data is loaded.",
  "Die Datei ist leer.": "The file is empty.", "Datums- und Kursspalte wurden nicht erkannt. Bitte im Dialog zuordnen.": "Date and price columns were not detected. Please map them in the dialog.",
  "Die Datei hat mehr als {n} Zeilen.": "The file has more than {n} rows.", "Keine gültigen Zeilen (Datum und Kurs) gefunden.": "No valid rows (date and price) found.", "{a} Zeilen konnten nicht gelesen werden (nur {b} gültige). Spalten prüfen.": "{a} rows could not be read (only {b} valid). Check the columns.",
  "Kategorie {a} unbekannt": "Category {a} unknown", "Position {a} unbekannt": "Position {a} unknown", "Posten {a} unbekannt": "Item {a} unknown", "Depot {a} unbekannt": "Depot {a} unknown", "Konto {a} unbekannt": "Account {a} unknown",
  "Umsatz {a} unbekannt": "Transaction {a} unknown", "Transaktion {a} unbekannt": "Booking {a} unknown", "Plan {a} unbekannt": "Plan {a} unknown", "Regel {a} unbekannt": "Rule {a} unknown", "Kein Stand für {a} am {b}": "No balance for {a} on {b}",
  "kein Kurs in {a} gefunden (Kurs manuell mit set_price oder per CSV eintragen)": "no price in {a} found (enter the price with set_price or via CSV)",
  "{n} neue/geänderte Kurse ({a}, Zwischenstand {b})": "{n} new/changed prices ({a}, interim {b})", "{n} neue/geänderte Kurse ({a})": "{n} new/changed prices ({a})", "{n} neue/geänderte Kurse (Alpha Vantage {a})": "{n} new/changed prices (Alpha Vantage {a})",
  "Fehler: {a}": "Error: {a}", "Yahoo ohne Treffer, Alpha Vantage: Abruflimit erreicht ({a})": "Yahoo without result, Alpha Vantage: request limit reached ({a})",
  // --- Eingabe-Fehler vom Dienst-Schema
  "required key not provided": "required key not provided",
  "z. B. {j} – null überspringt den Termin": "e.g. {j} – null skips the date",
  "Letzter Kurs: {d}": "Latest price: {d}",
  "{a} *": "{a} *",
  // --- Ansicht in Home Assistant (Dashboard-Vorlage, Grafana)
  "Ansicht in Home Assistant": "View in Home Assistant", "Dashboard-Vorlage anzeigen": "Show dashboard template", "Grafana einrichten": "Set up Grafana",
  "Das Panel hier funktioniert sofort. Wer die Zahlen zusätzlich auf einem eigenen Home-Assistant-Dashboard oder in Grafana sehen will, findet hier die Vorlage und die Anleitung.": "This panel works right away. If you also want the figures on your own Home Assistant dashboard or in Grafana, you will find the template and the instructions here.",
  "Dashboard-Vorlage": "Dashboard template", "FinanzCheck-Dashboard (Vorlage)": "FinanzCheck dashboard (template)",
  "Laufende Ausgaben pro Monat nach Kategorie": "Running expenses per month by category", "Vermögen": "Net worth", "Vermögen im Verlauf": "Net worth over time", "Ausgaben pro Monat: Plan und Ist": "Expenses per month: plan and actual",
  "Einnahmen Plan": "Income plan", "Einnahmen Ist": "Income actual", "Ausgaben Plan": "Expenses plan", "Ausgaben Ist": "Expenses actual", "Saldo Plan": "Balance plan",
  "Kontostände gesamt": "Account balances total", "Depot Einstandswert": "Portfolio cost basis", "Depot Gewinn/Verlust (offen)": "Portfolio gain/loss (unrealized)", "Depot Gewinn/Verlust seit Kauf": "Portfolio gain/loss since purchase",
  "Nur Standardkarten von Home Assistant (Entitäten, Statistikdiagramm) und die mitgelieferte Karte „custom:finanzcheck-month-card“. Es muss nichts zusätzlich installiert werden; die Monatskarte lädt die Integration selbst.": "Only standard Home Assistant cards (entities, statistics graph) and the bundled card “custom:finanzcheck-month-card”. Nothing else has to be installed; the integration loads the month card itself.",
  "Einstellungen → Dashboards → „Dashboard hinzufügen“ → Neues Dashboard von Grund auf. Nicht die Seite „Übersicht“ bearbeiten: Dort gibt es keinen Raw-Editor.": "Settings → Dashboards → “Add dashboard” → New dashboard from scratch. Do not edit the “Overview” page: it has no raw editor.",
  "Dashboard öffnen → Stift (Bearbeiten) → ⋮ → „Raw-Konfigurationseditor“. Fehlt der Punkt, im Benutzerprofil den „Erweiterten Modus“ einschalten.": "Open the dashboard → pencil (edit) → ⋮ → “Raw configuration editor”. If the item is missing, turn on “Advanced mode” in your user profile.",
  "Den gesamten Inhalt durch die Vorlage unten ersetzen und speichern. Für ein vorhandenes Dashboard nur den Block ab „- title: FinanzCheck“ unter „views:“ einfügen.": "Replace the whole content with the template below and save. For an existing dashboard only insert the block starting at “- title: FinanzCheck” under “views:”.",
  "In Zwischenablage kopieren": "Copy to clipboard", "In die Zwischenablage kopiert": "Copied to clipboard", "Bitte den Text markieren und mit Strg+C kopieren": "Please select the text and copy it with Ctrl+C",
  "Die Monatskarte zeigt Daten nur für Administratoren. Die Verlaufsdiagramme brauchen Langzeitstatistik: Sie entsteht erst, wenn echte Daten (keine Demo-Daten) vorhanden sind. Bei Bedarf im Reiter „Einstellungen“ „Statistik neu aufbauen“ drücken.": "The month card only shows data to administrators. The history charts need long-term statistics: they only exist once real data (not demo data) is present. If needed press “Rebuild statistics” on the “Settings” tab.",
  "Entitäten nicht gefunden: {a}. Bitte die Entitäts-IDs unter Einstellungen → Geräte & Dienste → FinanzCheck prüfen.": "Entities not found: {a}. Please check the entity IDs under Settings → Devices & services → FinanzCheck.",
  "Grafana ist optional und für Fortgeschrittene. Es liest die Langzeitstatistik der Integration direkt aus der Home-Assistant-Datenbank.": "Grafana is optional and for advanced users. It reads the integration's long-term statistics directly from the Home Assistant database.",
  "Voraussetzungen": "Requirements", "Einrichten": "Set up",
  "Grafana (eigener Server oder Add-on), erreichbar im Heimnetz.": "Grafana (own server or add-on), reachable in your home network.",
  "Home Assistant nutzt als Recorder-Datenbank MariaDB oder MySQL (recorder: db_url). Mit der Standard-Datenbank SQLite funktioniert dieses Dashboard nicht.": "Home Assistant uses MariaDB or MySQL as recorder database (recorder: db_url). This dashboard does not work with the default SQLite database.",
  "In Grafana eine Datenquelle vom Typ MySQL zur Home-Assistant-Datenbank, am besten mit einem Benutzer, der nur lesen darf.": "In Grafana a data source of type MySQL pointing to the Home Assistant database, preferably with a read-only user.",
  "Langzeitstatistik ist vorhanden (echte Daten; entsteht nach Änderungen automatisch, sonst „Statistik neu aufbauen“).": "Long-term statistics exist (real data; created automatically after changes, otherwise “Rebuild statistics”).",
  "Datei „grafana/FinanzCheck-Grafana.json“ aus dem Repository herunterladen.": "Download the file “grafana/FinanzCheck-Grafana.json” from the repository.",
  "Grafana → Dashboards → Neu → „Importieren“ → Datei hochladen → bei „MariaDB“ die eigene MySQL-Datenquelle wählen.": "Grafana → Dashboards → New → “Import” → upload the file → at “MariaDB” choose your own MySQL data source.",
  "Ausführliche Anleitung mit Fehlersuche: „docs/GRAFANA.md“ im Repository (https://github.com/Reluca/ha-finanzcheck).": "Detailed instructions with troubleshooting: “docs/GRAFANA.md” in the repository (https://github.com/Reluca/ha-finanzcheck).",
};

if (!customElements.get("finanzcheck-panel")) customElements.define("finanzcheck-panel", FinanzCheckPanel);
