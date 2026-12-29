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
const NT_ON = "<!--nt-->", NT_OFF = "<!--/nt-->";  // Markierung für Text, der schon in der Anzeigesprache gebaut ist (Klartext der Regeln, T-125)
const trHtml = (html) => {
  if (LANG === "de") return html.includes(NT_ON) ? html.split(NT_ON).join("").split(NT_OFF).join("") : html;
  let skip = false, raw = false;  // Inhalt von <style> und markierte Stellen nicht übersetzen
  return html.split(/(<[^>]*>)/).map((part, i) => {
    if (i % 2) {
      if (part === NT_ON) { raw = true; return ""; }
      if (part === NT_OFF) { raw = false; return ""; }
      if (/^<style\b/i.test(part)) skip = true; else if (/^<\/style>/i.test(part)) skip = false;
      return part.replace(/\b(title|placeholder|aria-label)="([^"]*)"/g, (_m, a, v) => `${a}="${esc(raw ? unesc(v) : trText(unesc(v)))}"`);
    }
    return skip || raw || !part ? part : esc(trText(unesc(part)));
  }).join("");
};
const ask = (msg) => confirm(trText(msg));
/* Symbolauswahl (T-091): gepflegte Liste mit Suchbegriffen (Deutsch und Englisch); Name|Begriffe|englische Begriffe. Nur lokal, ohne Internet. */
const ICON_DATA = [
  "home|Haus Wohnung Wohnen Miete Eigenheim|house apartment rent",
  "home-city|Stadt Wohnung Mehrfamilienhaus|city home",
  "home-variant|Haus Heim Zuhause|house",
  "home-lightning-bolt|Haus Strom Energie|house electricity",
  "office-building|Büro Gebäude Firma Arbeit|office building company",
  "domain|Gebäude Firma Verwaltung|building company",
  "city|Stadt Gemeinde Abgaben Stadtwerke|city municipality",
  "key|Schlüssel Miete Wohnung|key rent",
  "bed|Bett Schlafen Hotel Möbel|bed sleep hotel",
  "sofa|Sofa Möbel Wohnzimmer Einrichtung|sofa furniture",
  "lamp|Lampe Beleuchtung|lamp light",
  "lightbulb|Glühbirne Licht Beleuchtung|light bulb",
  "washing-machine|Waschmaschine Haushaltsgeräte|washing machine appliance",
  "fridge|Kühlschrank Haushaltsgeräte|fridge appliance",
  "stove|Herd Küche Haushaltsgeräte|stove kitchen",
  "broom|Besen Reinigung Putzen Haushalt|broom cleaning household",
  "hammer-wrench|Werkzeug Handwerker Reparatur Baumarkt|tools repair hardware",
  "hammer|Hammer Baumarkt Handwerk|hammer hardware",
  "wrench|Schraubenschlüssel Werkstatt Reparatur|wrench repair",
  "screwdriver|Schraubendreher Werkzeug Baumarkt|screwdriver tool",
  "flower|Blume Garten Pflanzen|flower garden plants",
  "tree|Baum Garten Natur|tree garden nature",
  "sprinkler|Rasensprenger Garten Bewässerung|sprinkler garden",
  "fence|Zaun Garten|fence garden",
  "flash|Strom Blitz Energie Elektrizität|electricity power energy",
  "lightning-bolt|Strom Blitz Energie|electricity power",
  "water|Wasser Abwasser Wasserversorgung|water sewage",
  "water-pump|Wasserpumpe Abwasser Zweckverband|water pump sewage",
  "fire|Feuer Gas Heizung Wärme|fire gas heating",
  "radiator|Heizkörper Heizung Wärme|radiator heating",
  "thermometer|Temperatur Heizung Wärme|temperature heating",
  "solar-power|Solar Photovoltaik Einspeisevergütung Sonne|solar photovoltaic feed-in",
  "solar-panel|Solar Photovoltaik Modul|solar panel",
  "white-balance-sunny|Sonne Solar|sun solar",
  "wind-turbine|Windkraft Windrad Energie|wind turbine",
  "battery|Batterie Akku Speicher|battery storage",
  "power-plug|Stecker Steckdose Strom|plug power",
  "gas-cylinder|Gasflasche Gas Flüssiggas|gas cylinder",
  "car|Auto Kfz PKW Fahrzeug|car vehicle",
  "car-electric|Elektroauto E-Auto Laden|electric car",
  "car-wrench|Autowerkstatt Reparatur Inspektion Kfz|car repair service",
  "car-wash|Autowäsche Autowaschanlage|car wash",
  "tire|Reifen Auto|tire car",
  "gas-station|Tankstelle Tanken Benzin Diesel Kraftstoff|gas station fuel",
  "ev-station|Ladestation Laden Elektroauto|charging station",
  "parking|Parken Parkplatz Parkgebühr|parking",
  "road-variant|Straße Maut Fahren|road toll",
  "taxi|Taxi Fahrdienst|taxi",
  "bus|Bus Nahverkehr ÖPNV|bus public transport",
  "train|Zug Bahn Deutsche Bahn Fahrkarte|train rail ticket",
  "tram|Straßenbahn Nahverkehr|tram",
  "subway-variant|U-Bahn Nahverkehr|subway",
  "airplane|Flugzeug Flug Reise Urlaub|airplane flight travel",
  "ferry|Fähre Schiff Reise|ferry ship",
  "bike|Fahrrad Rad Radfahren|bike bicycle",
  "motorbike|Motorrad Roller|motorbike",
  "scooter|Roller Moped|scooter",
  "cart|Einkaufswagen Einkauf Supermarkt Lebensmittel|cart shopping groceries",
  "basket|Korb Einkauf Lebensmittel|basket shopping",
  "shopping|Einkaufstasche Shopping Kaufen|shopping bag",
  "store|Laden Geschäft Markt|store shop",
  "storefront|Geschäft Laden Einzelhandel|storefront shop",
  "food-apple|Apfel Obst Lebensmittel Gesund|apple fruit food",
  "carrot|Karotte Gemüse Lebensmittel|carrot vegetable",
  "bread-slice|Brot Bäcker Bäckerei Lebensmittel|bread bakery",
  "cheese|Käse Lebensmittel|cheese",
  "food|Essen Lebensmittel Verpflegung|food",
  "silverware-fork-knife|Restaurant Essen Gaststätte Besteck|restaurant eating out cutlery",
  "pizza|Pizza Essen Lieferdienst|pizza food delivery",
  "hamburger|Burger Fastfood Essen|burger fast food",
  "coffee|Kaffee Café Cafe|coffee cafe",
  "beer|Bier Getränke Kneipe Bar|beer drinks bar",
  "glass-wine|Wein Getränke Bar|wine drinks",
  "cup|Tasse Getränke|cup drinks",
  "cake-variant|Kuchen Torte Geburtstag|cake birthday",
  "cookie|Keks Süßigkeiten Snack|cookie sweets",
  "tshirt-crew|T-Shirt Kleidung Textilien|t-shirt clothes",
  "hanger|Kleiderbügel Kleidung Haushalt Textilien|hanger clothes",
  "shoe-formal|Schuhe Kleidung|shoes clothes",
  "hat-fedora|Hut Kleidung Mode|hat clothes fashion",
  "glasses|Brille Optiker Sehhilfe|glasses optician",
  "watch|Uhr Armbanduhr Schmuck|watch jewelry",
  "ring|Ring Schmuck Juwelier|ring jewelry",
  "diamond-stone|Schmuck Diamant Luxus|diamond jewelry luxury",
  "gift|Geschenk Präsent Weihnachten Geburtstag|gift present christmas",
  "package-variant|Paket Versand Post Lieferung|package shipping delivery",
  "package-variant-closed|Paket Versand Bestellung|package order",
  "truck-delivery|Lieferung Spedition Versand|delivery shipping",
  "mailbox|Briefkasten Post Briefe Porto|mailbox post mail",
  "email|E-Mail Brief Nachricht|email mail",
  "cash|Bargeld Geld Bargeldabhebung|cash money",
  "cash-multiple|Geld Bargeld Scheine|cash money bills",
  "cash-plus|Einnahme Geldeingang Gehalt Lohn|income cash in salary",
  "cash-minus|Ausgabe Geldausgang|expense cash out",
  "cash-refund|Erstattung Rückzahlung Gutschrift|refund reimbursement",
  "cash-register|Kasse Laden Einnahmen|cash register",
  "hand-coin|Hand Geld Einnahme Zahlung|hand coin payment",
  "account-cash|Gehalt Lohn Person Geld|salary wage person money",
  "credit-card|Kreditkarte Karte Zahlung|credit card payment",
  "credit-card-outline|Karte Zahlung EC-Karte|card payment",
  "wallet|Geldbeutel Portemonnaie Geld|wallet",
  "wallet-giftcard|Gutschein Geschenkkarte|gift card",
  "bank|Bank Sparkasse Konto Gebühren|bank account fees",
  "bank-transfer|Überweisung Umbuchung Bank|bank transfer",
  "piggy-bank|Sparschwein Sparen Rücklage|piggy bank savings",
  "safe|Tresor Sparen Sicherheit|safe savings",
  "currency-eur|Euro Geld Währung|euro currency",
  "percent|Prozent Zinsen Rabatt|percent interest discount",
  "calculator|Rechner Berechnung Steuer Buchhaltung|calculator tax accounting",
  "receipt|Quittung Beleg Rechnung Kassenbon|receipt invoice",
  "file-document|Dokument Vertrag Rechnung|document contract invoice",
  "file-percent|Steuer Steuerbescheid Finanzamt|tax statement",
  "chart-line|Kurs Entwicklung Börse Diagramm|chart stock development",
  "chart-pie|Aufteilung Verteilung Diagramm|pie chart distribution",
  "trending-up|Gewinn Anstieg Rendite Aktien|profit rise return",
  "trending-down|Verlust Rückgang|loss decline",
  "finance|Finanzen Börse Aktien Depot|finance stock portfolio",
  "bitcoin|Bitcoin Krypto Kryptowährung|bitcoin crypto",
  "scale-balance|Gericht Recht Anwalt Justiz|law court lawyer",
  "gavel|Gericht Recht Anwalt|gavel law",
  "shield-check|Versicherung Schutz Sicherheit|insurance protection",
  "shield-home|Hausratversicherung Gebäudeversicherung|home insurance",
  "shield-car|Kfz-Versicherung Autoversicherung|car insurance",
  "shield-account|Haftpflicht Versicherung Person|liability insurance",
  "umbrella|Regenschirm Versicherung Schutz|umbrella insurance",
  "briefcase|Arbeit Beruf Geschäft Koffer|work job business",
  "account-tie|Beruf Arbeit Chef Gehalt|job work boss",
  "handshake|Vertrag Vereinbarung Handel|handshake contract",
  "heart|Herz Gesundheit Familie|heart health family",
  "heart-pulse|Gesundheit Herz Arzt|health heart doctor",
  "hospital-box|Krankenhaus Klinik Arzt|hospital clinic",
  "medical-bag|Arzt Medizin Krankenversicherung Gesundheit|doctor medical health",
  "pill|Medikament Tabletten Apotheke|pill medicine pharmacy",
  "needle|Spritze Impfung Arzt|syringe vaccination",
  "tooth|Zahnarzt Zahn Zahnzusatz|tooth dentist",
  "stethoscope|Arzt Stethoskop Praxis|stethoscope doctor",
  "lotion-plus|Pflege Drogerie Körperpflege Creme|lotion care drugstore",
  "face-woman-shimmer|Kosmetik Körperpflege Friseur Beauty|cosmetics beauty",
  "content-cut|Friseur Haarschnitt Schere|hairdresser haircut scissors",
  "shower|Dusche Bad Körperpflege|shower bath",
  "bathtub|Badewanne Bad|bathtub bath",
  "toilet|Toilette WC Bad|toilet",
  "dumbbell|Sport Fitnessstudio Fitness Training|sport gym fitness",
  "run|Laufen Joggen Sport|running sport",
  "swim|Schwimmen Schwimmbad Sport|swimming pool sport",
  "soccer|Fußball Sport Verein|soccer football sport",
  "tennis|Tennis Sport Verein|tennis sport",
  "golf|Golf Sport|golf",
  "ski|Ski Wintersport|ski winter sport",
  "yoga|Yoga Entspannung|yoga relaxation",
  "spa|Wellness Sauna Entspannung|spa wellness",
  "phone|Telefon Festnetz Anruf|phone landline",
  "cellphone|Handy Mobilfunk Smartphone|mobile phone cellphone",
  "wifi|Internet WLAN DSL Provider|internet wifi provider",
  "web|Internet Webseite Domain Hosting|web internet website hosting",
  "router-wireless|Router Internet WLAN|router wifi",
  "television|Fernseher TV Fernsehen Rundfunk|television tv broadcasting",
  "radio|Radio Rundfunk Rundfunkbeitrag|radio broadcasting fee",
  "movie|Film Kino Streaming Video|movie cinema streaming",
  "play-circle|Streaming Abo Video Wiedergabe|streaming subscription video",
  "music|Musik Streaming Konzert|music streaming concert",
  "headphones|Kopfhörer Musik Hörbuch|headphones music",
  "newspaper|Zeitung Zeitschrift Abo Presse|newspaper magazine subscription",
  "book-open-variant|Buch Lesen Bücher Bibliothek|book reading library",
  "book|Buch Bücher|book",
  "laptop|Laptop Computer Notebook|laptop computer",
  "monitor|Monitor Bildschirm Computer|monitor screen computer",
  "printer|Drucker Druckkosten Büro|printer office",
  "cloud|Cloud Speicher Online|cloud storage online",
  "gamepad-variant|Spiele Gaming Konsole Videospiele|games gaming console",
  "camera|Kamera Foto Fotografie|camera photo",
  "controller|Spielkonsole Gaming|console gaming",
  "school|Schule Bildung Kita Ausbildung|school education",
  "human-child|Kind Kinder Familie|child children family",
  "baby-face-outline|Baby Kleinkind Kindergeld|baby infant child benefit",
  "baby-carriage|Kinderwagen Baby Kind|stroller baby child",
  "account-child|Kind Kinder Taschengeld|child pocket money",
  "account-group|Familie Gruppe Verein Mitglieder|family group club members",
  "account-arrow-right|Überweisung Person Taschengeld|transfer person pocket money",
  "account|Person Konto Benutzer|person account user",
  "card-account-details|Ausweis Mitgliedschaft Personalausweis|id card membership",
  "account-heart|Familie Partner Beziehung|family partner",
  "teddy-bear|Teddy Spielzeug Kind|teddy toy child",
  "puzzle|Spielzeug Spiel Puzzle Hobby|toy game puzzle hobby",
  "paw|Haustier Tier Tierarzt|pet animal vet",
  "dog|Hund Haustier Hundesteuer|dog pet",
  "cat|Katze Haustier|cat pet",
  "fish|Fisch Aquarium Haustier|fish aquarium pet",
  "bone|Tierfutter Hund|pet food dog",
  "beach|Strand Urlaub Reise|beach vacation travel",
  "palm-tree|Palme Urlaub Reise|palm tree vacation",
  "bag-suitcase|Koffer Reise Urlaub|suitcase travel vacation",
  "map-marker|Ort Reise Standort|location travel",
  "tent|Zelt Camping Urlaub|tent camping vacation",
  "bed-king|Hotel Übernachtung Urlaub|hotel overnight vacation",
  "ticket|Ticket Eintritt Veranstaltung Karte|ticket admission event",
  "theater|Theater Oper Kultur|theater opera culture",
  "party-popper|Party Feier Veranstaltung|party celebration",
  "balloon|Ballon Geburtstag Feier|balloon birthday party",
  "guitar-acoustic|Gitarre Musikunterricht Instrument|guitar music lessons instrument",
  "palette|Malen Kunst Hobby|painting art hobby",
  "hook|Angeln Hobby Haken|fishing hobby hook",
  "church|Kirche Kirchensteuer Spende|church church tax donation",
  "charity|Spende Wohltätigkeit Hilfe|donation charity",
  "hand-heart|Spende Hilfe Ehrenamt|donation help volunteering",
  "flag|Flagge Staat Behörde|flag state authority",
  "stamper|Behörde Amt Gebühr Stempel|authority office fee",
  "license|Lizenz Führerschein Genehmigung|license permit",
  "card-text|Ausweis Gebühr Behörde|id card fee",
  "bank-minus|Kontoführung Gebühren Bank|account fees bank",
  "calendar|Kalender Termin Datum|calendar date",
  "calendar-month|Monat Kalender Abo Monatlich|month calendar monthly",
  "calendar-sync|Wiederkehrend Abo Dauerauftrag|recurring subscription standing order",
  "repeat|Wiederkehrend Dauerauftrag Abo|repeat recurring standing order",
  "swap-horizontal|Umbuchung Transfer Tausch|transfer swap",
  "transfer|Umbuchung Übertrag|transfer",
  "arrow-up-bold|Ausgabe Hoch Zunahme|expense up",
  "arrow-down-bold|Einnahme Runter Rückgang|income down",
  "clock-outline|Zeit Uhr Frist|time clock deadline",
  "bell|Erinnerung Hinweis Alarm|reminder alert bell",
  "alert|Warnung Achtung Hinweis|warning attention",
  "check-circle|Erledigt Bezahlt OK Häkchen|done paid ok check",
  "star|Favorit Stern Wichtig|favorite star important",
  "tag|Etikett Kategorie Preis|tag category price",
  "bookmark|Lesezeichen Merken|bookmark",
  "dots-horizontal|Sonstiges Weitere Rest Andere|other more misc",
  "help-circle|Unbekannt Frage Fragezeichen|unknown question",
  "lock|Schloss Sicherheit Tresor Verschlüsselung|lock security encryption",
  "cog|Einstellungen Technik Wartung|settings technology maintenance",
  "tools|Werkzeuge Wartung Reparatur|tools maintenance repair",
];
const foldIcon = (t) => String(t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ß/g, "ss");
const ICONS = ICON_DATA.map((l) => { const [n, de, en] = l.split("|"); return { name: "mdi:" + n, de, hay: foldIcon(n.replace(/-/g, " ") + " " + de + " " + en) }; });
/* Suche: alle Wörter müssen als Wortteil vorkommen; Treffer im Namen zuerst. Ohne Suchbegriff alle Symbole. */
const iconSearch = (q) => {
  const words = foldIcon(q).split(/[^a-z0-9]+/).filter(Boolean);
  if (!words.length) return ICONS;
  return ICONS.filter((i) => words.every((w) => i.hay.includes(w))).sort((a, b) => (b.name.includes(words[0]) ? 1 : 0) - (a.name.includes(words[0]) ? 1 : 0));
};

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
/* Datum aus JJJJ-MM-TT oder TT.MM.JJJJ als JJJJ-MM-TT (sonst ""), für das Datumsfeld Vertragsende (T-140) */
const isoDay = (v) => {
  const t = String(v ?? "").trim(); let y, m, d, r;
  if ((r = /^(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ].*)?$/.exec(t))) [y, m, d] = [r[1], r[2], r[3]];
  else if ((r = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(t))) [y, m, d] = [r[3], r[2], r[1]];
  else return "";
  const dt = new Date(Date.UTC(Number(y), Number(m) - 1, Number(d)));
  return dt.getUTCFullYear() === Number(y) && dt.getUTCMonth() === Number(m) - 1 && dt.getUTCDate() === Number(d) ? `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}` : "";
};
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
  if (r.days) return r.days === 7 ? `wöchentlich ab ${r.first || "?"}` : `alle ${r.days} Tage ab ${r.first || "?"}`;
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
  { n: "rtype", l: "Rhythmus", t: "select", v: r.days ? "days" : r.months ? "months" : r.every > 1 ? "every" : "monthly",
    o: [["monthly", "monatlich"], ["every", "alle N Monate"], ["months", "feste Monate"], ["days", "wöchentlich / alle 14 / 28 Tage"]] },
  { n: "rdays", l: "Abstand in Tagen", t: "select", v: String(r.days || 14), o: [["7", "7 Tage (wöchentlich)"], ["14", "14 Tage"], ["28", "28 Tage"]], w: ["rtype", "days"] },
  { n: "rfirst", l: "Erster Termin (der Betrag fällt bei jedem Termin an)", t: "date", v: r.first || todayIso(), w: ["rtype", "days"] },
  { n: "rn", l: "Alle wie viele Monate?", t: "number", v: r.every > 1 ? r.every : 3, w: ["rtype", "every"] },
  { n: "rfrom", l: "Erste Fälligkeit im Monat", t: "month", v: r.from || ymNow(), w: ["rtype", "every"] },
  { n: "rmonths", l: "Monate, z. B. 2,5,8,11", t: "text", v: (r.months || []).join(","), w: ["rtype", "months"] },
];
const readRhythm = (v) =>
  v.rtype === "monthly" ? { every: 1 }
    : v.rtype === "every" ? { every: Number(v.rn), from: v.rfrom }
    : v.rtype === "days" ? { days: Number(v.rdays), first: v.rfirst }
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
/* Gemeinsame Tabellen-Komponente (T-096/T-120/T-122/T-123): ein Scrollbereich je Tabelle für beide Richtungen mit begrenzter Höhe,
   fixe Kopfzeile, die waagerechte Leiste liegt am unteren Rand des sichtbaren Ausschnitts. Spaltenklasse "cut" kürzt lange Texte mit
   Tooltip (voller Text im title). opt.big = Kennung: Knopf „Tabelle groß anzeigen“ (Vollbild im Reiter). */
/* Regeln (T-124): Suchbereich ("Suchen in") und Richtung einheitlich benennen; fehlende Felder (Regeln aus früheren Versionen) gelten als "beides" und "alle" */
const RULE_SCOPES = [["both", "Gegenseite und Verwendungszweck"], ["counterparty", "nur Gegenseite"], ["purpose", "nur Verwendungszweck"], ["amazon", "Amazon-Artikel (Artikelnamen der Bestellung)"]];
const ruleScopeLabel = (s) => (RULE_SCOPES.find((x) => x[0] === s) || RULE_SCOPES[0])[1];
const ruleScopeChip = (s) => (s === "counterparty" ? '<span class="chip">Gegenseite</span>' : s === "purpose" ? '<span class="chip">Verwendungszweck</span>' : s === "amazon" ? '<span class="chip">Amazon-Artikel</span>' : "");
const ruleDirLabel = (s) => (s === "out" ? "↓ Ausgaben" : s === "in" ? "↑ Einnahmen" : "↕ Alle");
/* Klartext einer Regel (T-125): ein Satz, in der Anzeigesprache gebaut (Bausteine mit {a}, {b} stehen im englischen Wörterbuch) und mit NT_ON/NT_OFF
   vor der erneuten Übersetzung geschützt. Der Satz folgt denselben Feldern wie die Prüfung im Server (Suchen in, UND, Ausschluss, Richtung, Rückfall). */
const TL = (de, vals = {}) => {
  const t = LANG === "de" ? de : (Object.prototype.hasOwnProperty.call(ENX, de) ? ENX[de] : Object.prototype.hasOwnProperty.call(EN, de) ? EN[de] : de);
  return t.replace(/\{(\w+)\}/g, (_m, k) => (vals[k] === undefined ? "" : vals[k]));
};
const TH = (de, vals = {}) => `${NT_ON}${esc(TL(de, vals))}${NT_OFF}`;  // wie TL, aber als HTML vor der erneuten Übersetzung geschützt
const ruleTerms = (pattern) => String(pattern || "").split("|").map((x) => x.trim()).filter(Boolean).map((w) => (LANG === "de" ? `„${w}“` : `“${w}”`));
const ruleTermsText = (pattern) => ruleTerms(pattern).reduce((a, b) => (a ? TL("{a} oder {b}", { a, b }) : b), "");
const RULE_SUBJECT = { both: "der Text aus Gegenseite und Verwendungszweck", counterparty: "die Gegenseite", purpose: "der Verwendungszweck", amazon: "die Artikelnamen der Amazon-Bestellung" };
const ruleSubject = (s) => TL(RULE_SUBJECT[RULE_SUBJECT[s] ? s : "both"]);
const ruleSentence = (r, catName = "", itemName = "") => {
  const conds = [];
  if (ruleTerms(r.pattern).length) conds.push(TL("{a} {b} enthält", { a: ruleSubject(r.pattern_in), b: ruleTermsText(r.pattern) }));
  if (ruleTerms(r.and_pattern).length) conds.push(TL("{a} {b} enthält", { a: ruleSubject(r.and_in), b: ruleTermsText(r.and_pattern) }));
  if (ruleTerms(r.not_pattern).length) conds.push(TL("{a} nicht {b} enthält", { a: ruleSubject(r.not_in), b: ruleTermsText(r.not_pattern) }));
  const cond = conds.reduce((a, b) => (a ? TL("{a} und {b}", { a, b }) : b), "");
  const dir = TL(r.sign === "out" ? "Gilt für Ausgaben" : r.sign === "in" ? "Gilt für Einnahmen" : "Gilt für Ausgaben und Einnahmen");
  const res = [catName ? TL("Kategorie {a}", { a: catName }) : "", itemName ? TL("Fixposten {a}", { a: itemName }) : ""].filter(Boolean).reduce((a, b) => (a ? TL("{a}, {b}", { a, b }) : b), "") || TL("keine Zuordnung");
  return TL("{a}, wenn {b}. Ergebnis: {c}.", { a: dir, b: cond || "…", c: res }) + (r.fallback ? " " + TL("Nur wenn kein Fixposten passt.") : "");
};
const ruleSentenceHtml = (r, catName, itemName) => `${NT_ON}${esc(ruleSentence(r, catName, itemName))}${NT_OFF}`;
const plainText = (h) => String(h).replace(/<[^>]*>/g, " ").replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim().replace(/"/g, "&quot;");
const table = (cols, rows, sort = null, opt = null) => {
  const inner = `<div class="scroll"><table><thead><tr>${cols.map((c) => c[2] && sort
    ? `<th class="${c[1] || ""} sortable" data-act="${sort.act}" data-id="${c[2]}" title="Nach dieser Spalte sortieren">${esc(c[0])}${sort.key === c[2] ? (sort.dir === "asc" ? " ▲" : " ▼") : ""}</th>`
    : `<th class="${c[1] || ""}">${esc(c[0])}</th>`).join("")}</tr></thead><tbody>${
    rows.length ? rows.map((r) => { const cells = Array.isArray(r) ? r : r.cells, tr = Array.isArray(r) ? "" : ` class="${r.cls || ""}" ${r.attr || ""}`;
      return `<tr${tr}>${cells.map((cell, i) => { const c1 = (cols[i] && cols[i][1]) || ""; return `<td class="${c1}"${/(^|\s)cut(\s|$)/.test(c1) ? ` title="${plainText(cell)}"` : ""}>${cell}</td>`; }).join("")}</tr>`; }).join("")
      : `<tr><td colspan="${cols.length}" class="muted">Keine Einträge</td></tr>`}</tbody></table></div>`;
  return opt && opt.big ? `<div class="tw" data-tw="${esc(opt.big)}"><div class="twbar">${btn("Tabelle groß anzeigen", "tw-big", { id: opt.big })}</div>${inner}</div>` : inner;
};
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
.scroll{overflow:auto;max-height:var(--tmax,70vh);background:var(--card-background-color);border-radius:10px;margin:6px 0}
.scroll thead th{position:sticky;top:0;z-index:2;background:var(--card-background-color);box-shadow:inset 0 -1px 0 var(--divider-color)}
td.ws{min-width:300px;max-width:520px}tr.hi td{background:color-mix(in srgb,var(--primary-color) 18%,transparent)}.chip.warnchip{background:var(--warning-color,#f9a825);color:#000}
.modal.rules{width:min(820px,100%)}.rprev{margin-top:12px;border-top:1px solid var(--divider-color);padding-top:8px}.rsent{margin:6px 0}.rhead{font-weight:600;margin:8px 0 2px}.rwarn{margin:6px 0;padding:6px 10px;border-left:4px solid var(--warning-color,#f9a825);background:color-mix(in srgb,var(--warning-color,#f9a825) 15%,transparent)}
.rpart+.rpart:before{content:" · "}.modal.why{width:min(640px,100%)}ul.why{padding-left:20px;margin:8px 0}ul.why li{margin:4px 0}ul.why li.rsent{list-style:none;margin-left:-4px;font-style:italic}
td.cut{max-width:240px;overflow:hidden;text-overflow:ellipsis}td.cut.cutw{max-width:340px}td.act{white-space:normal;min-width:140px}td.actw{min-width:270px}td.act .b{margin:1px}
.twbar{display:flex;justify-content:flex-end;margin-top:4px}.twbar .b{margin:0;font-size:11px}
.tw.full{position:fixed;inset:2vh 2vw;z-index:15;background:var(--card-background-color);border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;box-shadow:0 0 0 100vmax rgba(0,0,0,.45)}
.tw.full .scroll{--tmax:none;flex:1;min-height:0;max-height:none;margin:6px 0 0}
.mhead{display:flex;align-items:flex-start;justify-content:space-between;gap:8px}.mhead h3{margin-top:0}.mhead .b{margin:0;flex:none;font-size:12px}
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
.modal label{display:block;font-size:12px;color:var(--secondary-text-color);margin-top:10px}
.modal .bar:has(label){align-items:flex-end}.modal .bar:has(label) label{margin-top:0}.modal .bar:has(label)>.b{margin:0 2px;padding:8px 12px;font-size:13px}
.modal.imp{width:min(980px,100%)}.modal.cmp{width:min(520px,100%)}.modal.cmp:has(details[open]){width:min(980px,100%)}.modal .scroll{--tmax:55vh}
.overlay:has(.modal.big){padding:2vh 2vw}.modal.big{width:100%;max-width:none;box-sizing:border-box;min-height:96vh;display:flex;flex-direction:column}.modal.big .bar.foot{margin-top:auto}.modal.big .scroll{--tmax:calc(100vh - 270px)}
@media (max-width:760px){.mhead .bigbtn,.twbar{display:none}}
.iconrow{display:flex;gap:6px;align-items:center}.iconrow input{flex:1}.iconrow ha-icon{flex:none;--mdc-icon-size:24px}.iconrow .b{flex:none;margin:0;padding:8px 10px}.icongrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:6px;margin:10px 0;max-height:50vh;overflow:auto}.icontile{display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 4px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);color:var(--primary-text-color);cursor:pointer;font-size:11px;word-break:break-all}.icontile:hover{border-color:var(--primary-color)}.icontile::after{content:attr(data-n)}.iconq{margin-top:4px}
.impdet{margin:10px 0}.impdet>summary{cursor:pointer;font-weight:600}.impdet .impdet{margin:6px 0 0}.impdet pre{max-height:240px;overflow:auto}
.modal select[data-act=imp-acc]{width:auto;min-width:220px;max-width:100%}.modal td:has(>select[data-act=imp-acc]){min-width:230px}.modal td:has(>select[data-act=opn-cat]),.modal td:has(>select[data-act=imp-sug-cat]){min-width:210px}.modal input:not([type=checkbox]),.modal select,.modal textarea{width:100%;box-sizing:border-box;margin-top:3px}
.yaml{width:100%;box-sizing:border-box;font-family:monospace;font-size:12px;background:var(--card-background-color,transparent);color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:6px;padding:8px}
.modal .hint{font-size:11px;color:var(--secondary-text-color)}.err{color:var(--error-color,#c62828);font-size:13px;margin-top:8px}
.modal.rp{width:min(540px,100%)}.modal.rp.wide{width:min(880px,100%)}.rp-sel{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0 4px}.rp-sel .rp-badge{display:inline-flex;gap:4px;white-space:nowrap}.rp-sel .b{margin-left:auto}.rp-body{display:flex;flex-wrap:wrap;gap:16px;margin-top:10px}.rp-pre{display:flex;flex-direction:column;gap:6px;width:210px;max-width:100%}.rp-pre .b{margin:0;padding:8px 10px;text-align:left;font-size:13px}.rp-pre .b.on{background:var(--primary-color);color:var(--text-primary-color,#fff);border-color:var(--primary-color)}
.rp-cal{flex:1;min-width:270px;max-width:420px}.rp-head{display:flex;gap:8px;align-items:center;margin-bottom:8px;flex-wrap:wrap}.rp-badge{background:var(--primary-color);color:var(--text-primary-color,#fff);border-radius:12px;padding:2px 10px;font-size:12px}.rp-nav{display:flex;gap:6px;align-items:center;margin-bottom:6px}.rp-nav select{flex:1}
.rp-grid{display:grid;grid-template-columns:repeat(8,1fr);gap:2px;text-align:center;font-size:12px}.rp-grid .wk{background:var(--divider-color);color:var(--secondary-text-color);border-radius:4px;padding:6px 0}.rp-grid .dh{font-weight:600;color:var(--secondary-text-color);padding:6px 0}
.rp-d{border:0;background:none;color:var(--primary-text-color);padding:6px 0;border-radius:6px;cursor:pointer;font:inherit}.rp-d.o{color:var(--secondary-text-color);opacity:.55}.rp-d.in{background:color-mix(in srgb,var(--primary-color) 22%,transparent)}.rp-d.s,.rp-d.e{background:var(--primary-color);color:var(--text-primary-color,#fff);font-weight:700;opacity:1}.rp-d.t{outline:2px solid var(--warning-color,#ff9800);outline-offset:-2px}.rp-d:hover{outline:1px solid var(--primary-color)}
.bar.foot{justify-content:flex-end;flex-wrap:wrap;margin-top:14px}
.modal.spl{width:min(720px,100%)}.splrow{display:grid;grid-template-columns:minmax(120px,1.4fr) 100px minmax(100px,1fr) auto auto;gap:6px;align-items:center;margin-top:8px}.splrow input,.splrow select{margin-top:0!important}.splrest{margin-top:10px;font-size:14px}
.b.ok{background:var(--success-color,#2e7d32);color:#fff;border-color:transparent}
.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:var(--primary-text-color);color:var(--card-background-color);padding:9px 16px;border-radius:8px;z-index:30;font-size:13px;max-width:90%}
.toast.bad{background:var(--error-color,#c62828);color:#fff}pre{white-space:pre-wrap;font-size:12px}
tr.sum td{font-weight:700;border-top:2px solid var(--divider-color);background:var(--secondary-background-color,transparent)}
.banner{margin:8px 0;border-left:4px solid var(--warning-color,#f9a825)}.steps{list-style:none;padding:0;margin:8px 0}.steps li{padding:4px 0;display:flex;align-items:center;gap:8px}.steps .ok{color:var(--success-color,#2e7d32)}.steps .done span{color:var(--secondary-text-color);text-decoration:line-through}
tr.grp{cursor:pointer;font-weight:600}tr.grp:hover td{background:var(--secondary-background-color,rgba(127,127,127,.12))}
tr.sub td{color:var(--secondary-text-color);background:var(--secondary-background-color,rgba(127,127,127,.06))}tr.sub td:nth-child(3){padding-left:26px}
.st{display:inline-block;padding:1px 9px;border-radius:10px;border:1px solid var(--stc);background:color-mix(in srgb,var(--stc) 20%,transparent);color:var(--primary-text-color);font-size:12px;font-weight:600;white-space:nowrap}
.st-booked{--stc:#2e7d32}.st-partial{--stc:#f9a825}.st-expected{--stc:#757575}.st-overdue{--stc:#ef6c00}.st-auto{--stc:#1976d2}.st-missed{--stc:#9e9e9e;border-style:dashed}
td i.exp{color:var(--secondary-text-color)}.stlegend{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0}.stnote{font-weight:400;color:var(--secondary-text-color);font-size:11px;margin-left:4px}
`;

class FinanzCheckPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview"; this._month = ymNow(); this._data = null; this._error = null;
    this._showArchived = false; this._itemQ = ""; this._itemsLowOpen = false; this._posFilter = ""; this._allTx = false;
    this._hideZero = (() => { try { return localStorage.getItem("fc_hide_zero") === "1"; } catch (e) { return false; } })();
    this._openGroups = new Set();
    this._esc = (e) => this._onEsc(e);
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
    this.shadowRoot.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.id && e.target.id.startsWith("q_")) this.do_booking_quick(); });
  }
  set hass(h) { const first = !this._hass; this._hass = h; if (first) this.load(); }
  set narrow(_v) {} set route(_v) {} set panel(_v) {}

  async load() {
    try {
      this._data = await this._hass.callWS({ type: "finanzcheck/data", month: this._month }); this._error = null; this._rulesInfo = null;
      setFormat(this._hass.locale?.language || this._hass.language, this._data.currency);
    }
    catch (e) { this._error = e.message || JSON.stringify(e); }
    if (this._tab === "tax" && !this._error) await this.taxFetch();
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
    const keep = this.scrollTop, sameTab = this._lastTab === this._tab;  // Bildlauf der Tabellen nur innerhalb desselben Reiters übernehmen
    const snap = sameTab ? this.scrollSnap(this.shadowRoot.querySelector && this.shadowRoot.querySelector(".wrap")) : null;
    if (!sameTab) this._twFull = null;
    this._lastTab = this._tab;
    let body;
    if (this._error) body = `<div class="card"><b>Fehler beim Laden:</b> ${esc(this._error)}<br>${btn("Neu laden", "reload", {}, "p")}</div>`;
    else if (!this.D) body = '<div class="muted">Lade …</div>';
    else body = this["tab_" + this._tab]();
    const tabs = [["overview", "Übersicht"], ["month", "Monat"], ["bookings", "Umsätze"], ["items", "Posten"], ["depot", "Depot"], ["accounts", "Konten"], ["tax", "Steuerjahr"], ["import", "Import"], ["tools", "Einstellungen"]];
    const demo = this.D?.onboarding?.demo ? `<div class="card banner"><b>Demo-Daten aktiv.</b> Alles hier ist erfunden. Die Langzeitstatistik (Grafana) wird solange nicht beschrieben. ${btn("Demo-Daten entfernen", "demo-off", {}, "d")}</div>` : "";
    this.shadowRoot.innerHTML = trHtml(`<style>${CSS}</style><div class="wrap"><h1>FinanzCheck</h1>${demo}
      <div class="tabs">${tabs.map(([k, l]) => `<button class="tab ${this._tab === k ? "on" : ""}" data-act="tab" data-tab="${k}">${l}</button>`).join("")}
      <span style="flex:1"></span>${btn("↻ Neu laden", "reload")}</div>${this.D && (this._tab === "overview" || this._tab === "depot") ? this.priceNotice() : ""}${body}</div>`);
    this.scrollTop = keep;
    const wrapEl = this.shadowRoot.querySelector && this.shadowRoot.querySelector(".wrap");
    if (snap && wrapEl) this.scrollRestore(wrapEl, snap, true);
    this.twApply();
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

  /* Teilzahlungen (T-075): Ist = Summe der Teilzahlungen, „Rückgängig“ nimmt die letzte zurück */
  partCell(r) {
    const parts = (this.D.partials_month || {})[r.id] || [];
    const rest = Math.round((r.plan - (r.actual || 0)) * 100) / 100;
    return (parts.length ? `<span class="muted" style="padding:0">${parts.length} Teilzahlungen${rest > 0 ? `, Rest ${eur(rest)}` : ""}</span> ` : "") + btn("Teilzahlung", "part-add", { id: r.id }) + (parts.length ? btn("Rückgängig", "part-undo", { id: r.id }) : "");
  }
  do_part_add(id) {
    const it = this.D.items[id];
    this.openForm({ title: `Teilzahlung: ${it ? it.name : ""}`, note: "Das Ist des Monats ist die Summe aller Teilzahlungen. Ein vorher von Hand eingetragener Wert zählt als erste Teilzahlung.", fields: [
      { n: "amount", l: `Betrag (${CUR})`, t: "number", r: true }, { n: "date", l: "Datum", t: "date", v: todayIso() }],
    onSubmit: async (v) => {
      const r = await this.call("add_partial_payment", { id, month: this._month, amount: Number(v.amount), date: v.date });
      const x = (r && r.response) || r || {};
      this.toast(x.rest > 0 ? `Teilzahlung gespeichert, Rest ${eur(x.rest)}` : "Teilzahlung gespeichert");
    } });
  }
  async do_part_undo(id) {
    if (!ask("Die letzte Teilzahlung zurücknehmen?")) return;
    try { await this.call("undo_partial_payment", { id, month: this._month }); this.toast("Teilzahlung zurückgenommen"); } catch (e) { /* Toast kam schon */ }
  }

  /* Status je Posten (T-119): Farbe UND Symbol/Text, Berechnung kommt vom Server (rhythm.month_status) */
  stChip(st) {
    const days = st.days === 1 ? "Überfällig seit 1 Tag" : `Überfällig seit ${st.days} Tagen`;
    const map = {
      booked: ["✓", "Gebucht"], expected: ["○", "Erwartet"], auto: ["⟳", "Automatisch"], missed: ["–", "Nicht gebucht"],
      overdue: ["!", st.days > 0 ? days : "Überfällig"], partial: ["◐", `Teilweise, Rest ${eur(st.rest)}`],
    };
    const [sym, txt] = map[st.status] || ["", st.status];
    return `<span class="st st-${st.status}"><span aria-hidden="true">${sym}</span> ${esc(txt)}</span>` + (st.status === "partial" && st.open_kind === "overdue" ? `<span class="stnote">${esc(st.days === 1 ? "überfällig seit 1 Tag" : `überfällig seit ${st.days} Tagen`)}</span>` : "");
  }
  tab_month() {
    const ms = this.D.month_summary, mst = this.D.month_status || { rows: {}, totals: {}, counts: {} };
    const all = [...ms.items].sort((a, b) => dueSort(a.due_day) - dueSort(b.due_day) || a.name.localeCompare(b.name));
    const stOf = (r) => mst.rows[r.id] || { status: "booked", rest: 0, days: 0, open: false };
    const rows = this._monthOpen ? all.filter((r) => stOf(r).open) : all;
    const missedAny = Object.values(mst.totals).some((t) => t.missed > 0);
    const cols = [["Richtung"], ["Plan", "r"], ["Ist (erfasst)", "r"], ["Davon gebucht", "r"], ["Davon automatisch", "r"], ["Noch erwartet", "r"], ["Überfällig", "r"], ...(missedAny ? [["Nicht gebucht", "r"]] : [])];
    const tot = Object.entries(ms.totals).map(([d, t]) => { const x = mst.totals[d] || {};
      return [esc(DIRS[d] || d), eur(t.plan), eur(t.actual), eur(x.booked || 0), eur(x.auto || 0), eur(x.expected || 0), x.overdue > 0 ? `<b>${eur(x.overdue)}</b>` : eur(x.overdue || 0), ...(missedAny ? [eur(x.missed || 0)] : [])]; });
    const SYM = { booked: ["✓", "Gebucht"], partial: ["◐", "Teilweise"], expected: ["○", "Erwartet"], overdue: ["!", "Überfällig"], auto: ["⟳", "Automatisch"], missed: ["–", "Nicht gebucht"] };
    const legend = Object.keys(SYM).filter((k) => (mst.counts || {})[k])
      .map((k) => `<span class="st st-${k}"><span aria-hidden="true">${SYM[k][0]}</span> ${esc(SYM[k][1])} <b>${mst.counts[k]}</b></span>`).join("");
    return `<div class="bar">${this.pager()}<label>Monat <input type="month" data-act="month" value="${esc(this._month)}"></label>
      <label><input type="checkbox" data-act="month-open" ${this._monthOpen ? "checked" : ""}> Nur offene anzeigen</label>
      <span class="muted">Ist-Beträge eintragen und mit Enter/Tab speichern. „Bank“ = aus zugeordneten Kontoumsätzen, „automatisch“ = gilt ab Fälligkeit als Ist. Ein eigener Wert hat immer Vorrang. Leer speichern löscht den eigenen Wert.</span></div>
      ${table(cols, tot, null, { big: "month_sum" })}
      <div class="stlegend">${legend}</div>
      ${table([["Fällig"], ["Posten"], ["Status"], ["Kategorie"], ["Plan", "r"], ["Ist", "r"], ["Teilzahlung"]],
        rows.map((r) => { const st = stOf(r);
          return [dueText(r.due_day), esc(r.name), this.stChip(st), esc(this.catName(r.category)), st.status === "expected" || st.status === "missed" ? `<i class="exp">${eur(r.plan)}</i>` : eur(r.plan),
            `<input type="number" step="0.01" data-act="actual" data-id="${r.id}" value="${r.actual_source === "manual" ? r.actual : ""}" placeholder="${r.actual_source ? r.actual : r.plan}">${r.actual_source === "auto" ? '<span class="chip">automatisch</span>' : r.actual_source === "bank" ? '<span class="chip">Bank</span>' : ""}`,
            this.partCell(r)]; }), null, { big: "month_items" }) }
      ${this._monthOpen && rows.length < all.length ? `<div class="muted">${all.length - rows.length} gebuchte oder automatische Posten ausgeblendet. Die Summen oben zählen alle Posten.</div>` : ""}
      <div class="muted">Status: Gebucht = Ist deckt den Plan (Bank, Eingabe oder Teilzahlungen). Teilweise = Ist kleiner als Plan. Erwartet = Fälligkeitstag noch nicht vorbei. Überfällig = Fälligkeitstag vorbei, aber keine Buchung. Automatisch = gilt ab Fälligkeit als Ist ohne Bankbuchung. Posten ohne Fälligkeitstag und Rhythmen länger als ein Monat sind nie überfällig; in vergangenen Monaten heißen sie Nicht gebucht. Der Status ist nur eine Anzeige, das Ist ändert er nicht.</div>`;
  }

  /* Posten (T-129): oben "Mit Zuordnung" (Umsatz in den letzten 12 Monaten, geplant im laufenden/nächsten Monat, Ist automatisch; vom Server abgeleitet,
     D.items_active), darunter eingeklappt "Noch ohne Umsätze (n)". Suche und Archivierte-Haken gelten für beide Abschnitte. */
  itemsSplit() {
    const q = foldIcon(this._itemQ || "").trim(), active = new Set(this.D.items_active || []), cats = this.D.categories;
    const catOk = ([, c]) => this._showArchived || !c.archived;
    const hit = (it, c) => !q || [it.name, c && c.name, it.extra && it.extra.Wer, it.extra && it.extra.Vertragsnummer].some((x) => foldIcon(x).includes(q));
    const top = {}, low = {}, seen = new Set();
    for (const [id, it] of Object.entries(this.D.items)) {
      if (!this._showArchived && it.archived) continue;
      seen.add(it.category);
      if (!hit(it, cats[it.category])) continue;
      ((active.has(id) ? top : low)[it.category] ||= []).push([id, it]);
    }
    const byName = (a, b) => a[1].name.localeCompare(b[1].name);
    const topCats = Object.entries(cats).filter(([id]) => top[id]).filter(catOk).sort(byName);
    // Kategorien ohne sichtbare Posten (leer, oder nur archivierte) erscheinen unten, damit sie weiter bearbeitbar sind
    const lowCats = Object.entries(cats).filter(([id, c]) => catOk([id, c]) && (low[id] || (!seen.has(id) && !c.archived && (!q || foldIcon(c.name).includes(q))))).sort(byName);
    const lowN = lowCats.reduce((n, [id]) => n + (low[id] || []).length, 0), topN = topCats.reduce((n, [id]) => n + top[id].length, 0);
    return { top, low, topCats, lowCats, topN, lowN, q };
  }

  tab_items() {
    const ym = ymNow(), sp = this.itemsSplit(), forced = !!sp.q && sp.lowN > 0, open = forced || this._itemsLowOpen;
    let out = `<div class="bar">${btn("+ Neuer Posten", "item-new", {}, "p")}${btn("+ Neue Kategorie", "cat-new")}${btn("Aus Vorlage …", "item-tpl")}${btn("Erkennen & Hinweise", "recurring-open")}${btn("Budgets", "budgets-open")}${btn("Kalender & Prognose", "outlook-open")}
      <label><input type="checkbox" data-act="archived" ${this._showArchived ? "checked" : ""}> Archivierte zeigen</label>
      <label title="Setzt das Ende eines Postens selbst, sobald sein Vertragsende vorbei ist (Standard aus). Rückgängig: das Ende im Posten leeren."><input type="checkbox" data-act="ce-auto" ${this.D.contract_end_auto ? "checked" : ""}> Posten zum Vertragsende automatisch beenden</label>
      <label>Suche <input type="search" data-act="items-q" value="${esc(this._itemQ || "")}" placeholder="Posten, Kategorie, Wer, Vertrag"></label></div>`;
    const ce = this.D.contract_expired || [];
    if (ce.length) out += `<div class="card" style="padding:10px;margin:8px 0"><b>Vertrag abgelaufen: Posten beenden?</b>${table([["Posten"], ["Vertragsende"], ["Plan endet nach"], ["", "act"]],
      ce.map((a) => [esc(a.name || ""), dateDe(a.contract_end), esc(`${a.end_month.slice(5)}/${a.end_month.slice(0, 4)}`), this.ceButtons(a.item)]))}</div>`;
    const block = (cid, c, list, key) => {
      list = (list || []).sort((a, b) => a[1].name.localeCompare(b[1].name));
      return `<h2>${esc(c.name)}<span class="chip">${esc(DIRS[c.direction] || c.direction)}</span>${c.archived ? '<span class="chip">archiviert</span>' : ""}${c.auto_actual ? '<span class="chip">Ist automatisch</span>' : ""} ${btn("Kategorie bearbeiten", "cat-edit", { id: cid })}</h2>` +
        table([["Posten"], ["Betrag", "r"], ["Rhythmus"], ["Fällig"], ["Wer / Vertrag", "w"], ["", "act"]],
          list.map(([id, it]) => [esc(it.name) + (it.archived ? '<span class="chip">archiviert</span>' : "") + (this.isAuto(it) ? '<span class="chip">automatisch</span>' : ""), eur(curAmount(it, ym)), esc(rhythmText(it.rhythm)), dueText(it.due_day),
            esc([it.extra?.Wer, it.extra?.Vertragsnummer].filter(Boolean).join(" · ")),
            btn("Bearbeiten", "item-edit", { id }) + btn("Betrag ändern", "item-amount", { id }) + btn(it.archived ? "Aktivieren" : "Archivieren", "item-arch", { id }, it.archived ? "" : "d")]), null, list.length > 8 ? { big: `${key}:${cid}` } : null);
    };
    out += `<h2 class="itop">Mit Zuordnung (${sp.topN})</h2><div class="muted">Posten mit einem Umsatz in den letzten 12 Monaten, geplante Posten (Start in diesem oder dem nächsten Monat) und Posten mit „Ist automatisch“.</div>`;
    out += sp.topCats.length ? sp.topCats.map(([cid, c]) => block(cid, c, sp.top[cid], "items")).join("") : `<div class="muted">${sp.q ? "Kein Treffer in diesem Abschnitt." : "Noch kein Posten mit Zuordnung."}</div>`;
    if (sp.lowN || sp.lowCats.length) {
      out += `<h2 class="ilow">${btn(`${open ? "▾" : "▸"} Noch ohne Umsätze (${sp.lowN})`, "items-low", {})}</h2>`;
      if (open) out += `<div class="muted">Posten ohne Umsatz in den letzten 12 Monaten (Vorlagen, spätere oder frühere Posten). Sobald ein Umsatz zugeordnet wird, steht der Posten oben.</div>` + sp.lowCats.map(([cid, c]) => block(cid, c, sp.low[cid], "itemslow")).join("");
    }
    return out;
  }
  do_items_low() { this._itemsLowOpen = !this._itemsLowOpen; this.render(); }

  /* Watchlist (T-076): beobachtete Werte ohne Bestand; zählen nicht zum Depotwert, Kursziele und Vergleichswert funktionieren */
  watchHtml(rows) {
    if (!rows.length) return "";
    const st = (x) => { const lo = x.alert_low, hi = x.alert_high, px = x.last_price; return px == null ? "" : lo != null && px <= lo ? '<span class="chip">unter Untergrenze</span>' : hi != null && px >= hi ? '<span class="chip">Obergrenze erreicht</span>' : ""; };
    return `<h2>Watchlist</h2><div class="muted">Beobachtete Werte ohne Bestand: sie zählen nicht zum Depotwert. Mit „In Bestand übernehmen“ wird daraus eine normale Position; eine Kaufbuchung legst du danach wie gewohnt an.</div>` +
      table([["Name"], ["Währung"], ["Kurs", "r"], ["Vom"], ["Kursziele"], ["", "act"]], rows.sort((a, b) => a.name.localeCompare(b.name)).map((x) => [esc(x.name) + st(x), esc(x.currency || CUR),
        x.last_price == null ? "–" : numF(x.last_price, 4), x.last_price_date ? dateDe(x.last_price_date) : "–",
        esc([x.alert_low != null ? `≤ ${numF(x.alert_low, 2)}` : "", x.alert_high != null ? `≥ ${numF(x.alert_high, 2)}` : ""].filter(Boolean).join(" / ") || "–"),
        btn("Bearbeiten", "pos-edit", { id: x.id }) + btn("Kurs setzen", "price-set", { id: x.id }) + btn("In Bestand übernehmen", "watch-take", { id: x.id }) + btn("Entfernen", "watch-del", { id: x.id }, "d")]), null, { big: "watchlist" });
  }
  do_watch_new() { this.posForm(null, true); }
  async do_watch_take(id) { try { await this.call("update_position", { id, watch: false }); this.toast("Position übernommen"); } catch (e) { /* Toast kam schon */ } }
  async do_watch_del(id) { if (!ask("Von der Watchlist entfernen? Die Position wird archiviert.")) return; try { await this.call("update_position", { id, archived: true }); this.toast("Entfernt"); } catch (e) { /* Toast kam schon */ } }

  tab_depot() {
    const p = this.D.portfolio, ds = Object.entries(this.D.depots).filter(([, d]) => this._showArchived || !d.archived);
    const gv = (v) => `<span class="${cls(v)}">${eur(v)}</span>`;
    const depRows = ds.map(([id, d]) => { const t = p.by_depot[id] || {}; return [esc(d.name) + (d.archived ? '<span class="chip">archiviert</span>' : ""), esc((d.owners || []).join(" + ")), esc(d.number || "–"), eur(t.value), eur(t.unrealized), gv(t.gain_total), btn("Bearbeiten", "depot-edit", { id })]; });
    const sumOf = (arr) => { const v = arr.filter((n) => n !== null && n !== undefined); return v.length ? v.reduce((a, b) => a + b, 0) : null; };
    const depSum = { cells: ["Summe", "", "", eur(sumOf(ds.map(([id]) => (p.by_depot[id] || {}).value))), eur(sumOf(ds.map(([id]) => (p.by_depot[id] || {}).unrealized))), gv(sumOf(ds.map(([id]) => (p.by_depot[id] || {}).gain_total))), ""], cls: "sum" };
    const watchRows = p.positions.filter((x) => x.watch);
    const sortedPos = [...p.positions].filter((x) => !x.watch && !(this._hideZero && Math.abs(x.units || 0) < 1e-9))
      .sort((a, b) => this.depotName(a.depot).localeCompare(this.depotName(b.depot)) || String(a.ud).localeCompare(String(b.ud)) || a.name.localeCompare(b.name));
    // T-122: Reihenfolge der Positionen-Tabelle: Name, Stück, Kurs, Wert, G/V und Aktionen links; ISIN und Teil-Gewinne rechts (siehe ordPos)
    const ordPos = (a) => [a[0], a[1], a[2], a[4], a[5], a[6], a[7], a[11], a[12], a[3], a[8], a[9], a[10]];
    const posCells = (x) => ordPos([esc(this.depotName(x.depot)), esc(x.ud && x.ud !== "-" ? x.ud : ""), `${esc(x.name)}${x.group ? `<span class="chip">${esc(x.group)}</span>` : ""}`,
        esc(x.isin || ""), numF(x.units), x.last_price === null ? "–" : `${numF(x.last_price, 4)} <span class="muted">${x.price_live ? `live ${esc(x.price_live)}` : esc(dateDe(x.last_price_date))}</span>`,
        eur(x.value), gv(x.unrealized), x.hist_pnl ? gv(x.hist_pnl) : "", gv(x.realized), x.distributions ? eur(x.distributions) : "", gv(x.gain_total),
        btn("Kurs", "price-set", { id: x.id }) + btn("Kurse (CSV)", "price-csv", { id: x.id }) + btn("Buchung", "tx-new", { id: x.id }) + btn("Buchungen", "tx-filter", { id: x.id }) + btn("Verlauf", "pos-history", { id: x.id }) + btn("Bearbeiten", "pos-edit", { id: x.id })]);
    const grpKey = (x) => `${x.depot}|${x.ud}|${x.group}`;
    const posRows = [], seenGrp = new Set();
    for (const x of sortedPos) {
      if (!x.group) { posRows.push({ cells: posCells(x) }); continue; }
      const k = grpKey(x); if (seenGrp.has(k)) continue; seenGrp.add(k);
      const members = sortedPos.filter((m) => m.group && grpKey(m) === k), open = this._openGroups.has(k);
      posRows.push({ cls: "grp", attr: `data-act="grp-toggle" data-id="${esc(k)}" title="Klicken für Details"`,
        cells: ordPos([esc(this.depotName(x.depot)), esc(x.ud && x.ud !== "-" ? x.ud : ""), `${open ? "▾" : "▸"} ${esc(x.group)}<span class="chip">Gruppe · ${members.length} Positionen</span>`,
          "", "", "", eur(sumOf(members.map((m) => m.value))), gv(sumOf(members.map((m) => m.unrealized))),
          gv(sumOf(members.map((m) => m.hist_pnl || 0))), gv(sumOf(members.map((m) => m.realized || 0))), eur(sumOf(members.map((m) => m.distributions || 0))), gv(sumOf(members.map((m) => m.gain_total))), ""]) });
      if (open) for (const m of members) posRows.push({ cls: "sub", cells: posCells(m) });
    }
    const visGes = sumOf(sortedPos.map((m) => m.gain_total)) || 0, allGes = p.totals.gain_total || 0;
    if (sortedPos.length) posRows.push({ cls: "sum", cells: ordPos(["Summe", "", "", "", "", "", eur(sumOf(sortedPos.map((m) => m.value))), gv(sumOf(sortedPos.map((m) => m.unrealized))),
      gv(p.totals.hist_pnl || 0), gv(sumOf(sortedPos.map((m) => m.realized || 0))), eur(sumOf(sortedPos.map((m) => m.distributions || 0))), gv(allGes), ""]) });
    const hiddenNote = Math.abs(allGes - visGes) > 0.005 ? `<div class="muted">G/V historisch und G/V gesamt in der Summenzeile enthalten auch ausgeblendete oder archivierte Positionen (${eur(allGes - visGes)}).</div>` : "";
    let txs = Object.entries(this.D.transactions).filter(([, t]) => !this._posFilter || t.position === this._posFilter).sort((a, b) => b[1].date.localeCompare(a[1].date));
    const more = txs.length > 60 && !this._allTx; if (more) txs = txs.slice(0, 60);
    const txRows = txs.map(([id, t]) => [dateDe(t.date), esc(this.posLabel(t.position)), SIDES[t.side] || t.side, numF(t.units), numF(t.price, 4), eur(t.fees || 0), t.tax != null ? eur(t.tax) : "", esc(t.status),
      btn("Korrigieren", "tx-edit", { id }) + btn("Löschen", "tx-del", { id }, "d"), esc(t.note || "")]);
    const planRows = Object.entries(this.D.plans).filter(([, pl]) => this._showArchived || !pl.archived).map(([id, pl]) => [KINDS[pl.kind] || pl.kind, esc(this.posLabel(pl.position)) + (pl.to_position ? " → " + esc(this.posLabel(pl.to_position)) : ""),
      esc(Object.entries(pl.size).map(([k, v]) => `${v}${k === "percent" ? " %" : k === "amount" ? ` ${SYM}` : " Stk"}`).join("")),
      esc(pl.date ? "einmalig " + dateDe(pl.date) : `${rhythmText(pl.rhythm)}, Tag ${pl.day || 1}, ab ${dateDe(pl.start)}${pl.end ? " bis " + dateDe(pl.end) : ""}`), esc(MODES[pl.price_mode || "close_same_day"]) + (pl.archived ? '<span class="chip">archiviert</span>' : ""),
      btn("Bearbeiten", "plan-edit", { id }) + btn(pl.archived ? "Aktivieren" : "Archivieren", "plan-arch", { id }, pl.archived ? "" : "d")]);
    return `<div class="bar">${btn("+ Neue Position", "pos-new", {}, "p")}${btn("+ Zur Watchlist", "watch-new")}${btn("+ Neue Buchung", "tx-new")}${btn("+ Neues Depot", "depot-new")}${btn("Sparpläne erkennen", "plans-find")}${btn("Wertpapierabrechnung importieren …", "depot-upload")}${btn("Renditen", "returns")}${btn("Jahresentwicklung", "depot-years")}${btn("Aufteilung & Kursalarme", "alloc-open")}${btn("+ Neuer Plan", "plan-new")}
      <label><input type="checkbox" data-act="archived" ${this._showArchived ? "checked" : ""}> Archivierte zeigen</label>
      <label><input type="checkbox" data-act="hide-zero" ${this._hideZero ? "checked" : ""}> Positionen mit 0 Stück ausblenden</label>
      <label>Gewinnrechnung ab <input type="date" data-act="pnl-start" value="${esc(this.D.pnl_start || "")}"></label>
      <span class="muted">Bestand zu diesem Tag = Einstand (neutral); davor zählt nichts. Änderung rechnet alles neu.</span></div>
      <h2>Depots</h2>${table([["Depot"], ["Inhaber"], ["Nummer"], ["Wert", "r"], ["G/V offen", "r"], ["G/V gesamt", "r"], ["", "act"]], depRows.length ? [...depRows, depSum] : depRows, null, { big: "depots" })}
      <h2>Positionen</h2>${table([["Depot", "cut"], ["UD"], ["Name", "cut cutw"], ["Stück", "r"], ["Kurs", "r"], ["Wert", "r"], ["G/V offen", "r"], ["G/V gesamt", "r"], ["", "act actw"], ["ISIN"], ["G/V historisch", "r"], ["G/V realisiert", "r"], ["Erträge", "r"]], posRows, null, { big: "positions" })}${hiddenNote}
      <div class="muted">G/V gesamt = G/V historisch + G/V realisiert (verkauft) + G/V offen (nicht verkauft, zum letzten Kurs). „Erträge“ sind erfasste Ausschüttungen (netto) und stehen zusätzlich, sie sind in G/V gesamt nicht enthalten; Details und Gesamtertrag im Verlauf der Position.</div>
      ${this.watchHtml(watchRows)}
      <h2>Buchungen ${this._posFilter ? `<span class="chip">${esc(this.posLabel(this._posFilter))}</span> ${btn("Filter aufheben", "tx-filter", { id: "" })}` : ""}</h2>
      ${table([["Datum"], ["Position", "cut cutw"], ["Art"], ["Stück", "r"], ["Kurs", "r"], ["Gebühr", "r"], ["Steuer", "r"], ["Status"], ["", "act"], ["Notiz", "cut"]], txRows, null, { big: "transactions" })}
      ${more ? btn("Alle Buchungen zeigen", "tx-all") : ""}
      <h2>Pläne (Sparpläne, Umschichtungen)</h2>${table([["Art"], ["Position"], ["Menge"], ["Termin"], ["Kurs"], ["", "act"]], planRows, null, { big: "plans" })}`;
  }

  tab_bookings() {
    const f = this._bfilter || "all", month = this._month;
    const accs = Object.entries(this.D.accounts).filter(([aid, a]) => !a.archived || Object.values(this.D.bookings).some((b) => b.own_account === aid));
    if (this._bacc === undefined) this._bacc = this.D.default_account || "";  // Vorbelegung: Standardkonto aus den Einstellungen, sonst alle Konten
    if (this._bacc && this._bacc !== "-" && !this.D.accounts[this._bacc]) this._bacc = "";
    const bacc = this._bacc;
    const ov = bacc ? (this.D.booking_overview_accounts || {})[bacc] || this.D.booking_overview_accounts?.["-"] || this.D.booking_overview : this.D.booking_overview;
    const showAcc = !bacc && accs.length > 0;
    const cats = Object.entries(this.D.categories).filter(([, c]) => !c.archived).sort((a, b) => a[1].name.localeCompare(b[1].name));
    const catName = (id) => this.D.categories[id]?.name || "ohne Kategorie";
    const opts = (sel) => `<option value="">– keine –</option>` + cats.map(([id, c]) => `<option value="${id}" ${id === sel ? "selected" : ""}>${esc(c.name)}</option>`).join("") + `<option value="${NEW_CAT}">${NEW_CAT_LABEL}</option>`;
    const open = (b) => !(b.splits && b.splits.length) && (!b.category || (!b.locked && b.rule === "keine Regel"));
    const filters = {
      all: ["Alle", () => true], open: ["Offen (ohne Zuordnung)", open],
      variable: ["Laufende Ausgaben", (b) => !b.item && b.kind !== "transfer" && b.amount < 0], fixed: ["Fixposten", (b) => !!b.item],
      transfer: ["Umbuchungen", (b) => b.kind === "transfer"], income: ["Einnahmen", (b) => b.amount > 0 && b.kind !== "transfer"],
      manual: ["Manuell erfasst", (b) => b.source === "manual"],
    };
    const bs = this._bsort || { key: "date", dir: "desc" };
    const catOf = (b) => (b.item ? this.D.items[b.item]?.name : b.splits?.length ? "aufgeteilt" : this.D.categories[b.category]?.name) || "";
    const splitTip = (b) => (b.splits || []).map((p) => `${this.D.categories[p.category]?.name || "?"} ${eur(p.amount)}${p.note ? ` (${p.note})` : ""}${p.contract ? ` [${p.contract}]` : ""}`).join("; ");
    // T-142: erkannte Vertragsnummern und Sammelabbuchung (Hinweis und Knopf, nur bei nicht aufgeteilten Umsätzen)
    const contractChip = (b) => (b.contracts?.length ? `<span class="chip" title="Vertragsnummer">Vertrag: ${esc(b.contracts.slice(0, 2).join(", "))}${b.contracts.length > 2 ? ` +${b.contracts.length - 2}` : ""}</span>` : "");
    const collChip = (b, id) => (!b.collective || b.splits?.length || b.kind === "transfer" ? ""
      : b.collective.ok ? `<span class="chip" title="Im Verwendungszweck stehen mehrere Verträge mit Beträgen, deren Summe genau dem Umsatz entspricht">Sammelabbuchung: ${b.collective.n} Verträge</span>` + btn("Sammelabbuchung aufteilen", "booking-collective", { id })
      : '<span class="chip" title="Im Verwendungszweck stehen mehrere Verträge, aber die Summe der Beträge passt nicht zum Umsatz. Der Umsatz bleibt unverändert.">Nicht aufgeteilt: Summe passt nicht</span>');
    const sortVal = {
      date: (b) => b.date, acc: (b) => this.D.accounts[b.own_account]?.name || "", who: (b) => b.counterparty || "", purpose: (b) => b.purpose || "", amount: (b) => b.amount,
      cat: catOf, src: (b) => (b.source === "manual" ? "manuell" : "Bank") + (open(b) ? " offen" : ""),
    }[bs.key];
    const cmp = (x, y) => (typeof x === "number" ? x - y : String(x).localeCompare(String(y), "de", { sensitivity: "base", numeric: true }));
    // T-142: Suche nach Gegenseite, Zweck, Notiz und Vertragsnummer (bei Nummern zählen nur Buchstaben und Ziffern, ab 4 Zeichen)
    const qn = (this._bq || "").trim().toLowerCase(), qc = qn.replace(/[^a-z0-9]/g, "");
    const matchQ = (b) => !qn || [b.counterparty, b.purpose, b.note, ...(b.contracts || [])].some((x) => String(x || "").toLowerCase().includes(qn))
      || (qc.length >= 4 && (b.contracts || []).some((x) => String(x).toLowerCase().replace(/[^a-z0-9]/g, "").includes(qc)));
    const rows = Object.entries(this.D.bookings).filter(([, b]) => b.date.slice(0, 7) === month && filters[f][1](b) && matchQ(b) && (!bacc || (bacc === "-" ? !b.own_account : b.own_account === bacc)))
      .sort((a, b) => (bs.dir === "asc" ? 1 : -1) * cmp(sortVal(a[1]), sortVal(b[1])) || b[1].date.localeCompare(a[1].date));
    const accName = (id) => this.D.accounts[id]?.name || "Konto";
    const accCell = (b) => (b.own_account ? esc(this.D.accounts[b.own_account]?.name || "Konto") + (this.D.accounts[b.own_account]?.archived ? ' <span class="chip">archiviert</span>' : "") : '<span class="muted" style="padding:0">ohne Konto</span>');
    // T-122: Reihenfolge nach Wichtigkeit: Datum, Konto, Gegenseite, Betrag, Kategorie, Aktionen; Verwendungszweck (gekürzt, Tooltip) direkt hinter der Gegenseite (T-161), Herkunft rechts
    const table_rows = rows.map(([id, b]) => [dateDe(b.date), ...(showAcc ? [accCell(b)] : []),
      `${esc(b.counterparty || "")}${b.note ? `<div class="muted" style="padding:0">${esc(b.note)}</div>` : ""}`,
      `<span class="muted" style="padding:0">${esc(b.purpose || "")}</span>`,
      `<span class="${cls(b.amount)}">${eur(b.amount)}</span>`,
      b.item ? `${esc(this.D.items[b.item]?.name || "Posten")}<span class="chip">Fixposten</span>`
        : b.splits?.length ? `<span title="${esc(splitTip(b))}">aufgeteilt (${b.splits.length})</span>`
        : `<select data-act="bcat" data-id="${id}" data-prev="${esc(b.category || "")}">${opts(b.category)}</select>`,
      (b.counterparty && !b.splits?.length ? btn("Regel", "booking-rule", { id }) : "") + (!b.item && b.kind !== "transfer" ? btn(b.splits?.length ? "Aufteilung" : "Aufteilen", "booking-split", { id }) : "") + (b.kind !== "transfer" && (b.amount < 0 || b.splits?.length) ? btn(b.tax_eff ? "Steuer ✓" : "Steuer", "booking-tax", { id }) : "") + btn("Bearbeiten", "booking-edit", { id }) + btn("Löschen", "booking-del", { id }, "d"),
      (b.source === "manual" ? '<span class="chip">manuell</span>' : '<span class="chip">Bank</span>')
        + (b.kind === "transfer" ? `<span class="chip">Umbuchung → ${esc(accName(b.account))}${b.posted ? " ✓" : ""}</span>` : "") + (open(b) ? '<span class="chip">offen</span>' : "") + (b.splits?.length ? '<span class="chip" title="Auf mehrere Kategorien aufgeteilt">aufgeteilt</span>' : this.ruleChip(b) + btn("Warum?", "booking-why", { id })) + (b.tax_eff ? `<span class="chip" title="Steuerart im Steuerjahr">Steuer: ${esc(this.taxTypeName(b.tax_eff.type))}${b.tax_eff.share < 100 ? ` ${numF(b.tax_eff.share, 2)} %` : ""}</span>` : "") + (b.amazon ? `<span class="chip" title="${esc((b.amazon.parts || []).map((p) => p.title).join("\n"))}">${TL(b.amazon.sure ? "Amazon: {a} Artikel" : "Amazon (unsicher): {a} Artikel", { a: (b.amazon.parts || []).length })}</span>` : "") + contractChip(b) + collChip(b, id),]);
    const card = (k, v) => `<div class="card"><div class="k">${esc(k)}</div><div class="v">${v}</div></div>`;
    const catRows = Object.entries(ov.by_category).sort((a, b) => b[1].sum - a[1].sum).map(([id, c]) => [esc(id === "-" ? "ohne Kategorie" : catName(id)), String(c.count), eur(c.sum)]);
    const incRows = Object.entries(ov.income_by_source || {}).sort((a, b) => b[1].sum - a[1].sum).map(([k, c]) => {
      const [kind, id] = [k.slice(0, k.indexOf(":")), k.slice(k.indexOf(":") + 1)];
      return [esc(kind === "item" ? (this.D.items[id]?.name || "Posten") : (id === "-" ? "ohne Kategorie" : catName(id))), kind === "item" ? '<span class="chip">Fixposten</span>' : "", String(c.count), eur(c.sum)];
    });
    const dflt = month === ymNow() ? todayIso() : month + "-01";
    return `<div class="bar">${this.pager()}<label>Monat <input type="month" data-act="month" value="${esc(month)}"></label>${btn("Jahresanalyse", "year-open")}${btn("Offene Umsätze", "open-list")}
      ${accs.length ? `<label>Konto <select data-act="bacc"><option value="" ${bacc === "" ? "selected" : ""}>Alle Konten</option>${accs.map(([aid, a]) => `<option value="${esc(aid)}" ${bacc === aid ? "selected" : ""}>${esc(a.name)}</option>`).join("")}<option value="-" ${bacc === "-" ? "selected" : ""}>ohne Konto</option></select></label>${btn("Konto zuordnen …", "bacc-assign")}` : ""}
      <label>Suche <input type="search" data-act="bq" value="${esc(this._bq || "")}" placeholder="Gegenseite, Zweck, Vertragsnummer"></label>
      <label>Anzeige <select data-act="bfilter">${Object.entries(filters).map(([k, v]) => `<option value="${k}" ${k === f ? "selected" : ""}>${esc(v[0])}</option>`).join("")}</select></label>
      <span class="muted">${ov.count} Umsätze im Monat${bacc ? " (Auswahl Konto)" : ""}</span></div>
      <h2>Einnahmen</h2>
      <div class="cards">${card("Feste Einnahmen (Gehalt, Rente …)", `<span class="pos">${eur(ov.fixed_income)}</span>`)}${card("Sonstige Einnahmen", `<span class="pos">${eur(ov.other_income)}</span>`)}${card("Einnahmen gesamt", `<span class="pos">${eur(ov.income_total)}</span>`)}</div>
      <h2>Ausgaben</h2>
      <div class="cards">${card("Laufende Ausgaben", eur(ov.variable_expense))}${card("Fixposten (Bank)", eur(ov.fixed_expense))}${card("Ausgaben gesamt", eur(ov.expense_total))}</div>
      <h2>Saldo und Umbuchungen</h2>
      <div class="cards">${card("Saldo (Einnahmen − Ausgaben)", `<span class="${cls(ov.balance)}">${eur(ov.balance)}</span>`)}${card("Umbuchungen (abgehend)", eur(ov.transfers_out))}${card("Umbuchungen (eingehend)", eur(ov.transfers_in))}${card("Saldo nach Umbuchungen", `<span class="${cls(ov.balance_after_transfers)}">${eur(ov.balance_after_transfers)}</span>`)}${card("Offen", String(ov.unassigned))}</div>
      <div class="muted">Einnahmen und Ausgaben ohne Umbuchungen zwischen eigenen Konten. „Saldo nach Umbuchungen“ ist die Veränderung des Kontos, auf dem die Umsätze stehen.</div>
      <h2>Ausgabe oder Einnahme erfassen</h2>
      <div class="bar card" style="padding:10px"><input id="q_desc" placeholder="Beschreibung, z. B. Einkaufen Edeka" style="min-width:240px">
        <input id="q_amount" type="number" step="0.01" placeholder="Betrag" style="width:110px"><input id="q_date" type="date" value="${dflt}">
        <select id="q_cat" data-prev="">${opts("")}</select><select id="q_item" title="${esc("Fixposten, z. B. Gehalt oder Rente: der Umsatz zählt dann als feste Einnahme bzw. Fixposten")}">${this.itemOptionsAll().map(([id, n], _i, all) => `<option value="${esc(id)}">${esc(id ? n : all.length > 1 ? "– kein Fixposten –" : "– kein Fixposten (zuerst im Reiter Posten anlegen) –")}</option>`).join("")}</select>
        <select id="q_dir"><option value="expense">Ausgabe</option><option value="income">Einnahme</option></select>
        ${btn("Hinzufügen", "booking-quick", {}, "p")}</div>
      <h2>Einnahmen nach Quelle</h2>${table([["Quelle"], [""], ["Anzahl", "r"], ["Summe", "r"]], incRows, null, { big: "income_src" })}
      <h2>Laufende Ausgaben und Einnahmen nach Kategorie</h2>${table([["Kategorie"], ["Anzahl", "r"], ["Summe", "r"]], catRows, null, { big: "by_cat" })}
      <h2>Umsätze${bacc ? ` – ${esc(bacc === "-" ? "ohne Konto" : this.D.accounts[bacc]?.name || "")}` : ""}</h2>${table([["Datum", "", "date"], ...(showAcc ? [["Konto", "cut", "acc"]] : []), ["Gegenseite / Beschreibung", "cut", "who"], ["Verwendungszweck", "cut cutw", "purpose"], ["Betrag", "r", "amount"], ["Kategorie / Posten", "", "cat"], ["", "act actw"], ["Herkunft", "", "src"]], table_rows, { act: "bsort", key: bs.key, dir: bs.dir }, { big: "bookings" })}`;
  }

  tab_accounts() {
    const sm = this.D.account_summary, rows = sm.accounts.filter((a) => this._showArchived || !this.D.accounts[a.id]?.archived).map((a) => {
      const raw = this.D.accounts[a.id] || {};
      const ordAcc = (c) => [c[0], c[5], c[6], c[7], c[9], c[3], c[1], c[2], c[4], c[8]];  // T-122: Stand und Aktionen links, Bank/Inhaber/Nummer/Verlauf rechts
      return ordAcc([esc(a.name), esc(a.bank || ""), esc(raw.owner || ""), esc(a.kind || "") + (a.liability ? '<span class="chip">Verbindlichkeit</span>' : "") + (a.interest ? `<span class="chip">Zins ${numF(a.interest, 2)} %</span>` : "") + (a.rate ? `<span class="chip" title="Automatische Sparrate zum Monatswechsel${a.cap ? ", bis zum Höchstsaldo" : ""}">Rate ${eur(a.rate)}${a.cap ? ` bis ${eur(a.cap)}` : ""}</span>` : ""), esc(raw.number || ""), a.liability ? `<span class="bad">−${eur(a.balance)}</span>` : eur(a.balance), esc(dateDe(a.balance_date)),
        a.change === null ? "" : `<span class="${cls(a.change)}">${eur(a.change)}</span>`, spark(a.history),
        btn("Neuer Stand", "bal-new", { id: a.id }, "p") + btn("Verlauf", "bal-hist", { id: a.id }) + btn("Bearbeiten", "acc-edit", { id: a.id }) + btn("Archivieren", "acc-arch", { id: a.id }, "d")]);
    });
    return `<div class="bar">${btn("+ Neues Konto", "acc-new", {}, "p")}<label><input type="checkbox" data-act="archived" ${this._showArchived ? "checked" : ""}> Archivierte zeigen</label>
      <b style="margin-left:auto">Summe: ${eur(sm.total)}</b></div>
      <div class="muted">Vermögen ${eur(sm.assets || 0)} − Verbindlichkeiten ${eur(sm.liabilities || 0)} = ${eur(sm.total)}. Nach Art: ${(sm.by_kind || []).map((k) => `${esc(k.kind)} ${eur(k.sum)}`).join(" · ") || "–"}</div>
      ${table([["Konto", "cut"], ["Stand", "r"], ["Stand vom"], ["Änderung", "r"], ["", "act actw"], ["Art", "w"], ["Bank", "cut"], ["Inhaber", "cut"], ["Nummer"], ["Verlauf"]], rows, null, { big: "accounts" })}`;
  }

  /* ---------- Bankabruf über das Add-on (T-269): nur sichtbar, wenn dessen Dienst vorhanden ist ---------- */
  bankFetchSection() {
    if (!this._hass?.services?.finanzcheck_fints?.fetch || this._hass.user?.is_admin === false) return "";
    const button = this._fetching ? `<button class="b p" disabled>${esc("Abruf läuft …")}</button>` : btn("Umsätze jetzt abrufen", "bank-fetch", {}, "p");
    return `<h2>Vom Bankkonto abrufen</h2><div class="bar">${button}
      <span class="muted">Holt Umsätze und Salden über das FinTS-Add-on und importiert sie direkt. Fragt die Bank nach einer Freigabe, bestätige sie in der Banking-App. Rückgängig geht im Importprotokoll.</span></div>`;
  }
  async do_bank_fetch() {
    if (this._fetching) return;
    let entries = [];
    try { entries = (await this._hass.callWS({ type: "config_entries/get", domain: "finanzcheck_fints" })).filter((e) => e.state === "loaded"); } catch (e) { entries = []; }
    if (entries.length < 2) return this.bankFetch();
    this.openForm({ title: "Bankzugang wählen", submit: "Abrufen", fields: [{ n: "entry", l: "Bankzugang", t: "select", o: entries.map((e) => [e.entry_id, e.title]) }],
      onSubmit: (v) => { this.bankFetch(v.entry); } });
  }
  async bankFetch(entryId) {
    this._fetching = true; this.render();
    try {
      const r = await this._hass.callWS({ type: "call_service", domain: "finanzcheck_fints", service: "fetch",
        service_data: { dry_run: false, ...(entryId ? { entry_id: entryId } : {}),
          ...(this._hass.services.finanzcheck_fints.fetch.fields?.notify ? { notify: false } : {}) }, return_response: true });  // Ergebnis zeigt das Fenster; Add-on ab 0.1.2
      this._fetching = false; await this.load();
      this.showInfo("Bankabruf", this.bankResult((r && r.response) || {}));
    } catch (e) {
      this._fetching = false; this.render();
      this.showInfo("Bankabruf fehlgeschlagen", `<p>${NT_ON}${esc(e.message || "Fehlgeschlagen")}${NT_OFF}</p>`);
    }
  }
  bankResult(r) {
    const lines = [TL("Neue Umsätze: {a}", { a: r.neu || 0 }), TL("Bereits vorhanden: {a}", { a: r.duplikate || 0 })];
    if (r.moegliche?.length) lines.push(TL("Mögliche Doppelte, bitte prüfen: {a}", { a: r.moegliche.length }));
    if (r.vorgemerkt_uebersprungen) lines.push(TL("Vorgemerkt, noch nicht übernommen: {a}", { a: r.vorgemerkt_uebersprungen }));
    const full = r.unbekannte_konten_iban || [];
    if (r.unbekannte_konten?.length) lines.push(TL("Konten ohne passende Kontonummer in FinanzCheck: {a}", { a: full.length ? full.length : r.unbekannte_konten.join(", ") }));
    if (r.nicht_geliefert?.length) lines.push(TL("Von der Bank nicht geliefert: {a}", { a: r.nicht_geliefert.join(", ") }));
    const possible = (r.moegliche || []).map((x) => `<li>${NT_ON}${esc(x.date)} · ${esc(x.amount)} · ${esc(x.text)}${NT_OFF}</li>`).join("");
    const missing = full.length ? `<p>${esc("Diese IBAN beim passenden Konto als Kontonummer eintragen:")}</p><ul>${full.map((i) => `<li>${NT_ON}<code>${esc(i.replace(/(.{4})/g, "$1 ").trim())}</code>${NT_OFF}</li>`).join("")}</ul>` : "";
    return `<ul>${lines.map((l) => `<li>${NT_ON}${esc(l)}${NT_OFF}</li>`).join("")}</ul>${missing}${possible ? `<ul>${possible}</ul>` : ""}`;
  }
  tab_import() {
    const noPrice = this.D.portfolio.positions.filter((x) => x.units > 0 && x.last_price === null).map((x) => esc(x.name));
    return `${this.bankFetchSection()}<h2>Kontoauszug importieren</h2><div class="bar">${btn("Kontoauszug oder Umsatz-Export hochladen (PDF, CSV, CAMT oder MT940)", "upload-pdf", {}, "p")}${btn("Import der hochgeladenen Datei: Probelauf", "bimport-dry")}${btn("Mögliche Umbuchungen finden", "trf-find")}
      <span class="muted">CSV (jede Bank, empfohlen): Spalten werden erkannt und lassen sich zuordnen. PDF nur für bekannte Layouts (VR-Banken, Sparkasse mit Spalten Soll/Haben), streng geprüft: die Salden müssen aufgehen. PDF-Auszüge sind von Bank zu Bank und von Filiale zu Filiale verschieden aufgebaut; wird deines nicht erkannt, nutze CSV oder wandle das PDF mit einem Konverter in CSV um. Danach folgt gleich der Probelauf.</span></div>
      <h2>Amazon-Bestellungen zuordnen</h2><div class="bar">${btn("Amazon-Datei(en) wählen …", "amazon-files", {}, "p")}${btn("Text der Bestellseite einfügen …", "amazon-paste")}${btn("Bestellungen neu zuordnen", "amazon-rematch")}${btn("Warengruppen zuordnen …", "amazon-groups")}${btn("Regeln vorschlagen …", "amazon-learn")}${btn("Amazon-Daten entfernen", "amazon-clear")}
      <span class="muted">Ordnet Umsätze von Amazon (mit Bestellnummer im Buchungstext) den bestellten Artikeln zu. Zwei Wege: (1) Amazon-Datenexport („Meine Daten anfordern“, Kategorie Bestellungen): die Dateien „Order History.csv“ und optional „Refund Details.csv“ wählen; sie enthalten Preise je Artikel, deshalb kann ein Umsatz genau auf Artikel und Kategorien aufgeteilt werden. (2) Schnell: im Browser die Seite „Ihre Bestellungen“ öffnen, alles markieren (Strg+A), kopieren (Strg+C) und hier einfügen; dort stehen keine Einzelpreise. Danach legst du im Reiter Regeln Regeln mit „Suchen in: Amazon-Artikel“ an (z. B. „batterie|akku“ → Haushalt). Passen die Artikel eines Umsatzes zu mehreren Kategorien, wird er (nur mit Preisen aus dem Export) automatisch aufgeteilt. Von Hand gesetzte Kategorien und eigene Aufteilungen bleiben unverändert. Es werden keine Zugangsdaten zu Amazon gebraucht; die Dateien holst du selbst.</span></div>
      <div class="muted">Damit du nicht jeden Artikel einzeln regeln musst: „Warengruppen zuordnen …“ ordnet ganze Amazon-Warengruppen (z. B. Küche) einer Kategorie zu (nur mit dem Datenexport). „Regeln vorschlagen …“ lernt Artikelregeln aus deinen bisherigen Zuordnungen.</div>
      <h2>Wertpapierabrechnung importieren</h2><div class="bar">${btn("Wertpapierabrechnung (PDF) hochladen", "depot-upload", {}, "p")}
      <span class="muted">Liest Wertpapierabrechnungen (PDF, mehrere Dateien möglich) im Layout eines Fondsanbieters: Käufe, Wiederanlagen, Verkäufe und Umschichtungen je Unterdepot. Ist das Layout unbekannt (anderer Anbieter, Quartalsauszug) oder geht der Bestand der Abrechnung nicht auf, wird die Datei gemeldet und nichts importiert. Danach folgt der Probelauf mit dem Abgleich „Bestand am …“; importiert wird erst nach deiner Bestätigung. Das Depot mit der Depotnummer der Abrechnung muss im Reiter Depot angelegt sein. Mit „Rückgängig“ im Importprotokoll wird alles wieder entfernt. Dieselbe Funktion erreichst du im Reiter Depot über „Wertpapierabrechnung importieren …“.</span></div>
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
    if (!this._rulesInfo && !this._rulesInfoBusy) this.rulesInfoLoad();
    const info = this._rulesInfo || {};
    const flag = (id) => {  // T-125: Regeln, die nie greifen können, und Regeln ohne Treffer kennzeichnen
      const o = info[id]; if (!o) return "";
      const by = this.ruleWho(o.by);
      if (o.status === "never") return `<div><span class="chip warnchip" title="Alles, was zu dieser Regel passt, wird schon von einer früheren Regel oder einem Fixposten zugeordnet. Schiebe die Regel mit „Hoch“ nach oben oder ändere den Suchtext.">greift nie</span>${NT_ON}<span class="muted" style="padding:0"> ${esc(TL("verdeckt von {a}", { a: by }))}</span>${NT_OFF}</div>`;
      if (o.status === "nohit") return '<div><span class="chip" title="Zurzeit passt kein vorhandener Umsatz zu dieser Regel; für künftige Importe gilt sie weiter.">kein Treffer</span></div>';
      return "";
    };
    const ruleRows = activeRules.map(([id, r], i) => ({ attr: `data-rule="${esc(id)}"`, cls: this._hiRule === id ? "hi" : "", cells: [String(i + 1), ruleSentenceHtml(r, r.category ? this.catName(r.category) : "", r.item ? (this.D.items[r.item]?.name || "") : "") + flag(id), `<b>${esc(ruleDirLabel(r.sign))}</b>`, esc(r.pattern) + (r.fallback ? '<span class="chip">erst nach Fixposten</span>' : ""), esc(ruleScopeLabel(r.pattern_in)),
      r.and_pattern ? esc(r.and_pattern) + ruleScopeChip(r.and_in) : "", r.not_pattern ? esc(r.not_pattern) + ruleScopeChip(r.not_in) : "",
      esc(r.category ? this.catName(r.category) : ""), esc(r.item ? (this.D.items[r.item]?.name || "") : ""),
      (i > 0 ? btn("▲ Hoch", "rule-up", { id }) : "") + (i < activeRules.length - 1 ? btn("▼ Runter", "rule-down", { id }) : "") + btn("Bearbeiten", "rule-edit", { id }) + btn("Löschen", "rule-del", { id }, "d")] }));
    return `<h2>Regeln</h2><div class="bar">${btn("Neue Regel", "rule-new", {}, "p")}${btn("Regeln neu anwenden", "rules-apply")}${btn("Vorschläge aus Zuordnungen", "learn-open")}
      <label style="margin-left:12px"><input type="checkbox" data-act="default-rules" ${this.D.default_rules !== false ? "checked" : ""}> Standardregeln für deutsche Händler verwenden</label>
      <label style="margin-left:12px">Standardkonto für Umsätze <select data-act="default-account"><option value="">Alle Konten</option>${Object.entries(this.D.accounts).filter(([, a]) => !a.archived).map(([aid, a]) => `<option value="${esc(aid)}" ${this.D.default_account === aid ? "selected" : ""}>${esc(a.name)}</option>`).join("")}</select></label></div>
      ${table([["Nr.", "r"], ["In Worten", "w ws"], ["Richtung"], ["Wenn der Text enthält", "cut cutw"], ["Suchen in", "cut"], ["UND enthält", "cut"], ["Enthält nicht", "cut"], ["Kategorie", "cut"], ["Posten", "cut"], ["", "act actw"]], ruleRows, null, { big: "rules" })}
      <div class="muted">Mehrere Begriffe trennst du mit | (oder). „UND enthält“ muss zusätzlich vorkommen, „Enthält nicht“ darf nicht vorkommen; „Suchen in“ legt fest, wo gesucht wird. So wird ein Umsatz zugeordnet: Erst gilt die erste passende Regel in dieser Liste (mit „Hoch“ und „Runter“ änderst du die Reihenfolge; neue Regeln stehen ganz unten), passt keine, folgen deine Fixposten, dann Regeln mit „erst nach Fixposten“, zuletzt die Standardregeln. Von Hand gesetzte Kategorien werden nie überschrieben. Regeln mit „greift nie“ werden von einer früheren Regel oder einem Fixposten verdeckt. Warum ein Umsatz so zugeordnet ist, zeigt „Warum?“ in der Spalte „Herkunft“ im Reiter Umsätze.</div>
      ${this.csvProfilesHtml()}
      <h2>Online-Kursabfrage</h2><div class="bar"><label><input type="checkbox" data-act="online-prices" ${this.D.online_prices ? "checked" : ""}> Online-Kursabfrage verwenden (Yahoo, OpenFIGI, optional Alpha Vantage)</label>
      <span class="muted">Ausgeschaltet geht nichts ins Internet; Kurse dann von Hand oder per CSV eintragen. Was gesendet wird: „docs/DATENSCHUTZ.md“ im Repository.</span></div>
      <h2>Einrichtung</h2><div class="bar">${btn("Geführte Einrichtung", "wizard", {}, "p")}${btn("Starterpaket (Kategorien) anlegen", "starter-pack")}${this.D.onboarding?.demo ? btn("Demo-Daten entfernen", "demo-off", {}, "d") : btn("Demo-Daten laden", "demo-on")}${this.D.onboarding?.dismissed ? btn("Checkliste „Erste Schritte“ einblenden", "onb-show") : ""}
      <span class="muted">Das Starterpaket legt fehlende Kategorien an und ändert vorhandene nicht. Demo-Daten gehen nur in einer leeren Installation.</span></div>
      <h2>Daten exportieren</h2><div class="bar">${btn("Alle Daten exportieren (ZIP)", "export")}${btn("Verschlüsselt exportieren (.fcbak)", "export-enc")}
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
    const LOG_SHOWN = 3, hidden = Math.max(0, log.length - LOG_SHOWN);
    const rows = (this._logAll ? log : log.slice(0, LOG_SHOWN)).map((e) => {
      const s = e.stats || {};
      return [when(e.time), (e.kind === "depot" ? '<span class="chip">Depot</span> ' : "") + this.importFilesShort(e), String(e.added), String(s.duplikate || 0), String(e.balances || 0),
        e.undone ? `<span class="muted">rückgängig ${esc(when(e.undone))}</span>` : `${btn("Details", "import-log-view", { id: e.id })} ${btn("Rückgängig …", "import-undo", { id: e.id }, "d")}`, String(s.geloescht_uebersprungen || 0), String(s.manuell_zugeordnet || 0)];
    });
    return `<h2>Importprotokoll</h2>${log.length ? table([["Zeit"], ["Datei(en)", "cut cutw"], ["Neu", "r"], ["Dubletten", "r"], ["Stände", "r"], ["", "act"], ["Gelöscht übersprungen", "r"], ["Manuell zugeordnet", "r"]], rows, null, { big: "import_log" }) : '<div class="muted">Noch kein Import protokolliert.</div>'}
      ${hidden ? `<div class="bar">${this._logAll ? btn("Weniger anzeigen", "log-less") : btn(`Ältere anzeigen (${hidden})`, "log-more")}</div>` : ""}
      <div class="bar"><span class="muted">Gelöschte Bank-Umsätze, die beim Import nicht wieder angelegt werden: ${gone}.</span>${gone ? btn("Gelöschte Umsätze vergessen", "forget-deleted") : ""}</div>`;
  }
  do_log_more() { this._logAll = true; this.render(); }
  do_log_less() { this._logAll = false; this.render(); }
  csvProfilesHtml() {
    const list = this.D.csv_profiles || [];
    const rows = list.map((p) => [esc(p.name || "(ohne Name)"), esc((p.columns || []).slice(0, 6).join(" · ") + ((p.columns || []).length > 6 ? " …" : "")),
      p.used ? esc(dateDe(p.used)) : "", btn("Umbenennen", "csvprof-rename", { id: p.id }) + btn("Löschen", "csvprof-del", { id: p.id }, "d")]);
    return `<h2>CSV-Profile</h2>${list.length ? table([["Name"], ["Spalten", "cut cutw"], ["Zuletzt genutzt"], ["", "act"]], rows) : '<div class="muted">Noch keine CSV-Zuordnung gemerkt.</div>'}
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
    if (x.layout === "depot") return "PDF (Wertpapierabrechnung)";
    const l = { vr: "VR-Bank", sparkasse: "Sparkasse", umsatzliste: "Umsatzliste" }[x.layout];
    if (x.format === "camt053") return "CAMT";
    if (x.format === "mt940") return "MT940";
    return x.format === "csv" ? "CSV" : x.format === "pdf" ? (l ? `PDF (${l})` : "PDF") : "—";
  }
  do_import_log_view(id) {
    const e = (this.D.import_log || []).find((x) => x.id === id);
    if (!e) return;
    const s = e.stats || {};
    if (e.kind === "depot") {
      this.showInfo("Importprotokoll", `<div class="muted">${esc(dateDe(String(e.time).slice(0, 10)))} ${esc(String(e.time).slice(11, 16))} · Wertpapierabrechnung</div>
        ${table([["Ergebnis"], ["Anzahl", "r"]], [["Neu importiert (Buchungen)", String(e.added)], ["davon Wiederanlagen", String(s.wiederanlagen || 0)], ["davon Verkäufe", String(s.verkaeufe || 0)], ["Neue Positionen", String(s.positionen_neu || 0)],
          ["Schon vorhanden (übersprungen)", String(s.vorhanden || 0)], ["Doppelt in den Dateien", String(s.doppelt || 0)]])}
        ${(e.files || []).length ? `<h3>Dateien</h3>${table([["Datei"], ["Format"], ["Buchungen", "r"]], e.files.map((x) => [esc(x.name), esc(this.importFormatLabel(x)), x.anzahl == null ? "" : String(x.anzahl)]))}` : ""}`);
      return;
    }
    const sk = (e.skipped || []).map((x) => [dateDe(x.date), eur(x.amount), esc(x.text || ""), esc(x.reason)]);
    this.showInfo("Importprotokoll", `<div class="muted">${esc(dateDe(String(e.time).slice(0, 10)))} ${esc(String(e.time).slice(11, 16))}</div>
      ${table([["Ergebnis"], ["Anzahl", "r"]], [["Neu importiert", String(e.added)], ["Dubletten (schon vorhanden)", String(s.duplikate || 0)], ["Mögliche Dubletten (importiert)", String(s.moegliche_dubletten || 0)], ["Von dir gelöscht, übersprungen", String(s.geloescht_uebersprungen || 0)],
        ["Manuelle Einträge zugeordnet", String(s.manuell_zugeordnet || 0)], ["Umbuchungen", String(s.umbuchungen || 0)], ["Fixposten zugeordnet", String(s.posten || 0)], ["Kontostände gesetzt", String(e.balances || 0)]])}
      ${(e.files || []).length ? `<h3>Dateien</h3>${table([["Datei"], ["Format"], ["Zeitraum"], ["Umsätze", "r"]], e.files.map((x) => [esc(x.name), esc(this.importFormatLabel(x)),
        x.von && x.bis ? `${esc(dateDe(x.von))} – ${esc(dateDe(x.bis))}` : "", x.anzahl == null ? "" : String(x.anzahl)]))}` : '<div class="muted">Dateiname nicht gespeichert (Import vor dieser Version).</div>'}
      ${this.possibleHtml(e.possible, s.moegliche_dubletten)}
      ${sk.length ? `<h3>Übersprungene Umsätze (bis zu 30)</h3>${table([["Datum"], ["Betrag", "r"], ["Text"], ["Grund"]], sk)}` : '<div class="muted">Es wurde nichts übersprungen.</div>'}`);
  }
  async do_import_undo(id) {
    let r;
    try { r = await this.call("undo_import", { id, dry_run: true }); } catch (e) { return; }
    const n = r.entfernt ?? 0, m = r.manuell_wiederhergestellt ?? 0;
    if (r.depot) {
      this.showInfo("Import rückgängig machen (Vorschau)", `<div>${esc(`Es werden ${n} Buchungen dieses Imports entfernt${r.positionen_entfernt ? ` und ${r.positionen_entfernt} dabei angelegte Positionen` : ""}.`)}</div>
        ${r.positionen_behalten ? `<div class="muted">${esc(`${r.positionen_behalten} dabei angelegte Positionen bleiben bestehen, weil sie schon anders verwendet werden (Buchungen, Kurse oder Pläne).`)}</div>` : ""}
        <div class="muted">Die Buchungen lassen sich danach durch erneutes Hochladen der Abrechnungen wieder importieren.</div>`, btn("Jetzt rückgängig machen", "import-undo-go", { id }, "d"));
      return;
    }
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
      this.toast(r.depot ? `${r.entfernt ?? 0} Buchungen entfernt` : `${r.entfernt ?? 0} Umsätze entfernt`);
    } catch (e) { /* Toast kam schon */ }
  }
  async do_forget_deleted() {
    if (!ask("Gemerkte gelöschte Umsätze vergessen? Sie kommen beim nächsten Import derselben Datei wieder.")) return;
    try { const r = await this.call("forget_deleted_bookings", {}); this.toast(`${r.vergessen ?? 0} gemerkte Umsätze vergessen`); } catch (e) { /* Toast kam schon */ }
  }

  /* ---------- Formulare ---------- */
  openForm({ title, fields, submit = "Speichern", onSubmit, note = "", onCancel = null, cancelLabel = "Abbrechen", extra = [], modal = false, preview = null, wide = false }) {
    const wrap = document.createElement("div"); wrap.className = "overlay";
    const input = (f) => {
      const id = `f_${f.n}`;
      if (f.t === "select") return `<select id="${id}">${f.o.map(([v, l]) => `<option value="${esc(v)}" ${String(v) === String(f.v ?? "") ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
      if (f.t === "check") return `<input type="checkbox" id="${id}" ${f.v ? "checked" : ""}>`;
      if (f.t === "icon") return `<span class="iconrow"><input id="${id}" value="${esc(f.v ?? "")}" placeholder="mdi:home"><ha-icon icon="${esc(f.v ?? "")}"></ha-icon><button type="button" class="b" data-iconpick="${id}">Symbol wählen …</button></span>`;
      if (f.t === "area") return `<textarea id="${id}" rows="4">${esc(f.v ?? "")}</textarea>`;
      return `<input id="${id}" type="${f.t === "number" ? "number" : f.t || "text"}" ${f.t === "number" ? 'step="any"' : ""} value="${esc(f.v ?? "")}">`;
    };
    wrap.innerHTML = trHtml(`<form class="modal${wide ? " rules" : ""}"><h3>${esc(title)}</h3>${note ? `<div class="hint">${esc(note)}</div>` : ""}${fields.map((f) => `<label${f.w ? ` data-when="${esc(f.w[0])}:${esc(f.w[1])}"` : ""}>${esc(f.l)}${f.r ? " *" : ""}${input(f)}${f.h ? `<span class="hint">${esc(f.h)}</span>` : ""}</label>`).join("")}
      ${preview ? '<div class="rprev" aria-live="polite"></div>' : ""}<div class="err" hidden></div><div class="bar foot">${extra.map((x, i) => `<button class="b" type="button" data-extra="${i}">${esc(x.label)}</button>`).join("")}<button class="b p" type="submit">${esc(submit)}</button><button class="b" type="button" data-close>${esc(cancelLabel)}</button></div></form>`);
    const form = wrap.querySelector("form"), err = wrap.querySelector(".err");
    // Felder, die nur zu einer bestimmten Auswahl gehören (w: [Feldname, Wert]), ein-/ausblenden
    const refresh = () => form.querySelectorAll("label[data-when]").forEach((lb) => {
      const [n, val] = lb.dataset.when.split(":"); const el = form.querySelector(`#f_${n}`);
      lb.style.display = el && el.value === val ? "" : "none";
    });
    form.addEventListener("change", refresh); refresh();
    form.addEventListener("input", (e) => { const t = e.target; if (t && t.id === "f_icon" && t.parentElement && t.parentElement.querySelector) { const ic = t.parentElement.querySelector("ha-icon"); if (ic) ic.setAttribute("icon", String(t.value).trim()); } });
    wrap.addEventListener("click", (e) => {
      if (e.target.dataset?.iconpick !== undefined) { this.iconPicker(form.querySelector(`#${e.target.dataset.iconpick}`)); return; }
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
    const values = () => { const v = {}; for (const f of fields) { const el = form.querySelector(`#f_${f.n}`); v[f.n] = f.t === "check" ? el.checked : el.value.trim(); } return v; };
    if (preview) {  // Vorschau (Trefferliste) neu berechnen, kurz nach der letzten Eingabe; veraltete Antworten werden verworfen
      let seq = 0, timer = null;
      const box = wrap.querySelector(".rprev");
      const run = async () => { const my = ++seq; let html = ""; try { html = await preview(values()); } catch (e) { html = ""; } if (my === seq && box) box.innerHTML = trHtml(html); };
      const later = () => { if (timer) clearTimeout(timer); timer = setTimeout(run, 350); };
      form.addEventListener("input", later); form.addEventListener("change", later);
      run();
    }
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const v = values();
      try { await onSubmit(v); wrap.remove(); } catch (ex) { err.hidden = false; err.textContent = trText(ex.message || String(ex)); }
    });
    this.shadowRoot.appendChild(wrap);
    wrap.querySelector("input,select,textarea")?.focus();
  }
  /* „Groß“-Wahl je Fenster (T-123), im Browser gemerkt; ohne lokale Ablage gilt die Normalgröße */
  bigKey(title) { return "fc_big:" + String(title).replace(/[:(].*$/, "").trim(); }
  bigGet(title) { try { return localStorage.getItem(this.bigKey(title)) === "1"; } catch (e) { return false; } }
  bigSet(title, on) { try { if (on) localStorage.setItem(this.bigKey(title), "1"); else localStorage.removeItem(this.bigKey(title)); } catch (e) { /* ohne Ablage nur für diese Sitzung */ } }
  showInfo(title, html, right = "", cls = "", onClose = null) {  // right: Aktionsknöpfe, stehen rechts direkt vor „Schließen“; onClose: nur wenn der Nutzer schließt (nicht beim programmatischen Ersetzen)
    const wrap = document.createElement("div"); wrap.className = "overlay"; wrap.setAttribute?.("data-esc", "1");
    const hasTable = html.includes("<table") && !String(cls).includes("cmp"), big = hasTable && this.bigGet(title);
    wrap.innerHTML = trHtml(`<div class="modal${cls || hasTable ? " " + (cls || "imp") : ""}${big ? " big" : ""}" role="dialog" aria-modal="true"><div class="mhead"><h3>${esc(title)}</h3>${hasTable ? `<button class="b bigbtn" data-bigtoggle title="Fenster vergrößern oder verkleinern (Esc schließt)">${big ? "Normal" : "Groß"}</button>` : ""}</div>${html}<div class="bar foot">${right}<button class="b${right ? "" : " p"}" data-close>Schließen</button></div></div>`);
    wrap.addEventListener("click", (e) => {
      if (e.target && e.target.hasAttribute && e.target.hasAttribute("data-bigtoggle")) {  // nur Klassen umschalten: Eingaben und Auswahl bleiben erhalten
        const m = wrap.querySelector(".modal"), on = !m.classList.contains("big");
        m.classList.toggle("big", on); e.target.textContent = trText(on ? "Normal" : "Groß"); this.bigSet(title, on); return;
      }
      if (e.target === wrap || e.target.hasAttribute("data-close")) { wrap.remove(); if (onClose) onClose(); }
    });
    this.shadowRoot.appendChild(wrap);
    return wrap;
  }
  /* Bildlauf eines Fensters oder Reiters merken und nach dem Neuzeichnen wiederherstellen (jede Tabelle hat ihren eigenen Bereich) */
  scrollSnap(root) {
    if (!root || !root.querySelectorAll) return null;
    return { top: root.scrollTop || 0, inner: [...root.querySelectorAll(".scroll")].map((e) => [e.scrollLeft, e.scrollTop]) };
  }
  scrollRestore(root, snap, innerOnly = false) {
    if (!snap || !root || !root.querySelectorAll) return;
    if (!innerOnly) root.scrollTop = snap.top;
    root.querySelectorAll(".scroll").forEach((e, i) => { const p = snap.inner[i]; if (p) { e.scrollLeft = p[0]; e.scrollTop = p[1]; } });
  }
  /* Tabelle im Reiter groß anzeigen (T-123): dieselbe Tabelle füllt den Bildschirm, Bearbeiten wirkt wie im Reiter; Esc oder erneuter Klick stellt zurück */
  twLabel(on) { return trText(on ? "Verkleinern" : "Tabelle groß anzeigen"); }
  twApply() {
    if (!this.shadowRoot.querySelectorAll) return;
    this.shadowRoot.querySelectorAll(".tw").forEach((el) => { const on = el.dataset.tw === this._twFull; el.classList.toggle("full", on); const b = el.querySelector("button"); if (b) b.textContent = this.twLabel(on); });
  }
  do_tw_big(id) { this._twFull = this._twFull === id ? null : id; this.twApply(); }
  connectedCallback() { document.addEventListener("keydown", this._esc); }
  disconnectedCallback() { document.removeEventListener("keydown", this._esc); }
  _onEsc(e) {  // Esc schließt das oberste Fenster (nur Anzeigefenster, nie ein Formular mit Eingaben) oder die große Tabelle
    if (e.key !== "Escape") return;
    const all = this.shadowRoot.querySelectorAll(".overlay"), top = all.length ? all[all.length - 1] : null;
    if (top) { if (top.hasAttribute("data-esc")) { const c = top.querySelector("[data-close]"); if (c) { e.preventDefault(); c.click(); } } return; }
    if (this._twFull) { e.preventDefault(); this._twFull = null; this.twApply(); }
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
    const sid = (key) => { const id = this._entityId(key); if (!id) missing.push(key); return id || `sensor.finanzcheck_${key}`; };
    // Ampel der Budgets (T-099): genau eine der drei Kacheln ist sichtbar (rot: mindestens ein Budget überschritten, gelb: mindestens eines ab 80 %, sonst grün)
    const light = (cond, key, name, icon, color) => [
      "          - type: conditional", "            conditions:",
      ...cond.flatMap(([k, op, n]) => ["              - condition: numeric_state", `                entity: ${sid(k)}`, `                ${op}: ${n}`]),
      "            card:", "              type: tile", `              entity: ${sid(key)}`, `              name: ${t(name)}`, `              icon: ${icon}`, `              color: ${color}`];
    const yaml = [
      `# ${trText("FinanzCheck-Dashboard (Vorlage)")}`,
      "title: FinanzCheck", "views:", "  - title: FinanzCheck", "    path: finanzcheck", "    icon: mdi:wallet", "    cards:",
      "      - type: vertical-stack", "        cards:",
      ...light([["budget_over_count", "above", 0]], "budget_over_count", "Budgets überschritten", "mdi:alert-circle", "red"),
      ...light([["budget_over_count", "below", 1], ["budget_warn_count", "above", 0]], "budget_warn_count", "Budgets ab 80 % verbraucht", "mdi:alert", "orange"),
      ...light([["budget_over_count", "below", 1], ["budget_warn_count", "below", 1]], "budget_over_count", "Budgets im Rahmen (keine überschritten)", "mdi:check-circle", "green"),
      "      - type: entities", `        title: ${t("Hinweise")}`,
      ...entities("sensor", [["budget_over_count", "Budgets überschritten"], ["budget_warn_count", "Budgets ab 80 % verbraucht"], ["item_alert_count", "Hinweise zu Fixposten"], ["price_alert_count", "Kursalarme"]]),
      "      - type: custom:finanzcheck-month-card", `        title: ${t("Laufende Ausgaben pro Monat nach Kategorie")}`,
      "      - type: entities", `        title: ${t("Aktueller Monat")}`,
      ...entities("sensor", [["plan_income", "Einnahmen Plan"], ["actual_income", "Einnahmen Ist"], ["plan_expense", "Ausgaben Plan"], ["actual_expense", "Ausgaben Ist"], ["variable_expense", "Laufende Ausgaben"], ["plan_balance", "Saldo Plan"]]),
      "      - type: entities", `        title: ${t("Vermögen und Schulden")}`,
      ...entities("sensor", [["net_worth", "Vermögen gesamt"], ["accounts_assets", "Guthaben auf Konten"], ["accounts_liabilities", "Schulden"], ["accounts_total", "Kontostände nach Abzug der Schulden"], ["portfolio_value", "Depotwert"], ["portfolio_cost", "Depot Einstandswert"], ["portfolio_unrealized", "Depot Gewinn/Verlust (offen)"], ["portfolio_gain_all", "Depot Gewinn/Verlust seit Kauf"]]),
      "      - type: statistics-graph", `        title: ${t("Vermögen im Verlauf")}`, "        chart_type: line", "        period: day", "        days_to_show: 365", "        stat_types: [mean]",
      ...entities("stat", [["net_worth", "Vermögen gesamt"], ["accounts_total", "Kontostände nach Abzug der Schulden"], ["portfolio_value", "Depotwert"]]),
      "      - type: statistics-graph", `        title: ${t("Guthaben und Schulden im Verlauf")}`, "        chart_type: line", "        period: day", "        days_to_show: 365", "        stat_types: [mean]",
      ...entities("stat", [["accounts_assets", "Guthaben auf Konten"], ["accounts_liabilities", "Schulden"]]),
      "      - type: statistics-graph", `        title: ${t("Einnahmen und Ausgaben pro Monat (Plan)")}`, "        chart_type: bar", "        period: month", "        days_to_show: 365", "        stat_types: [mean]",
      ...entities("stat", [["plan_income_month", "Einnahmen Plan"], ["plan_expense_month", "Ausgaben Plan"]]),
      "      - type: statistics-graph", `        title: ${t("Ausgaben pro Monat: Plan und Ist")}`, "        chart_type: bar", "        period: month", "        days_to_show: 365", "        stat_types: [mean]",
      ...entities("stat", [["plan_expense_month", "Ausgaben Plan"], ["actual_expense_month", "Ausgaben Ist"]]),
      "      - type: custom:finanzcheck-gain-card", `        title: ${t("Gewinn/Verlust je Anlage")}`,  // T-157: Karte der Integration
    ];
    return { yaml: yaml.join("\n") + "\n", missing };
  }
  /* T-154: kompakte Vorlage mit Mushroom-Karten (Layout aus der Praxis: Zahlen oben, Depot, „Wohin das Geld geht“) */
  dashboardCompactYaml() {
    const missing = [], tr = (de) => trText(de);
    const sid = (key) => { const id = this._entityId(key); if (!id) missing.push(key); return id || `sensor.finanzcheck_${key}`; };
    const de = String(this._hass?.locale?.language || this._hass?.language || "de").slice(0, 2) === "de";
    const num = (expr) => de ? `('{:,.2f}'.format(${expr})).replace(',', '#').replace('.', ',').replace('#', '.')` : `'{:,.2f}'.format(${expr})`;
    const st = (id) => `states('${id}')|float(0)`;
    const unit = (id) => `{{ state_attr('${id}', 'unit_of_measurement') or '' }}`;
    const yml = (v, ind = 0) => {
      const pad = " ".repeat(ind);
      if (Array.isArray(v)) return v.map((x) => { const sub = yml(x, ind + 2); return `${pad}- ${typeof x === "object" && x !== null ? sub.trimStart() : sub}`; }).join("\n");
      if (v && typeof v === "object") return Object.entries(v).map(([k, x]) => {
        const nested = x && typeof x === "object" && (Array.isArray(x) ? x.length : Object.keys(x).length);
        return nested ? `${pad}${k}:\n${yml(x, ind + 2)}` : `${pad}${k}: ${Array.isArray(x) ? "[]" : x && typeof x === "object" ? "{}" : yml(x, 0)}`;
      }).join("\n");
      return typeof v === "string" ? (/^[A-Za-z0-9_.:\/\-]+$/.test(v) ? v : JSON.stringify(v)) : String(v);
    };
    const none = { action: "none" };
    const tpl = (entity, expr, secondary, icon, color, vertical) => ({
      type: "custom:mushroom-template-card", entity, primary: `{{ ${num(expr)} }} ${unit(entity)}`, secondary: tr(secondary), icon, icon_color: color,
      ...(vertical ? { layout: "vertical" } : {}), tap_action: none });
    const title = (x) => ({ type: "custom:mushroom-title-card", title: tr(x) });
    const pe = sid("plan_expense"), ae = sid("actual_expense"), pp = sid("plan_provision"), ap = sid("actual_provision"), ve = sid("variable_expense");
    const gain = sid("portfolio_gain_all"), mg = sid("portfolio_month_gain");
    const planAll = `${st(pe)} + ${st(pp)}`, istAll = `${st(ae)} + ${st(ap)}`;
    // Kategorien der Posten (Ausgabe, Sparen, Vorsorge) gelten als Fixkosten; die übrigen Ausgaben als laufend (T-154)
    const fixCats = [...new Set(Object.values(this.D.items).filter((i) => !i.archived && ["expense", "saving", "provision"].includes(i.direction))
      .map((i) => this.D.categories[i.category]?.name).filter(Boolean))].sort((a, b) => a.localeCompare(b));
    const chip = (key, icon, content) => { const id = sid(key); return { type: "template", entity: id, icon, icon_color: `{{ 'orange' if states('${id}')|int(0) > 0 else 'disabled' }}`, content, tap_action: none }; };
    const gainColor = (id) => `{{ 'disabled' if states('${id}') in ['unknown', 'unavailable', 'none', ''] else ('green' if states('${id}')|float(0) >= 0 else 'red') }}`;
    const stats = (titleDe, list, extra) => ({ type: "statistics-graph", title: tr(titleDe), entities: list, stat_types: ["mean"], ...extra });
    const depots = Object.entries(this.D.depots || {}).filter(([, d]) => !d.archived).map(([id]) => ({ entity: `finanzcheck:depotgainall_${id}`, name: this.depotName(id) }));
    const overview = [
      { type: "custom:mushroom-template-card", primary: tr("FinanzCheck öffnen"), icon: "mdi:cash-multiple", icon_color: "blue", tap_action: { action: "navigate", navigation_path: "/finanzcheck" } },
      { type: "vertical-stack", cards: [
        title("Fixkosten, Sparen und Vorsorge (Monat)"),
        { type: "horizontal-stack", cards: [
          tpl(pe, planAll, "Geplant", "mdi:calendar-month", "blue", true),
          tpl(ae, istAll, "Bezahlt", "mdi:check-circle", "green", true),
          tpl(pe, `${planAll} - (${istAll})`, "Noch offen", "mdi:clock-outline", "orange", true)] },
        title("Laufende Ausgaben (Monat)"),
        tpl(ve, st(ve), "Bisher im Monat (ohne Posten)", "mdi:cart", "purple", false),
        title("Depot (Gewinne/Verluste)"),
        { type: "horizontal-stack", cards: [
          { type: "custom:mushroom-template-card", entity: mg, primary: `{% if states('${mg}') in ['unknown', 'unavailable', 'none', ''] %}–{% else %}{{ ${num(st(mg))} }} ${unit(mg)}{% endif %}`,
            secondary: tr("Aktueller Monat"), icon: "mdi:chart-line", icon_color: gainColor(mg), layout: "vertical", tap_action: none },
          { ...tpl(gain, st(gain), "Seit Anfang", "mdi:sigma", `{{ 'green' if ${st(gain)} >= 0 else 'red' }}`, true) }] },
        { type: "custom:mushroom-chips-card", alignment: "center", chips: [
          chip("item_alert_count", "mdi:bell-alert", `{{ states('${sid("item_alert_count")}') }} ${tr("Hinweise zu Fixposten")}`),
          chip("pending_confirm", "mdi:check-decagram", `{{ states('${sid("pending_confirm")}') }} ${tr("zu bestätigen")}`),
          { type: "template", entity: sid("price_date"), icon: "mdi:calendar-check", icon_color: "blue", content: `${tr("Kurs")}: {{ states('${sid("price_date")}') }}`, tap_action: none }] }] }];
    const money = (e, id) => ({ type: "grid", cards: e });
    const view = { title: "FinanzCheck", path: "finanzcheck", icon: "mdi:wallet", type: "sections", max_columns: 4, sections: [
      money(overview),
      money([{ type: "heading", heading: tr("Depots"), heading_style: "title" },
        stats("Gewinne/Verluste Depot gesamt", [{ entity: "finanzcheck:portfolio_gain_all", name: tr("seit Kauf (inkl. historisch)") }], { days_to_show: 180, period: "day", chart_type: "line" }),
        ...(depots.length ? [stats("Gewinne/Verluste je Depot (seit Kauf)", depots, { days_to_show: 180, period: "day", chart_type: "line" })] : [])]),
      money([{ type: "heading", heading: tr("Wohin das Geld geht"), heading_style: "title" },
        stats("Ausgaben je Monat (Plan und Ist)", [{ entity: "finanzcheck:plan_expense_month", name: tr("Plan") }, { entity: "finanzcheck:actual_expense_month", name: tr("Ist") }], { days_to_show: 365, period: "month", chart_type: "bar" }),
        { type: "custom:finanzcheck-month-card", title: tr("Laufende Ausgaben pro Monat nach Kategorie"), ...(fixCats.length ? { exclude: fixCats } : {}) },
        ...(fixCats.length ? [{ type: "custom:finanzcheck-month-card", title: tr("Fixkosten, Sparen und Vorsorge pro Monat nach Kategorie"), include: fixCats }] : [])]),
      money([{ type: "heading", heading: tr("Gewinn/Verlust je Anlage"), heading_style: "title" },
        { type: "custom:finanzcheck-gain-card", title: tr("Gewinn/Verlust je Anlage (Woche, Monat, Quartal, Jahr)"), period: "month" }])] };
    return { yaml: `# ${tr("FinanzCheck-Dashboard (Vorlage)")} – ${tr("kompakt")}\ntitle: FinanzCheck\nviews:\n${yml([view], 2)}\n`, missing };
  }
  do_dash_tpl(id, el) {
    if (el?.dataset?.variant) this._tplVariant = el.dataset.variant;
    const compact = this._tplVariant === "compact";
    const { yaml, missing } = compact ? this.dashboardCompactYaml() : this.dashboardYaml();
    el?.closest?.(".overlay")?.remove();  // Wechsel der Variante: altes Fenster ersetzen
    const intro = compact
      ? "Kompakte Ansicht mit Mushroom-Karten (Drittanbieter, über HACS zu installieren: „Mushroom“) und der mitgelieferten Karte „custom:finanzcheck-month-card“. Fixkosten, laufende Ausgaben, Depot-Ergebnis und Hinweise stehen oben, die Diagramme daneben. Die Kategorien der Fixkosten werden aus deinen Posten erzeugt."
      : "Nur Standardkarten von Home Assistant (Entitäten, Statistikdiagramm) und die mitgelieferte Karte „custom:finanzcheck-month-card“. Es muss nichts zusätzlich installiert werden; die Monatskarte lädt die Integration selbst.";
    const wrap = this.showInfo("Dashboard-Vorlage", `<div class="muted">${esc(intro)}</div>
      <ol><li>Einstellungen → Dashboards → „Dashboard hinzufügen“ → Neues Dashboard von Grund auf. Nicht die Seite „Übersicht“ bearbeiten: Dort gibt es keinen Raw-Editor.</li>
      <li>Dashboard öffnen → Stift (Bearbeiten) → ⋮ → „Raw-Konfigurationseditor“. Fehlt der Punkt, im Benutzerprofil den „Erweiterten Modus“ einschalten.</li>
      <li>Den gesamten Inhalt durch die Vorlage unten ersetzen und speichern. Für ein vorhandenes Dashboard nur den Block ab „- title: FinanzCheck“ unter „views:“ einfügen.</li></ol>
      <textarea id="fc_yaml" class="yaml" readonly rows="14"></textarea>
      <div class="muted">Die Monatskarte zeigt Daten nur für Administratoren. Die Verlaufsdiagramme brauchen Langzeitstatistik: Sie entsteht erst, wenn echte Daten (keine Demo-Daten) vorhanden sind. Bei Bedarf im Reiter „Einstellungen“ „Statistik neu aufbauen“ drücken.</div>
      ${missing.length ? `<div class="err">Entitäten nicht gefunden: ${esc(missing.join(", "))}. Bitte die Entitäts-IDs unter Einstellungen → Geräte &amp; Dienste → FinanzCheck prüfen.</div>` : ""}`, btn(compact ? "Standard-Vorlage" : "Kompakte Vorlage (Mushroom)", "dash-tpl", { variant: compact ? "standard" : "compact" }) + btn("In Zwischenablage kopieren", "copy-yaml", {}, "p"));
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
    else if (act === "items-q") { this._itemQ = t.value; this.render(); }
    else if (act === "ce-auto") { this.call("set_contract_end_auto", { enabled: t.checked }).then(() => this.toast(t.checked ? "Eingeschaltet: Posten mit abgelaufenem Vertragsende werden automatisch beendet." : "Ausgeschaltet")).catch(() => {}); }
    else if (act === "tax-year") { const y = Number(t.value); if (y >= 2000 && y <= 2100) { this._taxYear = y; this._tax = null; this.render(); this.taxFetch().then(() => this.render()); } }
    else if (act === "month-open") { this._monthOpen = t.checked; this.render(); }
    else if (act === "hide-zero") { this._hideZero = t.checked; try { localStorage.setItem("fc_hide_zero", t.checked ? "1" : "0"); } catch (e) { /* ohne Speicher weiter */ } this.render(); }
    else if (act === "bcat" && t.value === NEW_CAT) {
      const b = this.D.bookings[t.dataset.id];
      this.newCategoryInline(t, { direction: b && b.amount > 0 ? "income" : "expense",
        onDone: (cid) => this.call("update_booking", { id: t.dataset.id, category: cid }).then(() => { this.toast("Kategorie gespeichert"); this.offerRule(t.dataset.id); }) });
    }
    else if (act === "bcat") {
      this.call("update_booking", { id: t.dataset.id, category: t.value || null }).then(() => { this.toast("Kategorie gespeichert"); if (t.value) this.offerRule(t.dataset.id); }).catch(() => {});
    } else if (t.id === "q_item") {  // Fixposten gewählt: Art und Kategorie passend zum Posten
      const it = this.D.items[t.value], dir = this.shadowRoot.querySelector("#q_dir"), cat = this.shadowRoot.querySelector("#q_cat");
      if (it && dir) dir.value = it.direction === "income" ? "income" : "expense";
      if (it && cat && it.category) cat.value = it.category;
    } else if (t.id === "q_cat" && t.value === NEW_CAT) {
      this.newCategoryInline(t, { direction: this.shadowRoot.querySelector("#q_dir")?.value === "income" ? "income" : "expense" });
    } else if (act === "bq") { this._bq = t.value; this.render();
    } else if (act === "bfilter") { this._bfilter = t.value; this.render(); }
    else if (act === "bacc") { this._bacc = t.value; this.render(); }
    else if (act === "imp-sel") { const set = this._impSel = this._impSel || new Set(); if (t.checked) set.add(t.dataset.file); else set.delete(t.dataset.file); this.renderImportDry(); }
    else if (act === "opn-f") { const st = this._op; st[t.dataset.k] = t.type === "checkbox" ? t.checked : t.value; st.page = 0; this.renderOpenList(); }
    else if (act === "opn-sel") { const st = this._op; if (t.checked) st.sel.add(t.dataset.id); else st.sel.delete(t.dataset.id); }
    else if (act === "opn-bulk") { this._op.cat = t.value; }
    else if (act === "opn-cat") { if (t.value) this.call("update_booking", { id: t.dataset.id, category: t.value }).then(() => { this.toast("Kategorie gespeichert"); this.renderOpenList(); }).catch(() => {}); }
    else if (act === "imp-sug-cat") { this._sugCat = { ...(this._sugCat || {}), [t.dataset.i]: t.value }; }
    else if (act === "imp-dp-create") { this._dp = { ...(this._dp || {}), create: t.value === "1" }; this.renderDepotDry(); }
    else if (act === "imp-setbal") { this._impSetBal = t.value === "1"; this.renderImportDry(); }
    else if (act === "imp-bulk") {
      if (t.value === "__new") { this.accForm(null, (aid) => { this._impBulk = aid || ""; this.renderImportDry(); }); return; }
      this._impBulk = t.value;
    }
    else if (act === "imp-acc") {
      if (t.value === "__new") { this.accForm(null, (aid) => { if (aid) this._impAcc[t.dataset.file] = aid; this.renderImportDry(); }); return; }
      this._impAcc = { ...(this._impAcc || {}), [t.dataset.file]: t.value }; this.renderImportDry();
    }
    else if (act === "default-account") { this.call("set_default_account", { account: t.value || null }).then(() => { this._bacc = undefined; this.toast("Standardkonto gespeichert"); }).catch(() => {}); }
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
    if (act === "tab") {
      this._tab = el.dataset.tab;
      if (this._tab === "tax") { this._tax = null; this.render(); this.taxFetch().then(() => this.render()); } else this.render();
    }
    else if (act === "reload") this.load();
    else if (act === "tx-filter") { this._posFilter = id || ""; this._tab = "depot"; this.render(); }
    else if (act === "tx-all") { this._allTx = true; this.render(); }
    else if (this["do_" + act.replace(/-/g, "_")]) this["do_" + act.replace(/-/g, "_")](id, el);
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
      { n: "icon", l: "Symbol (z. B. mdi:home)", t: "icon", h: "optional" },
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
      { n: "icon", l: "Symbol (z. B. mdi:home)", t: "icon", h: "optional" },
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
    this.openForm({ title: "Kategorie bearbeiten", fields: [{ n: "name", l: "Name", v: c.name }, { n: "icon", l: "Symbol", t: "icon", v: c.icon || "" },
      { n: "auto", l: "Beträge gelten ab Fälligkeit automatisch als Ist", t: "check", v: !!c.auto_actual }, { n: "archived", l: "Archiviert", t: "check", v: c.archived }],
      extra: [{ label: "Zusammenführen …", fn: () => this.catMergeForm(id) }, { label: "Löschen", fn: () => this.catDelete(id) }],
      onSubmit: (v) => this.call("update_category", { id, name: v.name, ...(v.icon ? { icon: v.icon } : {}), auto_actual: v.auto, archived: v.archived }) });
  }
  /* Symbolauswahl (T-091): Suchfeld und Raster aus der mitgelieferten Liste, Klick übernimmt den Namen ins Formular */
  iconPicker(input) {
    if (!input) return;
    const tiles = (q) => iconSearch(q).slice(0, 240).map((i) => `<button type="button" class="icontile" data-icon="${esc(i.name)}" data-n="${esc(i.name.slice(4))}"><ha-icon icon="${esc(i.name)}"></ha-icon></button>`).join("")
      || '<div class="muted">Kein Symbol gefunden. Den Namen kannst du auch selbst im Formular eintragen (z. B. mdi:home).</div>';
    const ov = this.showInfo("Symbol wählen", `<input class="iconq" type="search" placeholder="Suchbegriff, z. B. Haus, Auto, Strom, Versicherung"><div class="icongrid">${tiles("")}</div>
      <div class="muted">Anderes Symbol? Den Namen (z. B. mdi:home) kannst du im Formular auch von Hand eintragen.</div>`, btn("Kein Symbol", "icon-none"), "imp");
    const apply = (name) => { input.value = name; const ic = input.parentElement && input.parentElement.querySelector && input.parentElement.querySelector("ha-icon"); if (ic) ic.setAttribute("icon", name); ov.remove(); };
    ov.addEventListener("input", (e) => { if (e.target && e.target.classList && e.target.classList.contains("iconq")) { const g = ov.querySelector(".icongrid"); if (g) g.innerHTML = trHtml(tiles(e.target.value)); } });
    ov.addEventListener("click", (e) => {
      const t = e.target && e.target.closest ? e.target.closest("[data-icon]") : null;
      if (t) { apply(t.dataset.icon); return; }
      if (e.target && e.target.dataset && e.target.dataset.act === "icon-none") apply("");
    });
    const q = ov.querySelector ? ov.querySelector(".iconq") : null; if (q) q.focus();
  }
  /* Kategorie löschen (nur wenn nirgends verwendet) oder in eine andere zusammenführen (T-093) */
  async catDelete(id) {
    const c = this.D.categories[id];
    if (!c || !ask(`Kategorie „${c.name}“ wirklich löschen? Das geht nur, wenn sie nirgends verwendet wird.`)) return;
    try { await this.call("delete_category", { id }); this.toast("Kategorie gelöscht"); } catch (e) { /* Toast kam schon */ }
  }
  catMergeForm(id) {
    const c = this.D.categories[id];
    const opts = Object.entries(this.D.categories).filter(([k, x]) => k !== id && !x.archived && x.direction === c.direction).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([k, x]) => [k, x.name]);
    if (!opts.length) { this.toast("Es gibt keine andere aktive Kategorie mit gleicher Richtung.", true); return; }
    this.openForm({ title: "Kategorie zusammenführen", note: `„${c.name}“ wird in die gewählte Kategorie zusammengeführt und danach gelöscht. Vorher siehst du, was sich ändert.`, submit: "Weiter",
      fields: [{ n: "target", l: "Zusammenführen in", t: "select", v: "", o: [["", "– bitte wählen –"], ...opts] }],
      onSubmit: async (v) => {
        if (!v.target) throw new Error("Bitte eine Zielkategorie wählen");
        const p = await this.call("merge_categories", { source: id, target: v.target, dry_run: true });
        const to = this.D.categories[v.target].name;
        if (!ask(`${p.umsaetze} Umsätze, ${p.posten} Posten und ${p.regeln} Regeln werden in „${to}“ übernommen${p.budget_uebernommen ? " (das Budget wird mit übernommen)" : ""}. „${c.name}“ wird danach gelöscht. Fortfahren?`)) throw new Error("Nicht zusammengeführt");
        await this.call("merge_categories", { source: id, target: v.target, dry_run: false });
        this.toast("Kategorien zusammengeführt");
      } });
  }
  itemFields(it, adding) {
    const x = it?.extra || {};
    return [{ n: "name", l: "Name", v: it?.name, r: true }, { n: "category", l: "Kategorie", t: "select", v: it?.category, o: this.catOptionsNew() },
      ...(adding ? [{ n: "amount", l: `Betrag pro Fälligkeit (${CUR})`, t: "number", r: true, v: it?.amountPre }, { n: "amount_from", l: "gilt ab Monat", t: "month", v: ymNow() }] : []),
      ...(adding ? [] : [{ n: "start", l: "Gültig ab Monat", t: "month", v: it?.start || "", h: "Vor diesem Monat wird nichts geplant" },
        { n: "end", l: "Gültig bis Monat (leer = unbefristet)", t: "month", v: it?.end || "", ...(x.contract_end_auto ? { h: "Automatisch zum Vertragsende gesetzt. Leeren macht es rückgängig; der Posten bleibt dann aktiv." } : {}) }]),
      ...rhythmFields(it?.rhythm || { every: 1 }),
      { n: "due_day", l: "Fälligkeitstag im Monat", v: it?.due_day ?? 1, h: "1–31 oder „end“ für Monatsende" },
      { n: "auto", l: "Ist automatisch (Gehalt, Dauerauftrag …)", t: "select", v: it?.auto_actual == null ? "" : it.auto_actual ? "yes" : "no",
        o: [["", "wie Kategorie"], ["yes", "ja – gilt ab Fälligkeit als Ist"], ["no", "nein – Ist selbst eintragen"]] },
      { n: "wer", l: "Wer (Name)", v: x.Wer || "" }, { n: "nr", l: "Vertragsnummer", v: x.Vertragsnummer || "" },
      { n: "cend", l: "Vertragsende (optional)", t: "date", v: isoDay(x.contract_end), ...(x.contract_end && !isoDay(x.contract_end) ? { h: `Bisheriger Text nicht lesbar: ${x.contract_end}. Formate: JJJJ-MM-TT oder TT.MM.JJJJ.` } : { h: "Nach diesem Datum kann der Posten zum Vertragsende beendet werden (Hinweis im Reiter Posten)." }) }, { n: "cnotice", l: "Kündigungsfrist in Tagen (optional, Hinweis 30 Tage vor Fristende)", t: "number", v: x.notice_days ?? "" }, { n: "note", l: "Notiz", v: it?.note || "" }];
  }
  autoValue(v) { return v === "yes" ? true : v === "no" ? false : null; }
  itemExtra(v, old = {}) { const e = { ...old }; for (const [k, val] of [["Wer", v.wer], ["Vertragsnummer", v.nr], ["contract_end", v.cend], ["notice_days", v.cnotice !== "" && v.cnotice != null ? Number(v.cnotice) : ""]]) { if (val) e[k] = val; else delete e[k]; } return e; }
  do_item_new() { this.itemNewForm(null); }
  /* Vorlagen für typische Fixkosten (T-035): füllt nur das Formular vor, angelegt wird erst nach dem Speichern */
  do_item_tpl() {
    const T = [["Versicherung", 12], ["Strom", 1], ["Wasser", 3], ["Abwasser", 3], ["Müll", 3], ["Grundsteuer", 3], ["Vereinsbeitrag", 12], ["Kfz-Steuer", 12], ["Kfz-Versicherung", 12], ["Internet", 1], ["Mobilfunk", 1], ["Streaming-Abo", 1]];
    this._tpl = T;
    this.showInfo("Vorlage für einen Fixposten", `<div class="muted">Wähle eine Vorlage; sie füllt Name und Rhythmus vor (Betrag, Kategorie und Fälligkeit trägst du im Formular ein). Es wird erst beim Speichern etwas angelegt.</div><div>${T.map(([n, e], i) => btn(`${n} (${e === 1 ? "monatlich" : e === 3 ? "vierteljährlich" : "jährlich"})`, "item-tpl-use", { id: String(i) })).join(" ")}</div>`);
  }
  do_item_tpl_use(i) {
    const t = (this._tpl || [])[Number(i)]; if (!t) return;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    const guess = Object.entries(this.D.categories).find(([, c]) => !c.archived && String(c.name).toLowerCase().includes(String(t[0]).toLowerCase().slice(0, 5)));
    this.itemNewForm({ name: t[0], category: guess ? guess[0] : "", rhythm: t[1] === 1 ? { every: 1 } : { every: t[1], from: ymNow() } });
  }
  itemNewForm(pre) {
    this.openForm({ title: "Neuer Posten", note: "Frühere Umsätze kannst du im nächsten Schritt zuordnen.", fields: this.itemFields(pre, true), onSubmit: (v) => {
      // Aus der Erkennung (T-088): Richtung der Zahlung und der Kategorie müssen zusammenpassen, sonst wird der Posten nie zugeordnet
      const dir = this.D.categories[v.category]?.direction;
      if (pre?.sign && dir && (pre.sign === "in") !== (dir === "income")) throw new Error(pre.sign === "in" ? "Diese Zahlung ist eine Einnahme. Wähle eine Einnahme-Kategorie, sonst wird sie dem Posten nicht zugeordnet." : "Diese Zahlung ist eine Ausgabe. Wähle eine Ausgaben-Kategorie, sonst wird sie dem Posten nicht zugeordnet.");
      return this.call("add_item", {
      name: v.name, category: v.category, amount: Number(v.amount), amount_from: v.amount_from, rhythm: readRhythm(v),
      ...(parseDue(v.due_day) ? { due_day: parseDue(v.due_day) } : {}), auto_actual: this.autoValue(v.auto), extra: this.itemExtra(v), ...(v.note ? { note: v.note } : {}) }).then((res) => { if (res && res.id) setTimeout(() => this.offerAssign(res.id), 80); return res; }); } });
  }
  /* Frühere Umsätze einem neuen Posten zuordnen (T-092): Vorschau über den Probelauf von „Regeln neu anwenden“, nichts ohne Bestätigung */
  async offerAssign(itemId) {
    let res;
    try { res = await this.call("apply_rules", { dry_run: true }); } catch (e) { return; }
    const list = ((res && res.aenderungen) || []).filter((x) => x.nach && x.nach.item === itemId);
    if (!list.length) return;
    this._assignIds = list.map((x) => x.id);
    const rows = list.slice(0, 10).map((x) => [dateDe(x.date), esc(String(x.counterparty || x.purpose || "").slice(0, 40)), eur(x.amount)]);
    this.showInfo("Frühere Umsätze zuordnen?", `<div>${list.length} bereits importierte Umsätze passen zu diesem Posten. Sollen sie ihm zugeordnet werden?</div>
      ${table([["Datum"], ["Gegenseite"], ["Betrag", "r"]], rows)}${list.length > 10 ? `<div class="muted">… und ${list.length - 10} weitere</div>` : ""}
      <div class="muted">Mit „Schließen“ bleibt alles unverändert. Später geht es auch über „Regeln neu anwenden“ im Reiter Umsätze.</div>`, btn("Zuordnen", "assign-go", {}, "p"));
  }
  async do_assign_go() {
    const ids = this._assignIds || [];
    if (!ids.length) return;
    try { const r = await this.call("apply_rules", { ids }); this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); this.toast(`${r.geaendert ?? ids.length} Umsätze zugeordnet`); } catch (e) { /* Toast kam schon */ }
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
  posForm(id, watchNew = false) {
    const p = id ? this.D.positions[id] : null;
    this.openForm({ title: p ? (p.watch ? "Watchlist-Eintrag bearbeiten" : "Position bearbeiten") : (watchNew ? "Neu auf der Watchlist" : "Neue Position"), fields: [
      { n: "name", l: "Name", v: p?.name, r: true }, { n: "isin", l: "ISIN", v: p?.isin || "", h: "Für die automatische Kursabfrage" },
      { n: "depot", l: "Depot", t: "select", v: p?.depot || "", o: this.depotOptions() }, { n: "ud", l: "Unterdepot", v: p?.ud || "" }, { n: "group", l: "Gruppe (z. B. VermögenPlus)", v: p?.group || "" },
      { n: "hist_pnl", l: `Gewinn/Verlust bis Startdatum (${CUR}, historisch)`, t: "number", v: p?.hist_pnl ?? "", h: "Gesamt seit Kauf bis zum Tag vor dem Startdatum der Gewinnrechnung (Verlust mit Minus). Leer = kein Wert." },
      { n: "currency", l: "Währung der Kursquelle (leer = Währung von Home Assistant; andere Währungen werden zum Tageskurs umgerechnet)", v: p?.currency || "", h: "z. B. USD. Kurse, die du von Hand einträgst, gibst du in der Heimatwährung ein." },
      ...(p ? [{ n: "asset_class", l: "Anlageklasse (z. B. Aktien, Anleihen, Krypto)", v: p.asset_class || "" },
          { n: "alert_low", l: `Kursalarm: Untergrenze (${CUR}, leer = aus)`, t: "number", v: p.alert_low ?? "" }, { n: "alert_high", l: `Kursalarm: Obergrenze (${CUR}, leer = aus)`, t: "number", v: p.alert_high ?? "" },
          { n: "symbol", l: "Kurssymbol (leer = neu suchen)", v: p.symbol || "", h: "Krypto: Yahoo-Symbol eintragen, z. B. BTC-EUR oder ETH-EUR (ohne ISIN)." },
          { n: "watch", l: "Nur beobachten (Watchlist, kein Bestand)", t: "check", v: !!p.watch }, { n: "archived", l: "Archiviert", t: "check", v: p.archived }]
        : [...(watchNew ? [{ n: "asset_class", l: "Anlageklasse (optional, z. B. ETF, Krypto)", v: "" }, { n: "symbol", l: "Kurssymbol (optional, z. B. BTC-EUR für Krypto; sonst über die ISIN)", v: "" }] : []),
          ...(watchNew ? [] : [{ n: "units", l: "Bestand (Stück / Anteile, optional)", t: "number", h: "Vorhandener Bestand: FinanzCheck legt damit gleich eine erste Kaufbuchung an." },
          { n: "buy_price", l: `Kaufkurs pro Stück (${CUR}, mit Bestand nötig)`, t: "number" }, { n: "buy_date", l: "Kaufdatum (mit Bestand)", t: "date", v: todayIso() },
          { n: "cur_price", l: `Aktueller Kurs pro Stück (${CUR}, optional)`, t: "number", h: "Ohne ISIN lässt sich der Kurs später mit „Kurs setzen“ ergänzen." }, { n: "cur_date", l: "Der aktuelle Kurs gilt für den", t: "date", v: todayIso() }])])],
    onSubmit: async (v) => {
      const cur = p ? null : this.currentPrice(v.cur_price, "", 0);
      const hasUnits = !p && v.units !== "" && v.units !== undefined && Number(v.units) > 0;
      if (hasUnits && !(Number(v.buy_price) > 0)) throw new Error("Für den Bestand bitte den Kaufkurs eintragen");
      if (!p && !hasUnits && v.units !== "" && v.units !== undefined) throw new Error("Der Bestand muss größer 0 sein");
      const r = await this.call(p ? "update_position" : "add_position", { ...(p ? { id, symbol: v.symbol, archived: v.archived, watch: !!v.watch, asset_class: v.asset_class || "", alert_low: v.alert_low === "" ? null : Number(v.alert_low), alert_high: v.alert_high === "" ? null : Number(v.alert_high) } : {}), name: v.name,
        ...(p ? { currency: (v.currency || "").trim().toUpperCase() } : (v.currency || "").trim() ? { currency: v.currency.trim().toUpperCase() } : {}),
        ...(!p && watchNew ? { watch: true, ...(v.asset_class ? { asset_class: v.asset_class } : {}), ...(v.symbol ? { symbol: v.symbol } : {}) } : {}),
        ...(v.isin ? { isin: v.isin } : {}), ...(v.depot ? { depot: v.depot } : {}), ...(v.ud ? { ud: v.ud } : {}), ...(v.group ? { group: v.group } : {}),
        ...(v.hist_pnl !== "" && v.hist_pnl !== undefined ? { hist_pnl: Number(v.hist_pnl) } : p ? { hist_pnl: null } : {}),
        ...(hasUnits ? { units: Number(v.units), buy_price: Number(v.buy_price), buy_date: v.buy_date || todayIso() } : {}) });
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
  /* Verlauf einer Position (T-007): alle Buchungen und Ausschüttungen mit laufendem Bestand, dazu Einzahlungen, Erlöse, Erträge und Wertentwicklung */
  async do_pos_history(id) {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_position_history", data: { position: id } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const sm = r.summary || {}, rows = r.rows || [];
    const kindTxt = { buy: "Kauf", sell: "Verkauf", dividend: "Ausschüttung" };
    const pctF = (v) => `${numF(v, 2)} %`;
    const cell = (v, f) => (v === null || v === undefined ? "–" : f(v));
    const sum = [["Eingesetzt (Käufe inkl. Gebühren)", eur(sm.eingesetzt)], ["Erlöse aus Verkäufen", eur(sm.erloes)], ["Ausschüttungen (netto)", eur(sm.ausschuettungen)],
      ["Aktueller Wert", cell(sm.wert, eur)], ["Kursgewinn (Wert + Erlöse − Eingesetzt)", cell(sm.kursgewinn, eur)], ["Wertentwicklung (inkl. Ausschüttungen)", cell(sm.wertentwicklung, eur)],
      ["Rendite auf Eingesetztes", cell(sm.rendite_prozent, (v) => `${numF(v, 2)} %`)], ["Gebühren / Steuern (Info)", `${eur(sm.gebuehren)} / ${eur(sm.steuern)}`],
      ["Geldgewichtete Rendite (IZF) p. a.", cell(r.rendite && r.rendite.irr_prozent, pctF)], ["Zeitgewichtete Rendite (TWR) gesamt", cell(r.rendite && r.rendite.twr && r.rendite.twr.prozent, pctF)],
      ["Zeitgewichtete Rendite (TWR) p. a.", cell(r.rendite && r.rendite.twr && r.rendite.twr.pa_prozent, pctF)]];
    const body = rows.map((x) => [dateDe(x.date), kindTxt[x.kind] || x.kind, cell(x.units, numF), cell(x.price, (v) => numF(v, 4)), eur(x.fees || 0), x.tax != null ? eur(x.tax) : "", eur(x.cash), numF(x.units_after), eur(x.net_invested_after), esc(x.note || ""),
      x.kind === "dividend" ? btn("Löschen", "dist-del", { id: x.id, pos: id }, "d") : ""]);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo(`Verlauf: ${r.name || this.posLabel(id) || "?"}`, `<div class="muted">Alle erfassten Buchungen und Ausschüttungen dieser Position in zeitlicher Reihenfolge. „Geldfluss“: Käufe negativ (Kurs × Stück + Gebühren), Verkäufe und Ausschüttungen positiv. „Netto eingesetzt“ = Käufe − Erlöse − Ausschüttungen. Der letzte Kurs bestimmt den Wert. Das ist der Gesamtertrag seit Erfassung; „G/V gesamt“ im Depot gilt ab dem Stichtag der Gewinnrechnung und enthält keine Ausschüttungen.</div>${r.last_price_date ? `<div class="muted">Letzter Kurs: ${numF(r.last_price, 4)} vom ${esc(dateDe(r.last_price_date))}</div>` : ""}
      ${table([["Kennzahl"], ["Betrag", "r"]], sum.map(([k, v]) => [esc(k), v]))}
      ${r.verfahren ? `<h3>Kostenbasis-Verfahren im Vergleich (nur Information)</h3>${table([["Verfahren"], ["Kostenbasis", "r"], ["Realisiert", "r"], ["Nicht realisiert", "r"], ["Gesamt", "r"]],
        [["fifo", "FIFO (gilt für die deutsche Steuer und in FinanzCheck)"], ["lifo", "LIFO (zuletzt gekauft, zuerst verkauft)"], ["hifo", "HIFO (teuerste zuerst)"], ["avg", "Gewichteter Durchschnitt"]].map(([k, l]) => [esc(l), eur(r.verfahren[k].basis), eur(r.verfahren[k].realized), cell(r.verfahren[k].unrealized, eur), cell(r.verfahren[k].total, eur)]))}
        <div class="muted">Die Verfahren ordnen die verkauften Stücke anderen Käufen zu. Der Gesamtgewinn ist gleich, nur die Aufteilung in realisiert und nicht realisiert ändert sich. Alle Auswertungen in FinanzCheck rechnen mit FIFO.</div>` : ""}
      ${rows.length ? table([["Datum"], ["Art"], ["Stück", "r"], ["Kurs", "r"], ["Gebühr", "r"], ["Steuer", "r"], ["Geldfluss", "r"], ["Bestand danach", "r"], ["Netto eingesetzt", "r"], ["Notiz"], ["", "act"]], body) : '<div class="muted">Noch keine Buchungen.</div>'}`,
      btn("Ausschüttung erfassen", "dist-new", { id }, "p"));
  }
  /* Renditen (T-010): je Position geldgewichtet (IZF) und zeitgewichtet (TWR), Gesamtdepot geldgewichtet; nicht Berechenbares bleibt leer */
  async do_returns() {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_returns", data: {} }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const pct = (v) => (v === null || v === undefined ? "–" : `${numF(v, 2)} %`);
    const rows = (r.positions || []).map((x) => [esc(x.name || ""), eur(x.eingesetzt), x.wertentwicklung === null || x.wertentwicklung === undefined ? "–" : `<span class="${cls(x.wertentwicklung)}">${eur(x.wertentwicklung)}</span>`,
      pct(x.irr_prozent), pct(x.twr && x.twr.prozent), pct(x.twr && x.twr.pa_prozent)]);
    this.showInfo("Renditen der Positionen", `<div class="muted">Geldgewichtet (IZF/XIRR): berücksichtigt, wann Geld eingezahlt wurde; Wertentwicklung inkl. Ausschüttungen, in % pro Jahr. Zeitgewichtet (TWR): bereinigt um Ein- und Auszahlungen, zeigt die Entwicklung des Kurses selbst; „p. a.“ erst ab einem Jahr. „–“ heißt: nicht berechenbar (zum Beispiel fehlt ein Kurs); es wird nie 0 angenommen. Hohe Werte bei sehr kurzen Zeiträumen sind rechnerisch, nicht aussagekräftig.</div>
      <div class="bar"><b>Alle Positionen zusammen (IZF p. a.): ${r.complete === false ? "nicht berechenbar (bei Positionen fehlt der Kurs)" : pct(r.total_irr_prozent)}</b></div>
      ${(() => { const cand = this.D.portfolio.positions.filter((x) => x.last_price != null).sort((a, b) => (b.watch ? 1 : 0) - (a.watch ? 1 : 0) || a.name.localeCompare(b.name));
        return cand.length ? `<div class="bar"><label>Vergleichswert (z. B. Welt-ETF auf der Watchlist) <select id="bench_pos">${cand.map((x) => `<option value="${esc(x.id)}">${esc(x.name)}${x.watch ? " (Watchlist)" : ""}</option>`).join("")}</select></label>${btn("Mit Depot vergleichen", "bench-go")}</div><div id="bench_out"></div>` : '<div class="muted">Für einen Vergleichswert lege eine Position mit Kursen auf die Watchlist.</div>'; })()}
      ${table([["Position"], ["Eingesetzt", "r"], ["Wertentwicklung", "r"], ["IZF p. a.", "r"], ["TWR gesamt", "r"], ["TWR p. a.", "r"]], rows)}`);
  }
  async do_bench_go() {
    const ov = Array.from(this.shadowRoot.querySelectorAll(".overlay")).pop();
    const sel = ov.querySelector("#bench_pos"), out = ov.querySelector("#bench_out");
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_benchmark", data: { position: sel.value } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const pct = (v) => (v === null || v === undefined ? "–" : `${numF(v, 2)} %`);
    out.innerHTML = trHtml(r.prozent === null || r.prozent === undefined
      ? '<div class="muted">Für diesen Vergleich fehlen Kurse (mindestens zwei Kurse nach dem ersten Kauf).</div>'
      : `<div class="muted">Kursentwicklung von ${esc(r.position || "")} vom ${dateDe(r.von)} bis ${dateDe(r.bis)}: ${pct(r.prozent)}${r.prozent_pa != null ? `, ${pct(r.prozent_pa)} pro Jahr` : " (unter einem Monat, keine Jahreszahl)"}.</div>
        ${r.differenz_pa != null ? `<div>Depot (IZF) ${pct(r.depot_irr_prozent)} pro Jahr, Unterschied zum Vergleichswert <span class="${cls(r.differenz_pa)}">${numF(r.differenz_pa, 2)} Prozentpunkte</span>${r.complete === false ? " (Depot nicht vollständig berechenbar)" : ""}.</div>` : '<div class="muted">Die Rendite des Depots ist nicht berechenbar oder der Zeitraum ist zu kurz.</div>'}
        <div class="muted">Der Vergleich ist vereinfacht: Kurs des Vergleichswerts gegen geldgewichtete Rendite des Depots (Einzahlungen zu unterschiedlichen Zeitpunkten). Kein Steuer- oder Anlagerat.</div>`);
  }
  /* Jahresentwicklung (T-011): wie viel vom Wachstum aus eigenem Geld (Sparplan, Zukäufe) und wie viel aus Kursen kommt */
  async do_depot_years() {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_depot_history", data: {} }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const ys = r.years || [];
    const nv = (v, f) => (v === null || v === undefined ? "–" : f(v));
    const rows = ys.map((y) => [String(y.year) + (y.laufend ? " (laufend)" : ""), eur(y.eingezahlt), eur(y.davon_sparplan), eur(y.erloes), eur(y.ausschuettungen), nv(y.wert_ende, eur),
      nv(y.wertzuwachs, (v) => `<span class="${cls(v)}">${eur(v)}</span>`)]);
    this.showInfo("Depotentwicklung je Jahr", `<div class="muted">Je Jahr: Einzahlungen (Käufe inkl. Gebühren, davon aus Sparplänen), Erlöse aus Verkäufen, Ausschüttungen (netto), Wert zum Jahresende und der Wertzuwachs durch Kurse = Wert Ende − Wert Anfang − Einzahlungen + Erlöse. Ausschüttungen stehen zusätzlich. So siehst du, wie viel des Wachstums von deinem eigenen Geld und wie viel von den Kursen kommt. „–“: für das Jahr fehlt ein Kurs (es wird nie 0 angenommen). Basis sind alle erfassten Buchungen, nicht der Stichtag der Gewinnrechnung.</div>
      ${ys.length ? table([["Jahr"], ["Eingezahlt", "r"], ["davon Sparplan", "r"], ["Erlöse", "r"], ["Ausschüttungen", "r"], ["Wert Jahresende", "r"], ["Wertzuwachs durch Kurse", "r"]], rows) : '<div class="muted">Noch keine Buchungen.</div>'}`);
  }
  /* Wiederkehrende Zahlungen erkennen (T-017) und Hinweise zu Fixposten (T-018): nur Vorschläge und Meldungen, nichts wird geändert */
  async do_recurring_open() {
    let a, v;
    try {
      a = await this._hass.callWS({ type: "finanzcheck/call", service: "get_item_alerts", data: {} });
      v = await this._hass.callWS({ type: "finanzcheck/call", service: "suggest_fixed_items", data: {} });
    } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    const alerts = ((a && a.response) || a || {}).hinweise || [], sugg = ((v && v.response) || v || {}).vorschlaege || [];
    this._recurring = sugg;
    const RH = { monthly: "monatlich", quarterly: "vierteljährlich", yearly: "jährlich" };
    const aKind = { amount_changed: "Betrag geändert", missing: "Zahlung ausgeblieben", notice: "Kündigungsfrist", unexpected: "Unerwartete Zahlung", contract_expired: "Vertrag abgelaufen" };
    const aText = (x) => (x.kind === "amount_changed" ? `${dateDe(x.date)}: geplant ${eur(x.planned)}, gebucht ${eur(x.paid)} (${x.diff_percent > 0 ? "+" : ""}${numF(x.diff_percent, 1)} %)`
      : x.kind === "notice" ? `Vertragsende ${dateDe(x.contract_end)}, Kündigung bis ${dateDe(x.deadline)} (${x.days_left >= 0 ? `noch ${x.days_left} Tage` : `seit ${-x.days_left} Tagen verstrichen`})`
      : x.kind === "contract_expired" ? `Vertragsende ${dateDe(x.contract_end)}: Posten beenden?`
      : x.kind === "unexpected" ? `${dateDe(x.date)}: ${eur(x.paid)} gebucht, aber in diesem Monat nicht fällig`
      : `Fällig im ${esc(x.month)} (${dateDe(x.due)}), geplant ${eur(x.planned)}, nichts gebucht`);
    const aRows = alerts.map((x) => [esc(x.name || ""), aKind[x.kind] || x.kind, aText(x), x.kind === "contract_expired" ? this.ceButtons(x.item) : ""]);
    const sRows = sugg.map((x, i) => [esc(x.name), esc(RH[x.rhythm] || x.rhythm), eur(x.amount_median), `${x.count}×, zuletzt ${dateDe(x.last)}`, x.category ? esc(this.catName(x.category)) : "–", btn("Als Posten anlegen", "recurring-item", { id: String(i) }, "p")]);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo("Wiederkehrende Zahlungen und Hinweise", `<h3>Hinweise zu deinen Fixposten</h3>
      ${alerts.length ? table([["Posten"], ["Hinweis"], ["Einzelheiten"], ["", "act"]], aRows) : '<div class="muted">Keine Auffälligkeiten: keine geänderten Beträge (mehr als 5 %) und keine ausgebliebenen Zahlungen.</div>'}
      <h3>Erkannte wiederkehrende Zahlungen (noch kein Fixposten)</h3>
      <div class="muted">Gefunden in deinen Umsätzen ohne Fixposten: gleiche Gegenseite, ähnlicher Betrag (±7,5 %), regelmäßiger Abstand (monatlich und vierteljährlich ab 3, jährlich ab 2 Zahlungen) und noch nicht beendet. Es sind nur Vorschläge: „Als Posten anlegen“ öffnet das Formular zum Prüfen, bestehende Umsätze und Kategorien werden nicht verändert.</div>
      ${sugg.length ? table([["Gegenseite"], ["Rhythmus"], ["Betrag", "r"], ["Gefunden"], ["Kategorie"], ["", "act"]], sRows) : '<div class="muted">Keine Vorschläge.</div>'}`);
  }
  /* Abgelaufenes Vertragsende (T-140): beenden oder ignorieren */
  ceButtons(id) { return btn("Zum Vertragsende beenden", "ce-end", { id }, "p") + btn("Ignorieren", "ce-ignore", { id }); }
  async do_ce_end(id) {
    const it = this.D.items[id], a = (this.D.contract_expired || []).find((x) => x.item === id), ym = a?.end_month || "";
    if (!it || !ask(`Posten „${it.name}“ zum Vertragsende (${ym ? ym.slice(5) + "/" + ym.slice(0, 4) : "?"}) beenden? Der Plan endet damit nach diesem Monat (Monat, Prognose, Kalender). Gebuchte Umsätze, auch eine Einmalzahlung zum Vertragsende, bleiben dem Posten zugeordnet. Im Posten lässt sich das Ende wieder entfernen.`)) return;
    try { await this.call("end_item_at_contract_end", { id }); this.toast("Posten beendet"); } catch (e) { return; }
    if (this.shadowRoot.querySelector(".overlay")) this.do_recurring_open();
  }
  async do_ce_ignore(id) {
    try { await this.call("ignore_contract_end", { id }); this.toast("Hinweis ausgeblendet"); } catch (e) { return; }
    if (this.shadowRoot.querySelector(".overlay")) this.do_recurring_open();
  }
  do_recurring_item(i) {
    const x = (this._recurring || [])[Number(i)]; if (!x) return;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    const from = String(x.first).slice(0, 7);
    this.itemNewForm({ sign: x.sign, name: x.name, category: x.category, amountPre: x.amount_median, due_day: x.day, rhythm: x.every === 1 ? { every: 1 } : { every: x.every, from } });
  }
  /* Budgets je Kategorie (T-020) mit Übertrag (T-021): Soll/Ist, Rest, Ampel ab 80 % und 100 %, Verlauf der letzten 12 Monate */
  async do_budgets_open() {
    const month = this._month || ymNow();
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_budgets", data: { month } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const list = r.budgets || [];
    const LV = { ok: ["in Ordnung", "good"], warn: ["ab 80 % verbraucht", "warn"], over: ["überschritten", "bad"] };
    const spark = (h) => {
      const mx = Math.max(1, ...h.map((x) => Math.max(x.spent, x.available || 0)));
      return `<svg viewBox="0 0 ${h.length * 8} 24" width="${h.length * 8}" height="24" role="img">${h.map((x, i) => `<rect x="${i * 8 + 1}" y="${(24 - (x.spent / mx) * 22).toFixed(1)}" width="6" height="${((x.spent / mx) * 22).toFixed(1)}" fill="${x.available != null && x.spent > x.available ? "var(--error-color,#c62828)" : "var(--primary-color)"}"><title>${esc(x.month)}: ${esc(eur(x.spent))}${x.available != null ? ` / ${esc(eur(x.available))}` : ""}</title></rect>`).join("")}</svg>`;
    };
    const rows = list.map((b) => [esc(b.name), eur(b.budget), b.carry ? eur(b.carry_in) : "–", eur(b.available), eur(b.spent), `<span class="${cls(b.remaining)}">${eur(b.remaining)}</span>`,
      b.percent == null ? "–" : `${numF(b.percent, 0)} %`, `<span class="${LV[b.level][1]}">${esc(LV[b.level][0])}</span>`, spark(b.history),
      btn("Ändern", "budget-set", { id: b.id }) + btn("Entfernen", "budget-del", { id: b.id }, "d")]);
    const free = Object.entries(this.D.categories).filter(([id, c]) => !c.archived && c.direction !== "income" && !list.some((b) => b.id === id)).sort((a, b) => a[1].name.localeCompare(b[1].name));
    this._budgetFree = free.map(([id]) => id);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo(`Budgets ${month}`, `<div class="muted">Monatsbudget je Ausgaben-Kategorie. „Ausgegeben“ ist die Summe der Ausgaben der Kategorie im Monat (Erstattungen mindern, Umbuchungen zählen nicht). Mit Übertrag wird nicht Verbrauchtes in den Folgemonat übernommen; eine Überschreitung wird nicht vom Folgemonat abgezogen. Ab 80 % steht „ab 80 % verbraucht“, über 100 % „überschritten“. Das Diagramm zeigt die Ausgaben der letzten 12 Monate (rot = über dem verfügbaren Budget). Der Monat folgt der Auswahl oben.</div>
      ${list.length ? table([["Kategorie"], ["Budget", "r"], ["Übertrag", "r"], ["Verfügbar", "r"], ["Ausgegeben", "r"], ["Verbleibend", "r"], ["%", "r"], ["Ampel"], ["12 Monate"], ["", "act"]], rows) : '<div class="muted">Noch keine Budgets.</div>'}
      <h3>Budget für eine weitere Kategorie</h3><div>${free.slice(0, 40).map(([id, c]) => btn(c.name, "budget-set", { id })).join(" ") || '<span class="muted">Alle Kategorien haben ein Budget.</span>'}</div>`);
  }
  do_budget_set(id) {
    const c = this.D.categories[id]; if (!c) return;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.openForm({ title: `Budget: ${c.name}`, note: "Monatsbudget für diese Kategorie. Mit Übertrag wird Nicht-Verbrauchtes in den Folgemonat übernommen.", fields: [
      { n: "amount", l: `Betrag pro Monat (${CUR})`, t: "number", v: c.budget ?? "", r: true }, { n: "carry", l: "Nicht Verbrauchtes in den Folgemonat übertragen", t: "check", v: !!c.budget_carry },
      { n: "from", l: "Gilt ab Monat", t: "month", v: c.budget_from || ymNow() }],
    onSubmit: (v) => this.call("set_budget", { category: id, amount: Number(v.amount), carry: v.carry !== false && !!v.carry, ...(v.from ? { from: v.from } : {}) }).then(() => this.do_budgets_open()),
    onCancel: () => this.do_budgets_open() });
  }
  do_budget_del(id) {
    if (!ask("Budget dieser Kategorie wirklich entfernen?")) return;
    this.call("set_budget", { category: id, amount: 0 }).then(() => this.do_budgets_open()).catch(() => {});
  }
  /* Kalender der Fixposten (T-019), Monatsprognose und ungewöhnliche Ausgaben (T-022): nur Anzeige */
  async do_outlook_open(id, el, monthArg) {
    const month = monthArg || this._outlookMonth || this._month || ymNow();
    this._outlookMonth = month;
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_outlook", data: { month } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const c = r.calendar || { rows: [] }, f = r.forecast || {}, out = r.outliers || [];
    const ST = { paid: ["bezahlt", "good"], open: ["offen", "muted"], overdue: ["überfällig", "bad"] };
    const rows = (c.rows || []).map((x) => [dateDe(x.date), esc(x.name || ""), x.income ? "Einnahme" : "Ausgabe", eur(x.amount), `<span class="${ST[x.state][1]}">${esc(ST[x.state][0])}</span>`]);
    const fk = { actual: "Tatsächliche Ausgaben", forecast: "Prognose Monatsausgaben", planned: "Geplante Fixposten" }[f.kind] || "Prognose";
    const shift = (d) => { const [y, m] = month.split("-").map(Number); const t = y * 12 + m - 1 + d; return `${Math.floor(t / 12)}-${String(t % 12 + 1).padStart(2, "0")}`; };
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    const ov = this.showInfo(`Kalender und Prognose ${month}`, `<div class="bar">${btn("◀ Vormonat", "outlook-go", { id: shift(-1) })}${btn("Folgemonat ▶", "outlook-go", { id: shift(1) })}</div>
      <h3>Anstehende Zahlungen im Monat</h3>
      ${rows.length ? table([["Fällig"], ["Posten"], ["Art"], ["Betrag", "r"], ["Stand"]], rows) : '<div class="muted">Keine fälligen Fixposten in diesem Monat.</div>'}
      <div class="muted">Ausgaben fällig: ${eur(c.expense_total || 0)}, davon noch offen ${eur(c.expense_open || 0)}. Einnahmen fällig: ${eur(c.income_total || 0)}, davon noch offen ${eur(c.income_open || 0)}.</div>
      <h3>${esc(fk)}</h3>
      ${table([["Bestandteil"], ["Betrag", "r"]], [["Bisher gebucht", eur(f.booked || 0)], ["Noch offene Fixposten", eur(f.open_fixed || 0)], ["Laufende Ausgaben für die Resttage (nach bisherigem Tagesdurchschnitt)", eur(f.variable_rest || 0)], ["Voraussichtlich gesamt", `<b>${eur(f.forecast || 0)}</b>`]])}
      <h3>Ungewöhnlich hohe Ausgaben</h3>
      ${out.length ? table([["Kategorie"], ["Ausgegeben", "r"], ["Üblich", "r"], ["Schwelle", "r"]], out.map((x) => [esc(x.name), eur(x.spent), eur(x.usual), eur(x.limit)])) : '<div class="muted">Keine Auffälligkeiten (geprüft werden Kategorien mit mindestens 4 Vormonaten mit Ausgaben).</div>'}
      <div class="muted">Auffällig heißt: Ausgaben der Kategorie liegen über Durchschnitt + 2 Standardabweichungen der bis zu 6 Vormonate, mindestens 30 % und 10 € darüber. Die Prognose ist eine Hochrechnung, keine Zusage.</div>`);
  }
  do_outlook_go(id) { this.do_outlook_open(null, null, id); }
  do_booking_tax(id) { this.do_tax_booking(id); }
  /* Jahresanalyse (T-039): Monate, Fixkostenanteil, Hochrechnung, Kategorien; Export der steuerrelevanten Umsätze als CSV */
  async do_year_open(id, el, yearArg) {
    const year = Number(yearArg || this._yearSel || new Date().getFullYear());
    this._yearSel = year;
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_year_analysis", data: { year } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const pj = r.projection;
    const mrows = (r.months || []).map((m) => [esc(m.month), eur(m.income), eur(m.expense), `<span class="${cls(m.balance)}">${eur(m.balance)}</span>`]);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo(`Jahresanalyse ${year}`, `<div class="bar">${btn("◀ Vorjahr", "year-go", { id: String(year - 1) })}${btn("Folgejahr ▶", "year-go", { id: String(year + 1) })}${btn("Steuerjahr öffnen", "year-tax", { id: String(year) })}</div>
      ${table([["Kennzahl"], ["Betrag", "r"]], [["Einnahmen", eur(r.income || 0)], ["Ausgaben", eur(r.expense || 0)], ["Saldo", `<span class="${cls(r.balance || 0)}">${eur(r.balance || 0)}</span>`],
        ["Davon Fixposten", eur(r.fixed || 0)], ["Davon laufende Ausgaben", eur(r.variable || 0)], ["Fixkostenanteil an den Ausgaben", r.fixed_share == null ? "–" : `${numF(r.fixed_share, 1)} %`],
        ...(pj ? [[r.complete ? "Jahr abgeschlossen" : "Hochrechnung Ausgaben auf das ganze Jahr", eur(pj.expense)], [r.complete ? "Saldo" : "Hochrechnung Saldo auf das ganze Jahr", eur(pj.balance)]] : []),
        ["Steuerjahr: markierte Ausgaben (Anzahl)", String((r.tax || {}).count || 0)], ["Steuerjahr: Brutto", eur((r.tax || {}).gross || 0)], ["Steuerjahr: absetzbar", eur((r.tax || {}).deductible || 0)]])}
      <h3>Je Monat</h3>${table([["Monat"], ["Einnahmen", "r"], ["Ausgaben", "r"], ["Saldo", "r"]], mrows)}
      <h3>Ausgaben je Kategorie</h3>${table([["Kategorie"], ["Betrag", "r"]], (r.categories || []).slice(0, 15).map((c) => [esc(c.name), eur(c.amount)]))}
      <div class="muted">Umbuchungen zählen nicht. Die Hochrechnung rechnet die bisherigen Werte nach der vergangenen Zeit des Jahres auf zwölf Monate hoch und ist bei starken Schwankungen (Einmalzahlungen) nur eine grobe Schätzung. Das Steuerjahr (eigener Reiter) wertet die markierten Ausgaben aus; die Beurteilung, was steuerlich zählt, liegt bei dir.</div>`);
  }
  do_year_go(id) { this.do_year_open(null, null, id); }
  do_year_tax(id) {  // Steuerjahr dieses Jahres im eigenen Reiter öffnen
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this._taxYear = Number(id); this._tax = null; this._tab = "tax"; this.render(); this.taxFetch().then(() => this.render());
  }

  /* ---------- Steuerjahr (T-115, T-116): Steuerarten, Zuordnung, Einzelmarkierung, Auswertung, Export ---------- */
  taxTypeName(id) { return ((this.D.tax?.types || []).find((x) => x.id === id) || {}).name || id; }
  taxYearSel() { return this._taxYear || (this._taxYear = new Date().getFullYear() - 1); }
  async taxFetch() {
    const year = this.taxYearSel();
    try {
      const r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_tax_report", data: { year } });
      this._tax = { ...((r && r.response) || r || {}), year };
    } catch (e) { this._tax = null; this.toast(e.message || "Fehlgeschlagen", true); }
  }
  taxShare(v) { return `${numF(v, 2)} %`; }
  tab_tax() {
    const year = this.taxYearSel(), r = this._tax && this._tax.year === year ? this._tax : null;
    const bar = `<div class="bar">${btn("◀ Vorjahr", "tax-go", { id: String(year - 1) })}<label>Jahr <input type="number" min="2000" max="2100" data-act="tax-year" value="${year}" style="width:90px"></label>${btn("Folgejahr ▶", "tax-go", { id: String(year + 1) })}
      ${btn("Als PDF exportieren", "tax-export", { id: "pdf" }, "p")}${btn("Als CSV exportieren", "tax-export", { id: "csv" })}${btn("Steuerarten …", "tax-types")}${btn("Zuordnungen …", "tax-links")}</div>`;
    if (!r) return `<h2>Steuerjahr</h2>${bar}<div class="muted">Lade …</div>`;
    const types = r.types || [];
    const sum = types.map((g) => [esc(g.name), String(g.count), eur(g.gross), g.share == null ? "–" : this.taxShare(g.share), eur(g.deductible)]);
    sum.push({ cells: ["Gesamt", String(r.count || 0), eur(r.gross || 0), r.gross ? this.taxShare((r.deductible / r.gross) * 100) : "–", eur(r.deductible || 0)], cls: "sum" });
    const SRC = { manual: "Einzelmarkierung", item: "Posten", category: "Kategorie" };
    const detail = types.map((g) => `<h3>${esc(g.name)}</h3><div class="muted">Anzahl ${g.count}, Brutto ${eur(g.gross)}, absetzbar ${eur(g.deductible)}</div>
      ${table([["Datum"], ["Gegenseite", "cut"], ["Verwendungszweck", "cut cutw"], ["Brutto", "r"], ["Anteil", "r"], ["Absetzbar", "r"], ["Beleghinweis", "cut"], ["Vertragsnummer", "cut"], ["Herkunft"], ["", "act"]],
        g.entries.map((e) => [dateDe(e.date), esc(e.counterparty), esc(e.purpose), eur(e.gross), this.taxShare(e.share) + (e.share_own ? '<span class="chip" title="Eigener Anteil an diesem Umsatz">einzeln</span>' : ""), eur(e.deductible),
          esc(e.note), esc(e.contract || ""), `<span class="chip">${esc(SRC[e.source] || e.source)}</span>`, btn("Bearbeiten", "tax-booking", { id: e.booking })]), null, { big: `tax_${g.id}` })}`).join("");
    const cand = (r.candidates || []).map((c) => [dateDe(c.date), esc(c.counterparty), esc(c.purpose), eur(c.gross), esc(this.taxTypeName(c.suggest)), btn("Markieren", "tax-mark", { id: c.booking, type: c.suggest }) + btn("Bearbeiten", "tax-booking", { id: c.booking })]);
    const miss = (r.missing || []).map((m) => [esc(m.type_name), esc(m.name), dateDe(m.last_date), eur(m.gross)]);
    return `<h2>Steuerjahr</h2>${bar}
      <div class="muted">Ausgaben, die einer Steuerart zugeordnet sind (Posten oder Kategorie unter „Zuordnungen“) oder von Hand markiert wurden (Reiter Umsätze, Knopf „Steuer“). Maßgeblich ist das Buchungsdatum (Zahlungstag). Nur Ausgaben, nur die Gesamtsumme des Haushalts; Umbuchungen zählen nicht. Der absetzbare Betrag ist Brutto mal Anteil, je Buchung auf Cent gerundet. Keine Steuerberechnung und keine Prüfung, ob etwas absetzbar ist: das beurteilst du.</div>
      <h3>Übersicht ${year}</h3>${table([["Steuerart"], ["Anzahl", "r"], ["Brutto", "r"], ["Anteil", "r"], ["Absetzbar", "r"]], sum)}
      ${detail}
      <h3>Hinweis: Ausgaben, die nach einer Steuerart aussehen, aber nicht markiert sind</h3>
      ${cand.length ? table([["Datum"], ["Gegenseite", "cut"], ["Verwendungszweck", "cut cutw"], ["Betrag", "r"], ["Vorschlag"], ["", "act"]], cand, null, { big: "tax_cand" }) + ((r.candidates_total || 0) > cand.length ? `<div class="muted">Angezeigt werden die ersten ${cand.length} von ${r.candidates_total}.</div>` : "") : '<div class="muted">Keine Kandidaten gefunden.</div>'}
      <h3>Hinweis: im Vorjahr gezahlt, in diesem Jahr keine Buchung</h3>
      ${miss.length ? table([["Steuerart"], ["Posten oder Gegenseite", "cut"], ["Letzte Zahlung im Vorjahr"], ["Betrag im Vorjahr", "r"]], miss, null, { big: "tax_miss" }) : '<div class="muted">Keine Auffälligkeiten.</div>'}`;
  }
  do_tax_go(id) { this._taxYear = Number(id); this._tax = null; this.render(); this.taxFetch().then(() => this.render()); }
  async do_tax_export(id) {
    const year = this.taxYearSel();
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "export_tax_year", data: { year, format: id } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    if (!r.rows) { this.toast("Keine Buchungen mit Steuerart in diesem Jahr", true); return; }
    let blob;
    if (id === "pdf") { const bin = atob(r.pdf || ""), arr = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i); blob = new Blob([arr], { type: "application/pdf" }); }
    else blob = new Blob(["﻿" + (r.csv || "")], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = r.filename || `steuerjahr_${year}.${id}`; a.click(); URL.revokeObjectURL(url);
    this.toast(`${r.rows} Buchungen exportiert`);
  }
  do_tax_mark(id, el) { this.call("set_booking_tax", { id, mode: "type", type: el.dataset.type }).then(() => this.toast("Markiert")).catch(() => {}); }
  do_tax_booking(id) {
    const b = this.D.bookings[id]; if (!b) return;
    const cur = b.tax_off ? "off" : b.tax_type ? "t:" + b.tax_type : "auto";
    const eff = b.tax_eff ? `Wirksam: ${this.taxTypeName(b.tax_eff.type)}, Anteil ${this.taxShare(b.tax_eff.share)}.` : "Zurzeit keine Steuerart.";
    this.openForm({ title: `Steuerjahr: ${b.counterparty || b.purpose || "Umsatz"}`,
      note: `${eff} „Automatisch“ gilt die Zuordnung von Posten oder Kategorie. Eine Einzelmarkierung bleibt bei „Regeln neu anwenden“ erhalten. Nur Ausgaben zählen.`, fields: [
        { n: "sel", l: "Steuerart", t: "select", o: [["auto", "Automatisch (nach Zuordnung)"], ["off", "Keine Steuerart (auch bei Zuordnung)"], ...(this.D.tax?.types || []).map((x) => ["t:" + x.id, x.name])], v: cur },
        { n: "share", l: "Anteil absetzbar in % (nur dieser Umsatz)", t: "number", v: b.tax_share ?? "", h: "Leer = Anteil der Zuordnung, sonst 100. Der Wert hier hat Vorrang." },
        { n: "note", l: "Beleghinweis", v: b.tax_note || "", h: "Freitext, z. B. Beleg vorhanden und Ablageort. Es wird keine Datei gespeichert." }],
      onSubmit: async (v) => {
        const mode = v.sel.startsWith("t:") ? "type" : v.sel;
        await this.call("set_booking_tax", { id, mode, ...(mode === "type" ? { type: v.sel.slice(2) } : {}), share: v.share === "" ? null : Number(v.share), note: v.note });
        this.toast("Gespeichert");
      } });
  }
  taxTypesDialog() {
    const T = this.D.tax || { types: [], links: [] };
    const use = (id) => { const l = T.links.filter((x) => x.type === id).length, n = Object.values(this.D.bookings).filter((b) => b.tax_type === id).length; return [l, n]; };
    const rows = T.types.map((x) => { const [l, n] = use(x.id); return [esc(x.name), `${l} Zuordnungen, ${n} Umsätze`, btn("Umbenennen", "tax-type-edit", { id: x.id }) + btn("Löschen", "tax-type-del", { id: x.id }, "d")]; });
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo("Steuerarten", `<div class="bar">${btn("Neue Steuerart", "tax-type-new", {}, "p")}</div>${table([["Steuerart"], ["Verwendung"], ["", "act"]], rows)}
      <div class="muted">Die Liste ist vorbelegt und frei änderbar; sie hängt nicht an den Ausgaben-Kategorien. Eine Steuerart lässt sich erst löschen, wenn keine Zuordnung und kein markierter Umsatz mehr daran hängt.</div>`);
  }
  do_tax_types() { this.taxTypesDialog(); }
  do_tax_type_new() { this.openForm({ title: "Neue Steuerart", fields: [{ n: "name", l: "Name", r: true }], onSubmit: async (v) => { await this.call("save_tax_type", { name: v.name }); this.taxTypesDialog(); } }); }
  do_tax_type_edit(id) { this.openForm({ title: "Steuerart umbenennen", fields: [{ n: "name", l: "Name", r: true, v: this.taxTypeName(id) }], onSubmit: async (v) => { await this.call("save_tax_type", { id, name: v.name }); this.taxTypesDialog(); } }); }
  async do_tax_type_del(id) {
    if (!ask("Diese Steuerart löschen?")) return;
    try { await this.call("delete_tax_type", { id }); this.taxTypesDialog(); } catch (e) { /* Toast kam schon */ }
  }
  taxLinksDialog() {
    const T = this.D.tax || { types: [], links: [] };
    const rows = T.links.map((x) => [x.kind === "item" ? "Posten" : "Kategorie", esc(x.name), esc(this.taxTypeName(x.type)), this.taxShare(x.share),
      btn("Ändern", "tax-link-edit", { id: x.kind + ":" + x.target }) + btn("Entfernen", "tax-link-del", { id: x.kind + ":" + x.target }, "d")]);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo("Zuordnungen zu Steuerarten", `<div class="bar">${btn("Neue Zuordnung", "tax-link-new", {}, "p")}</div>${table([["Art"], ["Name", "cut"], ["Steuerart"], ["Anteil", "r"], ["", "act"]], rows)}
      <div class="muted">Alle Ausgaben eines Postens oder einer Kategorie (auch künftige) gehören dann zur Steuerart. Gilt für alle Jahre. Ein Posten hat Vorrang vor seiner Kategorie, eine Einzelmarkierung am Umsatz vor beidem. Der Anteil absetzbar gilt für alle diese Umsätze, außer ein Umsatz hat einen eigenen Anteil.</div>`);
  }
  do_tax_links() { this.taxLinksDialog(); }
  taxLinkForm(pre) {
    const T = this.D.tax || { types: [] }, edit = !!pre;
    const typeOpts = T.types.map((x) => [x.id, x.name]);
    const itemOpts = Object.entries(this.D.items).filter(([, i]) => !i.archived).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, i]) => [id, i.name]);
    const catOpts = Object.entries(this.D.categories).filter(([, c]) => !c.archived && c.direction !== "income").sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, c]) => [id, c.name]);
    const fields = edit ? [] : [{ n: "kind", l: "Zuordnen", t: "select", o: [["item", "Ein Posten"], ["category", "Eine Kategorie"]], v: "item" },
      { n: "item", l: "Posten", t: "select", o: itemOpts, w: ["kind", "item"] }, { n: "category", l: "Kategorie", t: "select", o: catOpts, w: ["kind", "category"] }];
    this.openForm({ title: edit ? `Zuordnung ändern: ${pre.name}` : "Neue Zuordnung", fields: [...fields, { n: "type", l: "Steuerart", t: "select", o: typeOpts, v: pre ? pre.type : "" },
      { n: "share", l: "Anteil absetzbar in %", t: "number", v: pre ? pre.share : 100, h: "0 bis 100, Standard 100 (z. B. 50 bei Telefon zur Hälfte beruflich)" }],
    onSubmit: async (v) => {
      const kind = edit ? pre.kind : v.kind, target = edit ? pre.target : v[v.kind];
      if (!target) throw new Error(kind === "item" ? "Bitte einen Posten wählen" : "Bitte eine Kategorie wählen");
      await this.call("set_tax_link", { kind, target, type: v.type, share: v.share === "" ? 100 : Number(v.share) });
      this.toast("Zuordnung gespeichert"); this.taxLinksDialog();
    } });
  }
  do_tax_link_new() { this.taxLinkForm(null); }
  do_tax_link_edit(id) { const [kind, target] = id.split(":"); const l = (this.D.tax?.links || []).find((x) => x.kind === kind && x.target === target); if (l) this.taxLinkForm(l); }
  async do_tax_link_del(id) {
    const [kind, target] = id.split(":");
    if (!ask("Diese Zuordnung entfernen? Die Umsätze verlieren die Steuerart (Einzelmarkierungen bleiben).")) return;
    try { await this.call("set_tax_link", { kind, target, type: "" }); this.taxLinksDialog(); } catch (e) { /* Toast kam schon */ }
  }
  /* Aufteilung nach Anlageklasse, Depot und Anbieter und Kursalarme (T-038) */
  async do_alloc_open() {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_allocation", data: {} }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const tbl = (title, list) => `<h3>${esc(title)}</h3>${(list || []).length ? table([["Name"], ["Wert", "r"], ["Anteil", "r"]], list.map((x) => [esc(x.label), eur(x.value), x.percent == null ? "–" : `${numF(x.percent, 1)} %`])) : '<div class="muted">Keine Positionen mit Wert.</div>'}`;
    const al = (r.alerts || []).map((x) => [esc(x.name), x.kind === "low" ? "Untergrenze erreicht" : "Obergrenze erreicht", numF(x.price, 4), numF(x.limit, 4), dateDe(x.date)]);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo("Aufteilung und Kursalarme", `<div class="muted">Gesamtwert ${eur(r.total || 0)}. Die Anlageklasse trägst du an der Position ein (Bearbeiten), den Anbieter nimmst du aus der Bank des Depots. Kursalarme stellst du ebenfalls an der Position ein; sie gelten für den zuletzt bekannten Kurs und stehen auch als Sensor „Kursalarme ausgelöst“ zur Verfügung.</div>
      ${tbl("Nach Anlageklasse", r.asset_class)}${tbl("Nach Depot", r.depot)}${tbl("Nach Anbieter", r.provider)}
      <h3>Kursalarme</h3>${al.length ? table([["Position"], ["Alarm"], ["Kurs", "r"], ["Grenze", "r"], ["Kurs vom"]], al) : '<div class="muted">Kein Alarm ausgelöst.</div>'}`);
  }
  do_dist_new(id) {
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.openForm({ title: "Ausschüttung erfassen", note: "Nettobetrag, der auf dem Konto ankam. Ändert weder Bestand noch Einstand, zählt aber in Verlauf und Wertentwicklung der Position.", fields: [
      { n: "date", l: "Zahltag", t: "date", v: todayIso(), r: true }, { n: "amount", l: `Nettobetrag (${CUR})`, t: "number", r: true },
      { n: "tax", l: `Abgeführte Steuern (${CUR}, nur Info)`, t: "number" }, { n: "note", l: "Notiz" }],
    onSubmit: (v) => this.call("add_distribution", { position: id, date: v.date, amount: Number(v.amount), ...(v.tax !== "" ? { tax: Number(v.tax) } : {}), note: v.note }).then(() => this.do_pos_history(id)) });
  }
  do_dist_del(id, el) {
    const pos = el && el.dataset ? el.dataset.pos : null;
    if (!ask("Diese Ausschüttung wirklich löschen?")) return;
    this.call("delete_distribution", { position: pos, id }).then(() => this.do_pos_history(pos)).catch(() => {});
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
  accForm(id, after = null) {
    const a = id ? this.D.accounts[id] : null;
    this.openForm({ title: a ? "Konto bearbeiten" : "Neues Konto", fields: [
      { n: "name", l: "Bezeichnung", v: a?.name, r: true }, { n: "bank", l: "Bank", v: a?.bank || "" }, { n: "number", l: "Kontonummer / IBAN", v: a?.number || "" },
      { n: "owner", l: "Inhaber", v: a?.owner || "" }, { n: "kind", l: "Art (z. B. Sparkonto, Bargeld, Immobilie, Bausparvertrag, Darlehen)", v: a?.kind || "" },
      { n: "liability", l: "Verbindlichkeit (Schuld, zählt in der Summe negativ)", t: "check", v: !!a?.liability },
      { n: "rate", l: `Monatliche Sparrate (${CUR}, erhöht den Stand zum Monatswechsel automatisch)`, t: "number", v: a?.rate ?? "" }, { n: "cap", l: `Höchstsaldo (${CUR}, z. B. Bausparsumme)`, t: "number", v: a?.cap ?? "" },
      { n: "interest", l: "Zinssatz in % pro Jahr (Guthaben, monatlich auf den Stand gebucht, nicht bei Schulden)", t: "number", v: a?.interest ?? "" },
      ...(a ? [] : [{ n: "balance", l: `Aktueller Stand (${CUR})`, t: "number" }, { n: "date", l: "Stand vom", t: "date", v: todayIso() }])],
    onSubmit: (v) => this.call(a ? "update_account" : "add_account", { ...(a ? { id } : {}), name: v.name, ...(v.bank ? { bank: v.bank } : {}), ...(v.number ? { number: v.number } : {}),
      ...(v.owner ? { owner: v.owner } : {}), ...(v.kind ? { kind: v.kind } : {}), liability: !!v.liability, ...(a || v.rate !== "" ? { rate: v.rate === "" ? null : Number(v.rate) } : {}), ...(a || v.cap !== "" ? { cap: v.cap === "" ? null : Number(v.cap) } : {}), ...(a || v.interest !== "" ? { interest: v.interest === "" ? null : Number(v.interest) } : {}), ...(!a && v.balance !== "" ? { balance: Number(v.balance), date: v.date } : {}) }).then((res) => { if (after) after(((res && res.response) || res || {}).id); }) });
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
    this.showInfo(`Verlauf: ${a.name}`, table([["Datum"], ["Stand", "r"], ["", "act"]], [...a.history].reverse().map((h) => [dateDe(h.date), eur(h.balance), `<button class="b d" data-act="bal-del" data-id="${id}" data-date="${h.date}">Löschen</button>`])));
  }
  do_bal_del(id, el) { /* wird in _onClick über dataset.date erreicht */ }

  /* ---------- Aktionen: Kontoauszug-Upload (PDF oder CSV) ---------- */
  do_upload_pdf() {
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".pdf,.csv,.txt,.xml,.sta,.mt940,.940,application/pdf,text/csv,text/xml"; inp.multiple = true;
    inp.addEventListener("change", () => this.uploadFiles(Array.from(inp.files || [])));
    inp.click();
  }
  async postUpload(files, extra = {}) {
    const fd = new FormData();
    for (const f of files) fd.append("file", f, f.name);
    fd.append("replace", "1");  // ein neuer Upload ersetzt die wartende Importdatei, er ergänzt sie nicht (T-114)
    for (const [k, v] of Object.entries(extra)) fd.append(k, v);
    const resp = await this.uploadRequest({ method: "POST", body: fd });
    return resp.json();
  }
  async uploadRequest(opts) {
    return this._hass.fetchWithAuth
      ? this._hass.fetchWithAuth("/api/finanzcheck/upload", opts)
      : fetch("/api/finanzcheck/upload", { ...opts, headers: { Authorization: `Bearer ${this._hass.auth.data.access_token}` } });
  }
  /* Importfenster ohne Import geschlossen: die wartende Importdatei des Uploads wird verworfen (T-114) */
  async discardUpload() {
    if (!this._upOwn) return;
    this._upOwn = false; this._up = null; this._dry = null;
    try { await this.uploadRequest({ method: "DELETE" }); } catch (e) { /* der nächste Upload ersetzt die Datei ohnehin */ }
  }
  async uploadFiles(files) {
    if (!files.length) return;
    const pdfs = files.filter((f) => /\.pdf$/i.test(f.name || ""));
    if (pdfs.length && pdfs.length < files.length) { this.toast("Bitte entweder nur PDF- oder nur CSV-Dateien wählen", true); return; }
    if (!pdfs.length) {
      const struct = files.filter((f) => /\.(xml|sta|mt940|940|swi)$/i.test(f.name || ""));
      if (struct.length && struct.length < files.length) { this.toast("Bitte entweder nur CAMT-/MT940-Dateien oder nur CSV-Dateien wählen", true); return; }
      if (!struct.length) return this.uploadCsv(files);
      this.toast("Kontoauszug (CAMT.053/MT940) wird gelesen und geprüft …");
      let rs;
      try { rs = await this.postUpload(files); } catch (e) { this.toast(e.message || "Upload fehlgeschlagen", true); return; }
      return this.finishUpload(rs);
    }
    this.toast("Kontoauszug wird gelesen und geprüft …");
    let r;
    try { r = await this.postUpload(files); } catch (e) { this.toast(e.message || "Upload fehlgeschlagen", true); return; }
    return this.finishUpload(r);
  }
  async finishUpload(r) {
    const list = (items) => (items && items.length ? `<ul>${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "");
    const flag = (v, bad) => (v === null || v === undefined ? "nicht geprüft" : v ? "ok" : bad);
    const st = table([["Datei", "cut cutw"], ["Zeitraum"], ["Umsätze", "r"], ["Saldo"], ["Anschluss"]],
      (r.statements || []).map((s) => [esc(String(s.datei).slice(0, 36)), `${dateDe(s.von)} – ${dateDe(s.bis)}`, String(s.anzahl), flag(s.saldo_ok, "ABWEICHUNG"), flag(s.anschluss_ok, "LÜCKE")]));
    if (!r.ok) {
      this.showInfo("Kontoauszug abgelehnt (nichts gespeichert)", `${r.error ? `<div class="err">${esc(r.error)}</div>` : ""}${list(r.problems)}${r.statements ? st : ""}${this.skippedFilesHtml(r.skipped)}`);
      return;
    }
    this._up = r; this._upOwn = true; this._impAcc = {}; this._impSel = new Set(); this._impBulk = ""; this._impSetBal = null; this._sugCat = {};
    return this.renderImportDry();
  }
  /* Import prüfen: je Datei das Konto wählen oder erkennen lassen (T-081); ohne Konto kein stilles Übernehmen */
  accountOptions(blank) {
    return [["", blank], ...Object.entries(this.D.accounts).filter(([, a]) => !a.archived).map(([aid, a]) => [aid, a.name]), ["__new", "+ Neues Konto anlegen …"]];
  }
  /* Nicht gelesene Dateien (T-087): werden übersprungen und gekennzeichnet, die lesbaren laufen durch */
  skippedFilesHtml(list) {
    if (!list || !list.length) return "";
    return `<div class="err">${list.length} Datei(en) wurden nicht gelesen und übersprungen:</div>${table([["Datei"], ["Status"]], list.map((x) => [esc(String(x.datei).slice(0, 60)), `<span class="chip">übersprungen</span> ${esc(x.grund || "")}`]))}`;
  }
  /* Lücken in der Kontoauszug-Kette (T-113): nur ein Hinweis, die vorhandenen Auszüge sind importiert */
  gapsHtml(list) {
    if (!list || !list.length) return "";
    return `<div class="err">Hinweis: Es fehlt vermutlich ein Auszug (Lücke in der Kette). Die vorhandenen Auszüge wurden importiert. Den fehlenden kannst du später nachimportieren; die Kette schließt sich dann.</div><ul>${list.map((x) => `<li>${esc(String(x.datei || "").slice(0, 60))}: Lücke zwischen ${dateDe(x.von)} und ${dateDe(x.bis)}</li>`).join("")}</ul>`;
  }
  /* Import-Details (T-090): zugeklappter Bereich mit verständlichen Kennzahlen; das rohe JSON nur ganz unten */
  importDetails(r) {
    const L = [["neu", "Neue Umsätze"], ["duplikate", "Bereits vorhanden (übersprungen)"], ["duplikate_kennung", "davon gleiche Kennung"], ["duplikate_umsatz", "davon gleicher Umsatz"],
      ["duplikate_text", "davon gleicher Umsatz, Text anders geschrieben"], ["duplikate_aehnlich", "davon gleicher Tag und Betrag, ähnlicher Text (z. B. anderes Exportformat)"], ["moegliche_dubletten", "Mögliche Dubletten (bitte prüfen)"], ["umbuchungen", "Umbuchungen"],
      ["posten", "Fixposten zugeordnet"], ["manuell_zugeordnet", "Manuelle Einträge zugeordnet"], ["konto_ergaenzt", "Konto bei vorhandenen Umsätzen ergänzt"],
      ["gleich_anderes_konto", "Gleiche Umsätze auf anderem Konto"], ["geloescht_uebersprungen", "Früher gelöschte Umsätze übersprungen"]];
    const rows = L.filter(([k]) => r[k]).map(([k, l]) => [esc(l), String(r[k])]);
    const cats = Object.entries(r.kategorien || {}).map(([k, n]) => [esc(k), String(n)]);
    const skipped = (r.uebersprungen || []).map((x) => [dateDe(x.date), esc(String(x.text || "").slice(0, 40)), eur(x.amount), esc(x.reason || "")]);
    return `<details class="impdet"><summary>Import-Details</summary>
      ${rows.length ? table([["Angabe"], ["Anzahl", "r"]], rows) : '<div class="muted">Keine Angaben.</div>'}
      ${cats.length ? `<h3>Kategorien der neuen Umsätze</h3>${table([["Kategorie"], ["Anzahl", "r"]], cats)}` : ""}
      ${skipped.length ? `<h3>Übersprungene Umsätze</h3>${table([["Datum"], ["Gegenseite"], ["Betrag", "r"], ["Grund"]], skipped)}` : ""}
      ${(r.dateien_uebersprungen || []).length ? `<h3>Nicht gelesene Dateien</h3>${table([["Datei"], ["Grund"]], r.dateien_uebersprungen.map((x) => [esc(String(x.datei).slice(0, 60)), esc(x.grund || "")]))}` : ""}
      ${(r.dateien || []).length ? `<div class="muted">Dateien: ${esc((r.dateien || []).join(", "))}</div>` : ""}
      <details class="impdet"><summary>Technische Angaben</summary><pre>${esc(JSON.stringify(r, null, 1))}</pre></details></details>`;
  }
  async renderImportDry() {
    const r = this._up || {};
    const list = (items) => (items && items.length ? `<ul>${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "");
    const flag = (v, bad) => (v === null || v === undefined ? "nicht geprüft" : v ? "ok" : bad);
    const st = table([["Datei", "cut cutw"], ["Zeitraum"], ["Umsätze", "r"], ["Saldo"], ["Anschluss"]],
      (r.statements || []).map((s) => [esc(String(s.datei).slice(0, 36)), `${dateDe(s.von)} – ${dateDe(s.bis)}`, String(s.anzahl), flag(s.saldo_ok, "ABWEICHUNG"), flag(s.anschluss_ok, "LÜCKE")]));
    let dry = null;
    const fa = {}; for (const [k, v] of Object.entries(this._impAcc || {})) if (v) fa[k] = v;
    try { dry = await this.call("import_bookings", { dry_run: true, set_balances: !!this._impSetBal, ...(Object.keys(fa).length ? { file_accounts: fa } : {}) }); } catch (e) { return; }
    this._dry = dry;
    // T-138: Standard „Kontostand setzen = Ja“, sobald Endsalden mit Konto vorliegen; null = noch nicht entschieden (eine Wahl des Nutzers bleibt erhalten)
    if (this._impSetBal == null && (dry.staende || []).length) this._impSetBal = true;
    const accOpts = this.accountOptions("– bitte Konto wählen –");
    const sel = this._impSel = this._impSel || new Set();
    const bulkOpts = this.accountOptions("– Konto wählen –");
    const bulk = (dry.konten || []).length > 1 ? `<div class="bar"><span class="muted">${sel.size} von ${(dry.konten || []).length} Dateien markiert</span>
      ${btn("Alle", "imp-selall")}${btn("Keine", "imp-selnone")}${btn("Alle ohne Konto", "imp-selmissing")}
      <select data-act="imp-bulk" id="imp_bulk">${bulkOpts.map(([v, l]) => `<option value="${esc(v)}" ${v === (this._impBulk || "") ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>${btn("Konto zuweisen", "imp-assign", {}, "p")}</div>` : "";
    const rows = (dry.konten || []).map((f) => [`<input type="checkbox" data-act="imp-sel" data-file="${esc(f.datei)}" ${sel.has(f.datei) ? "checked" : ""}>`, esc(f.datei || "(Datei)"), String(f.anzahl),
      `<select data-act="imp-acc" data-file="${esc(f.datei)}">${accOpts.map(([v, l]) => `<option value="${esc(v)}" ${v === (f.account || "") ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>${f.how === "erkannt" ? '<span class="chip">erkannt</span>' : ""}`]);
    const missing = (dry.ohne_konto || []).length;
    const stands = dry.staende || [];
    // T-127: Stände auch ohne neue Umsätze importierbar, wenn „Kontostand setzen“ aktiv ist und ein Stand neu ist oder abweicht
    const changedBal = this._impSetBal ? (dry.staende_zu_setzen ?? stands.filter((x) => x.prev == null || Math.abs(x.prev - x.value) > 0.004).length) : 0;
    const onlyBal = !(dry.neu || dry.konto_ergaenzt) && changedBal > 0;
    const sum = `<div class="muted">${dry.neu || 0} neue Umsätze.</div>${onlyBal ? `<div class="muted">Keine neuen Umsätze, aber ${changedBal} Kontostände zu setzen.</div>` : ""}${this._impSetBal && stands.length && !changedBal && !dry.neu && !dry.konto_ergaenzt ? '<div class="muted">Die Stände sind schon vorhanden.</div>' : ""}${dry.konto_ergaenzt ? `<div class="muted">Bei ${dry.konto_ergaenzt} vorhandenen Umsätzen wird das Konto ergänzt.</div>` : ""}${dry.gleich_anderes_konto ? `<div class="muted">${dry.gleich_anderes_konto} gleiche Umsätze liegen auf einem anderen Konto und werden als eigene Umsätze dieses Kontos angelegt.</div>` : ""}`;
    const balHtml = `<h3>Kontostand</h3><div class="bar"><label>Kontostand setzen <select data-act="imp-setbal"><option value="0" ${this._impSetBal ? "" : "selected"}>Nein</option><option value="1" ${this._impSetBal ? "selected" : ""}>Ja</option></select></label>
      <span class="muted">Trägt den Endsaldo jedes Auszugs (mit Konto) als Kontostand zum Datum des Auszugs ein. Steht standardmäßig auf Ja, sobald Endsalden und ein Konto vorliegen; du kannst auf Nein umschalten. Gilt für alle Dateien dieses Imports; mit „Rückgängig“ im Importprotokoll wird er wieder zurückgenommen.</span></div>
      ${this._impSetBal ? (stands.length ? table([["Konto", "cut"], ["Datum"], ["Neuer Stand", "r"], ["Bisher am selben Tag", "r"]], stands.map((x) => [esc(x.konto || ""), dateDe(x.date), eur(x.value), x.prev == null ? "–" : eur(x.prev)])) : '<div class="muted">Keine Stände: Es ist noch kein Konto gewählt oder die Auszüge haben keinen Endsaldo (CSV).</div>') : ""}`;
    const sg = this._impSug = dry.vorschlaege || [];
    const sgCat = this._sugCat = this._sugCat || {};
    const allCats = Object.entries(this.D.categories).filter(([, c]) => !c.archived).sort((a, b) => a[1].name.localeCompare(b[1].name));
    const sgHint = (g) => (g.quelle === "gelernt" ? `${g.treffer} von ${g.gesamt} bisher gleich zugeordnet` : g.quelle === "erstattung" ? "Erstattung: mindert die Ausgabe dieser Kategorie" : g.quelle === "posten" ? "Betrag passt zu diesem Fixposten" : "Noch keine Erfahrung: bitte Kategorie wählen");
    const sgRows = sg.map((g, i) => [esc(g.pattern), g.sign === "in" ? "Einnahme" : "Ausgabe", String(g.anzahl), eur(g.summe),
      g.item && !sgCat[i] ? `${esc(this.D.items[g.item]?.name || "Posten")}<span class="chip">Fixposten</span>`
        : `<select data-act="imp-sug-cat" data-i="${i}"><option value="">– wählen –</option>${allCats.map(([id, c]) => `<option value="${id}" ${id === (sgCat[i] !== undefined ? sgCat[i] : g.category) ? "selected" : ""}>${esc(c.name)} (${esc(DIRS[c.direction] || c.direction)})</option>`).join("")}</select>`,
      btn("Regel anlegen", "imp-sug-rule", { id: String(i) }, "p"), `<span class="muted" style="padding:0">${esc(sgHint(g))}</span>`]);
    const sugHtml = sg.length ? `<h3>Vorschläge für neue Umsätze</h3><div class="muted">${sg.reduce((n, g) => n + g.anzahl, 0)} neue Umsätze sind noch keiner Kategorie zugeordnet. Mit „Regel anlegen“ entsteht eine Regel für die Gegenseite; sie gilt für diesen und künftige Importe. Bereits vorhandene Umsätze werden dadurch nicht geändert.</div>${table([["Gegenseite enthält", "cut"], ["Art"], ["Anzahl", "r"], ["Summe", "r"], ["Zuordnung"], ["", "act"], ["Vorschlag", "cut cutw"]], sgRows)}` : "";
    const warn = missing ? `<div class="err">Für ${missing} Datei(en) ist noch kein Konto gewählt. Ohne Konto erscheinen die Umsätze nur unter „Alle Konten“; du kannst sie später zuordnen.</div>` : "";
    const oldOv = this.shadowRoot.querySelector(".overlay");  // Bildlauf merken: nach einer Kontowahl bleibt das Fenster an derselben Stelle
    const pos = this.scrollSnap(oldOv);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    const ov = this.showInfo("Kontoauszug geprüft", `${st}${this.skippedFilesHtml(r.skipped)}${r.hinweise && r.hinweise.length ? `<div class="err">Hinweis:</div>${list(r.hinweise)}` : ""}
      <h3>Konto der Umsätze</h3>${bulk}${table([[""], ["Datei", "cut cutw"], ["Umsätze", "r"], ["Konto"]], rows)}${warn}${sum}${sugHtml}${balHtml}
      ${this.importDetails(dry)}
      ${this.possibleHtml(dry.moegliche, dry.moegliche_dubletten)}${dry.neu || dry.konto_ergaenzt ? "" : this.noNewHtml(dry)}`,
      (dry.neu || dry.konto_ergaenzt || onlyBal) ? (missing ? btn(onlyBal ? "Kontostände übernehmen (Dateien ohne Konto bleiben ohne)" : "Ohne Konto importieren", "bimport-real", { id: "none" }) : btn(onlyBal ? "Kontostände übernehmen" : "Jetzt importieren", "bimport-real", {}, "p")) : "", "imp", () => this.discardUpload());
    this.scrollRestore(ov, pos);
  }

  /* Tabelle aller offenen Umsätze mit schneller Zuordnung (T-108): monatsübergreifend, Mehrfachauswahl, Gruppen nach Gegenseite */
  openBookingList() {
    const st = this._op = this._op || { acc: "", dir: "", q: "", group: false, page: 0, sel: new Set(), year: "", month: "" };
    const foldT = (t) => String(t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
    const q = foldT(st.q).trim();
    let list = Object.entries(this.D.bookings).filter(([, b]) => !(b.splits && b.splits.length) && b.kind !== "transfer" && (!b.category || (!b.locked && b.rule === "keine Regel")));
    const total = list.length;
    const years = [...new Set(list.map(([, b]) => b.date.slice(0, 4)))].sort().reverse();  // T-121: nur Jahre mit offenen Umsätzen, jüngstes zuerst
    if (st.year && !years.includes(st.year)) { st.year = ""; st.month = ""; }
    if (!st.year) st.month = "";
    list = list.filter(([, b]) => (!st.year || b.date.startsWith(st.year)) && (!st.month || b.date.slice(5, 7) === st.month)).filter(([, b]) => (!st.acc || (st.acc === "-" ? !b.own_account : b.own_account === st.acc)) && (!st.dir || (st.dir === "in" ? b.amount > 0 : b.amount < 0))
      && (!q || foldT(`${b.counterparty} ${b.purpose}`).includes(q)));
    list.sort((a, b) => (st.group ? String(a[1].counterparty || "").localeCompare(String(b[1].counterparty || ""), "de", { sensitivity: "base" }) : 0) || b[1].date.localeCompare(a[1].date));
    return { st, list, total, years };
  }
  renderOpenList() {
    const { st, list, total, years } = this.openBookingList();
    const PAGE = 50, pages = Math.max(1, Math.ceil(list.length / PAGE));
    st.page = Math.min(Math.max(0, st.page), pages - 1);
    const known = new Set(list.map(([id]) => id));
    for (const id of [...st.sel]) if (!known.has(id)) st.sel.delete(id);
    const catOpts = (sel, dirSign) => `<option value="">– wählen –</option>` + Object.entries(this.D.categories).filter(([, c]) => !c.archived && (dirSign === 0 || c.direction === (dirSign > 0 ? "income" : "expense")))
      .sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, c]) => `<option value="${id}" ${id === sel ? "selected" : ""}>${esc(c.name)}</option>`).join("");
    const allCats = `<option value="">– Kategorie wählen –</option>` + Object.entries(this.D.categories).filter(([, c]) => !c.archived).sort((a, b) => a[1].name.localeCompare(b[1].name))
      .map(([id, c]) => `<option value="${id}" ${id === st.cat ? "selected" : ""}>${esc(c.name)} (${esc(DIRS[c.direction] || c.direction)})</option>`).join("");
    const accOpts = `<option value="">Alle Konten</option>` + Object.entries(this.D.accounts).filter(([, a]) => !a.archived).map(([aid, a]) => `<option value="${esc(aid)}" ${st.acc === aid ? "selected" : ""}>${esc(a.name)}</option>`).join("") + `<option value="-" ${st.acc === "-" ? "selected" : ""}>ohne Konto</option>`;
    const monthLabel = (m) => new Date(`2026-${m}-01T00:00:00Z`).toLocaleDateString(LANG === "en" ? "en-GB" : "de-DE", { month: "long", timeZone: "UTC" });
    const yearOpts = `<option value="">Alle Jahre</option>` + years.map((y) => `<option value="${y}" ${st.year === y ? "selected" : ""}>${y}</option>`).join("");
    const monthOpts = `<option value="">Alle Monate</option>` + Array.from({ length: 12 }, (_, i) => pad(i + 1)).map((m) => `<option value="${m}" ${st.month === m ? "selected" : ""}>${monthLabel(m)}</option>`).join("");
    const bar = `<div class="bar"><label>Jahr <select data-act="opn-f" data-k="year">${yearOpts}</select></label>${st.year ? `<label>Monat <select data-act="opn-f" data-k="month">${monthOpts}</select></label>` : ""}
      <label>Konto <select data-act="opn-f" data-k="acc">${accOpts}</select></label>
      <label>Richtung <select data-act="opn-f" data-k="dir"><option value="">Alle</option><option value="out" ${st.dir === "out" ? "selected" : ""}>Ausgaben</option><option value="in" ${st.dir === "in" ? "selected" : ""}>Einnahmen</option></select></label>
      <label>Text <input type="search" data-act="opn-f" data-k="q" value="${esc(st.q)}" placeholder="Gegenseite oder Zweck"></label>
      <label><input type="checkbox" data-act="opn-f" data-k="group" ${st.group ? "checked" : ""}> nach Gegenseite sortieren</label></div>`;
    let groups = "";
    if (st.group) {
      const g = new Map();
      for (const [id, b] of list) { const k = String(b.counterparty || "(ohne Name)"); const e = g.get(k) || { n: 0, sum: 0, ids: [] }; e.n++; e.sum += b.amount; e.ids.push(id); g.set(k, e); }
      this._opGroups = [...g.entries()].sort((a, b) => b[1].n - a[1].n).slice(0, 12);
      groups = `<h3>Häufigste Gegenseiten</h3>${table([["Gegenseite"], ["Anzahl", "r"], ["Summe", "r"], ["", "act"]], this._opGroups.map(([name, e], i) =>
        [esc(name.slice(0, 40)), String(e.n), eur(Math.round(e.sum * 100) / 100), btn("Alle markieren", "opn-grp", { id: String(i) }) + btn("Regel …", "opn-rule", { id: String(i) })]))}`;
    }
    const slice = list.slice(st.page * PAGE, st.page * PAGE + PAGE);
    // T-122: Entscheidungsfeld (Kategorie) gleich hinter Datum, Gegenseite und Betrag; Konto und Verwendungszweck rechts, gekürzt mit Tooltip
    const rows = slice.map(([id, b]) => [`<input type="checkbox" data-act="opn-sel" data-id="${id}" ${st.sel.has(id) ? "checked" : ""}>`, dateDe(b.date),
      esc(b.counterparty || ""), `<span class="${cls(b.amount)}">${eur(b.amount)}</span>`,
      `<select data-act="opn-cat" data-id="${id}">${catOpts("", b.amount > 0 ? 1 : -1)}</select>`,
      esc(this.D.accounts[b.own_account]?.name || "–"), `<span class="muted" style="padding:0">${esc(b.purpose || "")}</span>`]);
    const pager = pages > 1 ? `<div class="bar">${btn("‹ Zurück", "opn-prev")}<span class="muted">Seite ${st.page + 1} von ${pages}</span>${btn("Weiter ›", "opn-next")}</div>` : "";
    const sel = `<div class="bar"><span class="muted">${st.sel.size} markiert</span>${btn("Alle auf der Seite", "opn-selpage")}${btn("Alle gefilterten", "opn-selall")}${btn("Keine", "opn-selnone")}
      <select data-act="opn-bulk" id="opn_bulk">${allCats}</select>${btn("Kategorie zuweisen", "opn-assign", {}, "p")}</div>`;
    const old = this.shadowRoot.querySelector(".overlay.opn");
    const top = this.scrollSnap(old);
    this.shadowRoot.querySelectorAll(".overlay.opn").forEach((o) => o.remove());
    const ov = this.showInfo("Offene Umsätze", `<div class="muted">${list.length !== total ? `${list.length} von ${total} offenen Umsätzen (gefiltert).` : `${list.length} von ${total} offenen Umsätzen, alle Monate.`}</div><div class="muted">Eine Zuordnung sperrt den Umsatz wie eine Handzuordnung.</div>${bar}${groups}
      ${list.length ? `${sel}${table([[""], ["Datum"], ["Gegenseite", "cut"], ["Betrag", "r"], ["Kategorie"], ["Konto", "cut"], ["Verwendungszweck", "cut cutw"]], rows)}${pager}` : '<div class="muted">Keine offenen Umsätze.</div>'}`, "", "imp");
    ov.classList.add("opn");
    this.scrollRestore(ov, top);
  }
  do_open_list() { this._op = this._op || { acc: "", dir: "", q: "", group: false, page: 0, sel: new Set(), year: "", month: "" }; this.renderOpenList(); }
  do_opn_prev() { this._op.page--; this.renderOpenList(); }
  do_opn_next() { this._op.page++; this.renderOpenList(); }
  do_opn_selnone() { this._op.sel = new Set(); this.renderOpenList(); }
  do_opn_selpage() { const { st, list } = this.openBookingList(); for (const [id] of list.slice(st.page * 50, st.page * 50 + 50)) st.sel.add(id); this.renderOpenList(); }
  do_opn_selall() { const { st, list } = this.openBookingList(); for (const [id] of list) st.sel.add(id); this.renderOpenList(); }
  do_opn_grp(i) { const g = (this._opGroups || [])[Number(i)]; if (!g) return; for (const id of g[1].ids) this._op.sel.add(id); this.renderOpenList(); }
  do_opn_rule(i) {
    const g = (this._opGroups || [])[Number(i)]; if (!g) return;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.do_booking_rule(g[1].ids[0]);  // Regelformular mit Muster aus der Gegenseite (Option „Regel daraus anlegen“)
  }
  async do_opn_assign() {
    const st = this._op, sv = this.shadowRoot.querySelector("#opn_bulk");
    const cat = (sv && sv.value) || st.cat;
    if (!st.sel.size) { this.toast("Bitte zuerst Umsätze markieren", true); return; }
    if (!cat) { this.toast("Bitte eine Kategorie wählen", true); return; }
    try { const r = await this.call("assign_bookings", { ids: [...st.sel], category: cat }); st.sel = new Set(); this.toast(`${r.response ? r.response.geaendert : (r.geaendert ?? 0)} Umsätze zugeordnet`); } catch (e) { return; }
    this.renderOpenList();
  }

  /* Regel aus einem Vorschlag beim Import (T-107): legt die Regel an und prüft den Import danach neu (die Gruppe verschwindet, wenn die Regel greift) */
  async do_imp_sug_rule(id) {
    const g = (this._impSug || [])[Number(id)]; if (!g) return;
    const chosen = (this._sugCat || {})[id];
    const cat = chosen !== undefined ? chosen : g.category;
    const data = { pattern: g.pattern, sign: g.sign };
    if (cat) data.category = cat; else if (g.item) data.item = g.item; else { this.toast("Bitte eine Kategorie wählen", true); return; }
    try { await this.call("add_rule", data); } catch (e) { return; }
    this.toast("Regel angelegt");
    return this.renderImportDry();
  }
  /* Mögliche Umbuchungen zwischen eigenen Konten (T-107) */
  async do_trf_find() {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "suggest_transfers", data: {} }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    this._trf = r.paare || [];
    const rows = this._trf.map((x, i) => [dateDe(x.datum), esc(this.D.accounts[x.von_konto]?.name || ""), esc(this.D.accounts[x.nach_konto]?.name || ""), eur(x.betrag), btn("Als Umbuchung", "trf-mark", { id: String(i) }, "p"), esc(x.text || "")]);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo("Mögliche Umbuchungen", `<div class="muted">Gleicher Betrag mit Gegenvorzeichen auf zwei eigenen Konten, höchstens 3 Tage auseinander. Nichts wird ohne deinen Klick geändert; beide Umsätze werden als Umbuchung markiert.</div>
      ${rows.length ? table([["Datum"], ["Von Konto", "cut"], ["Nach Konto", "cut"], ["Betrag", "r"], ["", "act"], ["Text", "cut cutw"]], rows) : '<div class="muted">Keine möglichen Umbuchungen gefunden.</div>'}`, rows.length ? btn("Alle als Umbuchung", "trf-mark-all") : "");
  }
  async _trfMark(x) {
    await this.call("update_booking", { id: x.von, kind: "transfer", account: x.nach_konto });
    await this.call("update_booking", { id: x.nach, kind: "transfer", account: x.von_konto });
  }
  async do_trf_mark(id) { const x = (this._trf || [])[Number(id)]; if (!x) return; try { await this._trfMark(x); } catch (e) { return; } this.toast("Als Umbuchung markiert"); return this.do_trf_find(); }
  async do_trf_mark_all() { try { for (const x of this._trf || []) await this._trfMark(x); } catch (e) { return; } this.toast("Als Umbuchung markiert"); this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); }

  /* Wiederkehrende Depotbuchungen erkennen (T-109): schlägt Sparpläne vor, legt nichts ohne Klick an */
  async do_plans_find() {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "suggest_plans", data: {} }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    this._plansSug = r.vorschlaege || [];
    const every = (v) => (v.rhythm.every === 1 ? "monatlich" : v.rhythm.every === 3 ? "vierteljährlich" : "jährlich");
    const rows = this._plansSug.map((v, i) => [esc(this.posLabel(v.position)), v.kind === "sell" ? "Verkauf" : "Kauf", esc(every(v)), eur(v.amount), btn("Plan anlegen", "plan-from-sug", { id: String(i) }, "p"), String(v.day), `${v.count}× bis ${dateDe(v.last)}`, dateDe(v.start)]);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo("Sparpläne erkennen", `<div class="muted">Gefunden werden Positionen mit mindestens zwei gleichmäßigen Käufen oder Verkäufen (gleicher Betrag, gleicher Abstand). Anfangsbestände, Ausschüttungen und Umschichtungen zählen nicht. Mit „Plan anlegen“ wird ein Plan ab dem nächsten erwarteten Termin erzeugt; die Buchungen entstehen dann automatisch und lassen sich bestätigen oder korrigieren. Vorhandene Buchungen ändert das nicht.</div>
      ${rows.length ? table([["Position", "cut cutw"], ["Art"], ["Rhythmus"], ["Betrag", "r"], ["", "act"], ["Tag"], ["Bisher"], ["Nächster Termin"]], rows) : '<div class="muted">Keine wiederkehrenden Käufe oder Verkäufe gefunden.</div>'}`,
      rows.length > 1 ? btn("Alle Pläne anlegen", "plan-from-sug-all") : "");
  }
  async _planFromSug(v) {
    await this.call("add_plan", { kind: v.kind, position: v.position, size: { amount: v.amount }, rhythm: v.rhythm, day: v.day, start: v.start });
  }
  async do_plan_from_sug(id) { const v = (this._plansSug || [])[Number(id)]; if (!v) return; try { await this._planFromSug(v); } catch (e) { return; } this.toast("Plan angelegt"); return this.do_plans_find(); }
  async do_plan_from_sug_all() { try { for (const v of this._plansSug || []) await this._planFromSug(v); } catch (e) { return; } this.toast("Pläne angelegt"); this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); }

  /* Vorschläge aus bisherigen Zuordnungen (T-031): zählt lokal, wendet nie etwas an; „Regel anlegen“ öffnet das normale Regelformular */
  async do_learn_open() {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "suggest_categories", data: {} }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    this._learn = r;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    const list = r.vorschlaege || [];
    const target = (v) => (v.item ? (this.D.items[v.item]?.name || "") : this.catName(v.category));
    const rows = list.map((v, i) => [esc(v.pattern), esc(target(v)), esc(`${v.treffer} von ${v.gesamt}`), String(v.offen), btn("Regel anlegen", "learn-rule", { id: String(i) }, "p")]);
    const opts = [[0, "Aus"], [2, "2"], [3, "3"], [5, "5"], [10, "10"]];
    const thr = Number.isInteger(r.schwelle) ? r.schwelle : 3;
    if (!opts.some(([n]) => n === thr)) opts.push([thr, String(thr)]);
    const sel = `<label>Schwelle (gleiche Zuordnungen) <select id="learn_thr">${opts.sort((a, b) => a[0] - b[0]).map(([n, l]) => `<option value="${n}" ${n === thr ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label> ${btn("Schwelle speichern", "learn-save")}`;
    this.showInfo("Vorschläge aus deinen bisherigen Zuordnungen", `<div class="muted">FinanzCheck zählt lokal (ohne KI und ohne Internet), wie oft du dieselbe Gegenseite gleich zugeordnet hast. Gibt es dazu noch offene Umsätze, wird eine Regel vorgeschlagen. Es wird nichts automatisch angewendet: „Regel anlegen“ öffnet das Regelformular, danach siehst du in „Regeln neu anwenden“ vorher, was sich ändert.</div>
      <div class="bar">${sel}</div>
      ${r.aktiv ? (list.length ? table([["Gegenseite enthält", "cut"], ["Vorschlag", "cut"], ["bisher gleich zugeordnet"], ["offene Umsätze", "r"], ["", "act"]], rows) : '<div class="muted">Keine Vorschläge: Es gibt keine Gegenseite, die oft genug gleich zugeordnet wurde und noch offene Umsätze hat.</div>') : '<div class="muted">Die Vorschläge sind ausgeschaltet.</div>'}`);
  }
  async do_learn_save() {
    const ov = Array.from(this.shadowRoot.querySelectorAll(".overlay")).pop();
    const v = Number(ov.querySelector("#learn_thr").value);
    try { await this.call("set_learn_threshold", { threshold: v }); } catch (e) { return; }
    this.toast(v ? "Schwelle gespeichert" : "Vorschläge ausgeschaltet");
    return this.do_learn_open();
  }
  do_learn_rule(i) {
    const v = this._learn && (this._learn.vorschlaege || [])[Number(i)]; if (!v) return;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.ruleForm({ pattern: v.pattern, category: v.category, item: v.item, sign: v.sign }, null, "Regel aus deinen Zuordnungen",
      "Wenn der Text eines Umsatzes den Suchtext enthält, wird ihm die gewählte Kategorie (oder der Fixposten) zugewiesen. Nach dem Speichern öffnet sich „Regeln neu anwenden“: dort wählst du den Zeitraum und siehst vorher, was sich ändert.", () => this.do_rules_apply());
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
    return `<div class="muted">${s.pattern_in === "amazon" ? `Du hast die Zuordnung eines Amazon-Umsatzes geändert. Es gibt ${esc(String(s.aehnliche))} weitere Amazon-Umsätze, deren Artikelname „${esc(s.pattern)}“ enthält.` : `Du hast die Zuordnung eines Umsatzes geändert. Es gibt ${esc(String(s.aehnliche))} weitere Umsätze mit „${esc(s.pattern)}“.`}</div>
      <div class="muted">${s.aenderbar ? `${esc(String(s.aenderbar))} davon haben eine andere Zuordnung und würden mit der Regel geändert (von Hand gesetzte nie).` : "Alle haben schon diese Zuordnung; die Regel gilt künftig für neue Importe."}</div>
      <h3>Vorgeschlagene Regel</h3><div>${s.pattern_in === "amazon" ? `Wenn der Artikelname „${esc(s.pattern)}“ enthält, dann „${esc(target)}“.` : `Wenn der Text „${esc(s.pattern)}“ enthält, dann „${esc(target)}“.`}</div>
      ${rows.length ? `<h3>Beispiele (würden geändert)</h3>${table([["Datum"], ["Betrag", "r"], ["Text", "cut cutw"]], rows)}` : ""}
      <div class="muted">Mit „Regel anlegen“ siehst du die Regel noch einmal und kannst sie ändern. Danach kannst du sie mit Vorschau auf vorhandene Umsätze anwenden.</div>`;
  }
  do_rule_suggest() {
    const sg = this._suggest; if (!sg) return;
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.ruleForm({ pattern: sg.s.pattern, ...(sg.s.pattern_in ? { pattern_in: sg.s.pattern_in } : {}), category: sg.s.category, item: sg.s.item, sign: sg.s.sign }, null, "Regel aus deiner Zuordnung",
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
    if (r.structured) return this.finishUpload(r);  // .txt war eigentlich MT940: gleicher Weg wie CAMT.053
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
      <h3>Erste Zeilen der Datei</h3>${prev}
      <h3>Zuordnung</h3><table>${rows}</table>
      <div class="bar"><label>Datumsformat <select data-opt="date_order"><option value="dmy" ${a.options.date_order !== "mdy" ? "selected" : ""}>Tag.Monat.Jahr</option><option value="mdy" ${a.options.date_order === "mdy" ? "selected" : ""}>Monat/Tag/Jahr</option></select></label>
      <label><input type="checkbox" data-opt="invert" ${a.options.invert ? "checked" : ""}> Vorzeichen umkehren (Ausgaben stehen positiv in der Datei)</label></div>
      ${problems}
      ${(a.listing || []).length ? `<h3>Erkannte Umsätze (${a.count})</h3>${table([["Datum"], ["Betrag", "r"], ["Text", "cut cutw"]], a.listing.map((x) => [esc(dateDe(x[0])), esc(eur(x[1])), esc(x[2])]))}${a.count > a.listing.length ? `<div class="muted">Angezeigt werden die ersten ${a.listing.length} von ${a.count}.</div>` : ""}` : ""}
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
    if (g("q_item")?.value) data.item = g("q_item").value;
    this._month = data.date.slice(0, 7);
    try { await this.call("add_booking", data); this.toast("Gespeichert"); } catch (e) { /* Toast kam schon */ }
  }
  itemOptionsAll() { return [["", "– kein Posten –"], ...Object.entries(this.D.items).filter(([, i]) => !i.archived).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, i]) => [id, i.name])]; }
  do_booking_edit(id) {
    const b = this.D.bookings[id], cats = this.catOptionsNew("– keine –");
    const accs = [["", "– kein Konto –"], ...Object.entries(this.D.accounts).filter(([, a]) => !a.archived).map(([aid, a]) => [aid, a.name])];
    const manual = b.source === "manual";
    this.openForm({ title: "Umsatz bearbeiten", note: (manual ? "Manuell erfasster Umsatz" : `Bank-Umsatz vom ${dateDe(b.date)}: ${eur(b.amount)} (nur Zuordnung und Notiz änderbar)`) + (b.contracts?.length ? ` · Vertragsnummer: ${b.contracts.join(", ")}` : ""), fields: [
      ...(manual ? [{ n: "description", l: "Beschreibung", v: b.counterparty }, { n: "amount", l: "Betrag (positiv)", t: "number", v: Math.abs(b.amount) },
        { n: "direction", l: "Art", t: "select", v: b.amount < 0 ? "expense" : "income", o: [["expense", "Ausgabe"], ["income", "Einnahme"]] }, { n: "date", l: "Datum", t: "date", v: b.date }] : []),
      { n: "category", l: "Kategorie", t: "select", v: b.category || "", o: cats },
      { n: "item", l: "Fixposten (Ist kommt dann aus diesem Umsatz)", t: "select", v: b.item || "", o: this.itemOptionsAll() },
      { n: "kind", l: "Art der Buchung", t: "select", v: b.kind || "normal", o: [["normal", "normal"], ["transfer", "Umbuchung auf eigenes Konto"]] },
      { n: "account", l: "Zielkonto (nur Umbuchung)", t: "select", v: b.account || "", o: accs }, { n: "own_account", l: "Konto des Umsatzes (ändert keinen Kontostand)", t: "select", v: b.own_account || "", o: accs }, { n: "note", l: "Notiz", v: b.note || "" }],
    onSubmit: (v) => this.call("update_booking", { id, ...(manual ? { description: v.description, amount: Number(v.amount), direction: v.direction, date: v.date } : {}),
      category: v.category || null, item: v.item || null, kind: v.kind, account: v.account || null, own_account: v.own_account || null, note: v.note }).then(() => { if ((v.category || v.item) && ((v.category || "") !== (b.category || "") || (v.item || "") !== (b.item || ""))) this.offerRule(id); }) });
  }
  /* Konto nachträglich zuordnen (T-081): ändert weder Beträge noch Kontostände */
  do_bacc_assign() {
    const log = (this.D.import_log || []).filter((e) => !e.undone);
    const accs = Object.entries(this.D.accounts).filter(([, a]) => !a.archived).map(([aid, a]) => [aid, a.name]);
    if (!accs.length) { this.toast("Lege zuerst im Reiter Konten ein Konto an.", true); return; }
    const shown = Object.entries(this.D.bookings).filter(([, b]) => b.date.slice(0, 7) === this._month && (!this._bacc || (this._bacc === "-" ? !b.own_account : b.own_account === this._bacc)));
    const opts = [["none", `Alle Umsätze ohne Konto (${Object.values(this.D.bookings).filter((b) => !b.own_account).length})`], ["shown", `Die angezeigten Umsätze dieses Monats ohne Konto (${shown.filter(([, b]) => !b.own_account).length})`],
      ...log.map((e) => [`imp:${e.id}`, `Alle Umsätze des Imports vom ${String(e.time).slice(0, 16).replace("T", " ")} (${(e.files || []).map((x) => x.name).join(", ").slice(0, 40)})`])];
    this.openForm({ title: "Konto zu Umsätzen zuordnen", note: "Ordnet Umsätze einem Konto zu. Betrag, Kategorie und Kontostand ändern sich nicht. Umsätze, die schon ein Konto haben, bleiben unverändert.", fields: [
      { n: "account", l: "Konto", t: "select", v: this._bacc && this.D.accounts[this._bacc] ? this._bacc : accs[0][0], o: accs }, { n: "scope", l: "Welche Umsätze", t: "select", v: "none", o: opts }],
    onSubmit: async (v) => {
      const data = { account: v.account };
      if (v.scope === "shown") data.ids = shown.filter(([, b]) => !b.own_account).map(([id]) => id);
      else if (v.scope.startsWith("imp:")) data.import_id = v.scope.slice(4);
      const r = await this.call("assign_booking_account", data);
      this.toast(`${((r && r.response) || r || {}).zugeordnet ?? 0} Umsätze zugeordnet`);
    } });
  }
  /* ---------- Umsatz aufteilen (T-066) ---------- */
  static splCents(v) { const n = Number(String(v ?? "").trim().replace(",", ".")); return String(v ?? "").trim() === "" || !Number.isFinite(n) ? NaN : Math.round(n * 100); }
  splNew(id, preset) {  // preset: Teile aus der Erkennung einer Sammelabbuchung (T-142), nur Vorschau bis zum Speichern
    const b = this.D.bookings[id], sgn = b.amount < 0 ? -1 : 1, had = Array.isArray(b.splits) && b.splits.length > 0;
    const rows = preset ? preset.map((p) => ({ cat: p.category || "", amt: (Math.round(Math.abs(p.amount) * 100) / 100 * (p.amount * sgn < 0 ? -1 : 1)).toFixed(2), note: p.note || "", item: p.item || "", contract: p.contract || "" }))
      : had ? b.splits.map((p) => ({ cat: p.category || "", amt: (Math.round(p.amount * sgn * 100) / 100).toFixed(2), note: p.note || "", item: p.item || "", contract: p.contract || "" }))
      : [{ cat: b.category || "", amt: "", note: "" }, { cat: "", amt: "", note: "" }];
    return { id, total: Math.round(Math.abs(b.amount) * 100), sgn, rows, had, collective: !!preset };
  }
  splRest(st) { return st.total - st.rows.reduce((a, r) => a + (Number.isNaN(FinanzCheckPanel.splCents(r.amt)) ? 0 : FinanzCheckPanel.splCents(r.amt)), 0); }
  splCheck(st) {  // Meldung, warum nicht gespeichert werden kann; "" = alles in Ordnung
    if (st.rows.length < 2) return "Eine Aufteilung braucht mindestens 2 Zeilen";
    if (st.rows.some((r) => !r.cat)) return "Bitte für jede Zeile eine Kategorie wählen";
    if (st.rows.some((r) => { const c = FinanzCheckPanel.splCents(r.amt); return Number.isNaN(c) || c === 0; })) return "Bitte für jede Zeile einen Betrag ungleich 0 eintragen";
    const rest = this.splRest(st);
    return rest === 0 ? "" : `Der Rest muss 0 sein (jetzt ${numF(rest / 100, 2)})`;
  }
  splHandle(st, ds, value) {  // gibt "render", "field", "save", "unsplit" oder "cancel" zurück; wirft Error bei unzulässiger Eingabe
    const i = Number(ds.i), row = st.rows[i];
    switch (ds.spl) {
      case "cat": row.cat = value; return "field";
      case "amt": row.amt = value; return "field";
      case "note": row.note = value; return "field";
      case "add": if (st.rows.length >= 20) throw new Error("Höchstens 20 Teile"); st.rows.push({ cat: "", amt: "", note: "" }); return "render";
      case "del": if (st.rows.length <= 2) throw new Error("Eine Aufteilung braucht mindestens 2 Zeilen"); st.rows.splice(i, 1); return "render";
      case "rest": { const cur = FinanzCheckPanel.splCents(row.amt); row.amt = (((Number.isNaN(cur) ? 0 : cur) + this.splRest(st)) / 100).toFixed(2); return "render"; }
      case "even": {  // Restcents der Reihe nach an die ersten Zeilen
        const n = st.rows.length, base = Math.floor(st.total / n), extra = st.total - base * n;
        st.rows.forEach((r, k) => { r.amt = ((base + (k < extra ? 1 : 0)) / 100).toFixed(2); });
        return "render";
      }
      case "save": { const m = this.splCheck(st); if (m) throw new Error(m); return "save"; }
      case "unsplit": return "unsplit";
      default: return "cancel";
    }
  }
  splParts(st) { return st.rows.map((r) => ({ category: r.cat, amount: st.sgn * FinanzCheckPanel.splCents(r.amt) / 100, note: r.note || "", ...(r.item ? { item: r.item } : {}), ...(r.contract ? { contract: r.contract } : {}) })); }
  splHtml(st) {
    const b = this.D.bookings[st.id];
    const cats = Object.entries(this.D.categories).filter(([id, c]) => !c.archived || st.rows.some((r) => r.cat === id)).sort((a, b2) => a[1].name.localeCompare(b2[1].name));
    const rest = this.splRest(st), msg = this.splCheck(st);
    const rows = st.rows.map((r, i) => `<div class="splrow"><select data-spl="cat" data-i="${i}"><option value="">– wählen –</option>${cats.map(([id, c]) => `<option value="${esc(id)}" ${id === r.cat ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select>
      <input data-spl="amt" data-i="${i}" inputmode="decimal" placeholder="Betrag" value="${esc(r.amt)}" aria-label="Betrag"><input data-spl="note" data-i="${i}" placeholder="Notiz (optional)" value="${esc(r.note)}" aria-label="Notiz">
      <button class="b" type="button" data-spl="rest" data-i="${i}" title="Den noch offenen Rest dieser Zeile zuschlagen">Rest</button><button class="b d" type="button" data-spl="del" data-i="${i}" title="Zeile entfernen">✕</button></div>${r.contract || r.item ? `<div class="hint">${r.contract ? `Vertrag ${esc(r.contract)}` : ""}${r.contract && r.item ? " · " : ""}${r.item ? `Posten: ${esc(this.D.items[r.item]?.name || "?")}` : ""}</div>` : ""}`).join("");
    return `<h3>${st.collective ? "Sammelabbuchung aufteilen" : "Umsatz aufteilen"}</h3><div class="hint">${esc(dateDe(b.date))} · ${esc((b.counterparty || "").slice(0, 40))} · <b>${eur(b.amount)}</b></div>
      ${st.collective ? `<div class="hint">Vorschau: Die Teile stammen aus dem Verwendungszweck (Vertragsnummer und Betrag). Erst „Speichern“ teilt den Umsatz auf; „Aufteilung aufheben“ macht es rückgängig.</div>${b.item ? '<div class="hint">Der Fixposten des Umsatzes wird durch die Posten der Teile ersetzt.</div>' : ""}<div class="hint">Fehlt bei einem Teil die Kategorie, wähle sie aus.</div>` : ""}
      <div class="hint">Beträge ohne Vorzeichen eintragen (${st.sgn < 0 ? "Ausgabe" : "Einnahme"}); ein Rabatt oder Pfand zählt mit Minus. Die Summe muss ${esc(eur(Math.abs(b.amount)))} ergeben.</div>
      ${rows}<div class="bar"><button class="b" type="button" data-spl="add">+ Zeile hinzufügen</button><button class="b" type="button" data-spl="even">Gleichmäßig verteilen</button></div>
      <div class="splrest" id="spl_rest"><b class="${rest === 0 ? "pos" : "neg"}">Rest: ${esc(numF(rest / 100, 2))} ${esc(CUR)}</b></div>
      <div class="err" hidden></div>
      <div class="bar foot">${st.had ? '<button class="b d" type="button" data-spl="unsplit">Aufteilung aufheben</button>' : ""}<button class="b p" type="button" data-spl="save" ${msg ? "disabled" : ""}>Speichern</button><button class="b" type="button" data-spl="close">Abbrechen</button></div>`;
  }
  async do_booking_collective(id) {  // T-142: Vorschlag vom Server holen und im Aufteilen-Fenster als Vorschau zeigen
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_collective_split", data: { id } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    if (!r.parts?.length) { this.toast("Keine Sammelabbuchung erkannt", true); return; }
    this.do_booking_split(id, r.parts);
  }
  do_booking_split(id, preset) {
    const st = this.splNew(id, Array.isArray(preset) ? preset : null), wrap = document.createElement("div"); wrap.className = "overlay";
    const showErr = (m) => { const er = wrap.querySelector(".err"); if (er) { er.hidden = false; er.textContent = trText(m); } };
    const draw = () => { wrap.innerHTML = trHtml(`<div class="modal spl">${this.splHtml(st)}</div>`); };
    const live = () => {  // beim Tippen nur Rest und Speichern-Knopf aktualisieren (die Eingabefelder bleiben stehen)
      const rest = this.splRest(st), r = wrap.querySelector("#spl_rest"), s = wrap.querySelector('[data-spl="save"]');
      if (r) r.innerHTML = trHtml(`<b class="${rest === 0 ? "pos" : "neg"}">Rest: ${esc(numF(rest / 100, 2))} ${esc(CUR)}</b>`);
      if (s) s.disabled = !!this.splCheck(st);
    };
    const act = async (ds, value) => {
      let res; try { res = this.splHandle(st, ds, value); } catch (ex) { showErr(ex.message); return; }
      if (res === "render") draw(); else if (res === "field") live(); else if (res === "cancel") wrap.remove();
      else if (res === "save") { try { await this.call("split_booking", { id, parts: this.splParts(st), ...(st.collective ? { collective: true } : {}) }); wrap.remove(); this.toast("Aufteilung gespeichert"); } catch (ex) { showErr(ex.message); } }
      else if (res === "unsplit") {
        if (!ask("Die Aufteilung wirklich aufheben? Der Umsatz wird danach wie ein neuer Umsatz einer Kategorie zugeordnet.")) return;
        try { await this.call("unsplit_booking", { id }); wrap.remove(); this.toast("Aufteilung aufgehoben"); } catch (ex) { showErr(ex.message); }
      }
    };
    draw();
    wrap.addEventListener("click", (e) => { if (e.target === wrap) { wrap.remove(); return; } const ds = e.target.dataset; if (ds?.spl && e.target.tagName === "BUTTON" && !e.target.disabled) act(ds); });
    wrap.addEventListener("input", (e) => { const ds = e.target.dataset; if (ds?.spl && e.target.tagName === "INPUT") act(ds, e.target.value); });
    wrap.addEventListener("change", (e) => { const ds = e.target.dataset; if (ds?.spl && e.target.tagName === "SELECT") act(ds, e.target.value); });
    this.shadowRoot.appendChild(wrap);
  }
  do_booking_del(id) { if (ask("Diesen Umsatz wirklich löschen? (Bei Bank-Umsätzen merkt sich FinanzCheck das: Er wird beim nächsten Import nicht wieder angelegt.)")) this.call("delete_booking", { id }).catch(() => {}); }
  /* Regeln verständlich machen (T-125) */
  async rulesInfoLoad() {  // Übersicht je Regel (Treffer, "greift nie"); wird beim Anzeigen der Regeln einmal je Datenstand geholt
    this._rulesInfoBusy = true;
    try { let r = await this._hass.callWS({ type: "finanzcheck/call", service: "get_rule_overview", data: {} }); r = (r && r.response) || r || {}; this._rulesInfo = r.rules || {}; }
    catch (e) { this._rulesInfo = {}; }
    this._rulesInfoBusy = false;
    this.rulesInfoRedraw();
  }
  /* T-151: Das Neuzeichnen darf kein offenes Fenster (z. B. die Vorschau von „Regeln neu anwenden“) und keinen Hinweis wegwischen; es wartet, bis beides weg ist */
  rulesInfoRedraw(tries = 0) {
    if (this._tab !== "tools" || this._error) return;
    if (this.shadowRoot.querySelector(".overlay, .toast") && tries < 120) { setTimeout(() => this.rulesInfoRedraw(tries + 1), 500); return; }
    this.render();
  }
  ruleDraft(v) {  // Regel aus den Formularwerten (leere Zusätze entfallen wie im Server)
    const has = (x) => String(x || "").replace(/\|/g, "").trim() !== "";
    const d = { pattern: v.pattern || "", pattern_in: v.pattern_in || "both", sign: v.sign || "" };
    if (has(v.and_pattern)) { d.and_pattern = v.and_pattern; d.and_in = v.and_in || "both"; }
    if (has(v.not_pattern)) { d.not_pattern = v.not_pattern; d.not_in = v.not_in || "both"; }
    return d;
  }
  ruleStateText(state, by) {  // Wirkung einer Regel auf einen Treffer (Trefferliste)
    if (state === "change") return TL("wird neu zugeordnet");
    if (state === "same") return TL("schon so zugeordnet");
    if (state === "locked") return TL("von Hand gesetzt, bleibt");
    return TL("verdeckt von {a}", { a: this.ruleWho(by) });
  }
  nowText(now) {  // bisherige Zuordnung eines Umsatzes
    const n = now.item ? (this.D.items[now.item]?.name || "") : now.category ? this.catName(now.category) : "";
    return (now.locked ? TL("von Hand") + ": " : "") + (n || TL("offen"));
  }
  ruleWho(by) {  // Wer deckt eine Regel ab: andere Regel (mit Nummer und Suchtext) oder Fixposten
    if (!by) return "";
    return by.pattern !== undefined ? TL("Regel Nr. {a}", { a: by.nr ?? "?" }) + ` (${ruleTerms(by.pattern).join(" ")})` : TL("Fixposten {a}", { a: by.name });
  }
  async rulePreviewHtml(v, rid) {
    const T = (k, vals) => `${NT_ON}${esc(TL(k, vals))}${NT_OFF}`;  // ganzer Satz in der Anzeigesprache (Zahlen und Namen stecken im Satz)
    const d = this.ruleDraft(v), cat = this.D.categories[v.category] ? this.catName(v.category) : "", item = this.D.items[v.item]?.name || "";
    const sentence = `<div class="rsent"><b>So liest sich die Regel:</b> ${ruleSentenceHtml(d, cat, item)}</div>`;
    if (!String(d.pattern).replace(/\|/g, "").trim()) return sentence + '<div class="muted">Gib einen Suchtext ein, dann siehst du hier, welche Umsätze die Regel trifft.</div>';
    const data = { ...d, limit: 8 };
    if (rid) data.id = rid;
    if (!data.sign) delete data.sign;
    if (this.D.categories[v.category]) data.category = v.category;
    if (this.D.items[v.item]) data.item = v.item;
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "preview_rule", data }); } catch (e) { return sentence + '<div class="muted">Die Trefferliste konnte nicht berechnet werden.</div>'; }
    r = (r && r.response) || r || {};
    if (r.empty || r.total === undefined) return sentence;
    const warn = (t) => `<div class="rwarn">${t}</div>`;
    let h = sentence + `<div class="rhead">${r.total === 0 ? "Diese Regel trifft bisher keinen vorhandenen Umsatz." : r.total === 1 ? "Diese Regel würde 1 Umsatz treffen:" : T("Diese Regel würde {a} Umsätze treffen:", { a: r.total })}</div>`;
    const parts = [];
    if (r.changes) parts.push(T("{a} würden bei „Regeln neu anwenden“ neu zugeordnet", { a: r.changes }));
    if (r.same) parts.push(T("{a} sind schon so zugeordnet", { a: r.same }));
    if (r.locked) parts.push(T("{a} von Hand gesetzt (bleiben unverändert)", { a: r.locked }));
    if (r.shadowed) parts.push(T("{a} von einer früheren Regel oder einem Fixposten abgedeckt", { a: r.shadowed }));
    if (parts.length) h += `<div class="muted">${parts.map((x) => `<span class="rpart">${x}</span>`).join("")}</div>`;
    if (r.released) h += `<div class="muted">${T("{a} Umsätze, die bisher durch diese Regel zugeordnet sind, treffen die geänderte Fassung nicht mehr und würden bei „Regeln neu anwenden“ anders zugeordnet.", { a: r.released })}</div>`;
    if (r.warn_many) h += warn(T("Achtung: {a} Treffer sind bisher von Hand oder durch eine andere Regel oder einen Fixposten anders zugeordnet. Prüfe die Beispiele, bevor du speicherst.", { a: r.other }));
    if (r.warn_broad) h += warn(T("Achtung: Die Regel trifft sehr viele Umsätze ({a} von {b}). Ist der Suchtext zu allgemein? Mit „UND enthält“ oder „Enthält nicht“ lässt sie sich eingrenzen.", { a: r.total, b: r.all }));
    if (r.never) h += warn(T("Diese Regel würde nie greifen: Alle passenden Umsätze sind schon zugeordnet durch {a}. Neue Regeln stehen ganz unten; mit „Hoch“ in der Regelliste rückst du sie nach oben, oder ändere den Suchtext.", { a: this.ruleWho(r.shadow_by[0]) }));
    if (r.examples.length) {
      h += table([["Datum"], [d.pattern_in === "amazon" || r.examples.some((e) => e.artikel) ? "Gegenseite / Artikel" : "Gegenseite", "cut cutw"], ["Betrag", "r"], ["Bisher"], ["Wirkung"]],
        r.examples.map((e) => [dateDe(e.date), esc(d.pattern_in === "amazon" && e.artikel ? e.artikel : (e.counterparty || e.purpose || "")), `<span class="${cls(e.amount)}">${eur(e.amount)}</span>`,
          `${NT_ON}${esc(this.nowText(e.now))}${NT_OFF}`, `${NT_ON}${esc(this.ruleStateText(e.state, e.by))}${NT_OFF}`]));
      if (r.truncated) h += `<div class="muted">${T("Gezeigt werden die {a} neuesten von {b} Treffern.", { a: r.examples.length, b: r.total })}</div>`;
    }
    return h;
  }
  /* Erklärung am Umsatz: welche Regel, welcher Textteil, bei Posten die Gründe */
  async do_booking_why(id) {
    let r;
    try { r = await this._hass.callWS({ type: "finanzcheck/call", service: "explain_booking", data: { id } }); } catch (e) { this.toast(e.message || "Fehlgeschlagen", true); return; }
    r = (r && r.response) || r || {};
    const b = this.D.bookings[id] || {}, T = (k, vals) => `${NT_ON}${esc(TL(k, vals))}${NT_OFF}`, li = (t) => `<li>${t}</li>`;
    const where = { counterparty: "in der Gegenseite", purpose: "im Verwendungszweck", both: "im Text (Gegenseite zusammen mit Verwendungszweck)" };
    const found = (list) => list.map((m) => `${ruleTerms(m.term).join("")} ${TL(where[m.in[0]] || where.both)}`).join("; ");
    const out = [];
    let ruleId = null;
    if (r.locked) out.push(li("Kategorie oder Fixposten hast du von Hand gesetzt. Regeln überschreiben das nie."));
    if (r.source === "rule") {
      const x = r.rule; ruleId = x.id;
      out.push(li(T(r.locked ? "Heute würde deine Regel Nr. {a} greifen:" : "Zugeordnet durch deine Regel Nr. {a}:", { a: x.nr ?? "?" })));
      out.push(`<li class="rsent">${ruleSentenceHtml(x, x.category ? this.catName(x.category) : "", x.item ? (this.D.items[x.item]?.name || "") : "")}</li>`);
      if (r.matched.main.length) out.push(li(T("Getroffener Text: {a}", { a: found(r.matched.main) })));
      if (r.matched.and.length) out.push(li(T("Zusätzlich (UND) gefunden: {a}", { a: found(r.matched.and) })));
      out.push(li("Weil diese Regel in der Liste vor allen anderen passenden steht, gilt sie."));
    } else if (r.source === "item") {
      const x = r.item;
      out.push(li(T(r.locked ? "Heute würde der Fixposten {a} passen." : "Zugeordnet zum Fixposten {a}.", { a: x.name })));
      if (x.how === "contract") out.push(li(T("Die Vertragsnummer {a} des Postens steht im Text.", { a: x.value })));
      else if (x.how === "name") out.push(li(T("Der Name des Postens ({a}) steht im Text.", { a: x.value })));
      else out.push(li(T("Wörter aus dem Postennamen stehen im Text: {a}.", { a: x.words.join(", ") }) + " " + (x.plan ? T("Der Betrag {a} passt zum Plan ({b}, Abweichung bis 15 %).", { a: eur(x.amount), b: eur(x.plan) }) : T("Der Betrag {a} passt zu einem früheren oder späteren Plan-Betrag.", { a: eur(x.amount) }))));
      out.push(li("Keine deiner Regeln trifft den Umsatz; deshalb gilt der Fixposten."));
    } else if (r.source === "default") out.push(li(T("Eingebaute Standardregel: {a}. Keine deiner Regeln und kein Fixposten passt. Mit „Regel“ legst du eine eigene Regel an.", { a: r.default })));
    else if (r.source === "transfer") out.push(li("Die IBAN gehört zu einem eigenen Konto, der Umsatz ist eine Umbuchung."));
    else if (!r.locked) out.push(li("Es greift keine Regel und kein Fixposten; der Umsatz bleibt bei „Sonstige Ausgaben“ bzw. „Sonstige Einnahmen“."));
    if (r.matches_stored === false && !r.locked) out.push(li("Hinweis: Die gespeicherte Zuordnung weicht von dieser Rechnung ab (zum Beispiel wurden Regeln geändert). „Regeln neu anwenden“ gleicht das an."));
    const head = `<div class="muted">${esc(dateDe(b.date || ""))} · ${esc(b.counterparty || "")} · ${esc(eur(b.amount || 0))}${b.contracts?.length ? ` · Vertragsnummer: ${esc(b.contracts.join(", "))}` : ""}</div>`;
    const right = ruleId ? btn("Zur Regel", "rule-goto", { id: ruleId }) + btn("Regel bearbeiten", "rule-edit-close", { id: ruleId }) : "";
    this.showInfo("Warum diese Zuordnung?", `${head}<ul class="why">${out.join("")}</ul>`, right, "why");
  }
  do_rule_goto(id) {  // Sprung zur Regel: Reiter Einstellungen/Regeln, Zeile hervorheben und in Sicht rollen
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this._hiRule = id; this._tab = "tools"; this.render();
    const row = this.shadowRoot.querySelector && this.shadowRoot.querySelector(`tr[data-rule="${id}"]`);
    if (row && row.scrollIntoView) row.scrollIntoView({ block: "center" });
  }
  do_rule_edit_close(id) { this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove()); this.do_rule_edit(id); }
  /* Regelformular (neu, aus Umsatz, bearbeiten). pre: Vorbelegung, rid: bei Änderung die Regel-ID */
  ruleForm(pre, rid = null, title = "Neue Regel", note = "", after = null) {
    const cats = this.catOptionsNew("– keine –");
    this.openForm({ title, note, submit: rid ? "Speichern" : "Regel anlegen", wide: true, preview: (v) => this.rulePreviewHtml(v, rid), fields: [
      { n: "pattern", l: "WENN der Text enthält:", v: pre.pattern || "", r: true, h: "z. B. edeka|rewe  –  Groß-/Kleinschreibung und Umlaute egal, ein Teil des Namens reicht, mehrere Begriffe mit | trennen (oder)." },
      { n: "pattern_in", l: "Suchen in:", t: "select", v: pre.pattern_in || "both", o: RULE_SCOPES },
      { n: "and_pattern", l: "UND zusätzlich enthält (optional):", v: pre.and_pattern || "", h: "Die Regel greift nur, wenn auch dieser Text vorkommt, z. B. fressnapf. Mehrere Alternativen mit | trennen." },
      { n: "and_in", l: "UND-Text suchen in:", t: "select", v: pre.and_in || "both", o: RULE_SCOPES },
      { n: "not_pattern", l: "Enthält NICHT (Ausschluss, optional):", v: pre.not_pattern || "", h: "Die Regel greift nicht, wenn dieser Text vorkommt, z. B. tankstelle|pfand. Mehrere mit | trennen." },
      { n: "not_in", l: "Ausschluss suchen in:", t: "select", v: pre.not_in || "both", o: RULE_SCOPES },
      { n: "sign", l: "RICHTUNG: Die Regel gilt für:", t: "select", v: pre.sign || "", o: [["", "Alle Umsätze (Ausgaben und Einnahmen)"], ["out", "Nur Ausgaben (Geld geht raus)"], ["in", "Nur Einnahmen (Geld kommt rein)"]] },
      { n: "category", l: "DANN ordne diesem Umsatz diese Kategorie zu:", t: "select", v: pre.category || "", o: cats },
      { n: "item", l: "oder ordne ihn diesem Fixposten zu (statt Kategorie):", t: "select", v: pre.item || "", o: this.itemOptionsAll() }],
    onSubmit: async (v) => {
      if (!v.pattern.replace(/\|/g, "").trim()) throw new Error("Bitte einen Suchtext eingeben");
      if (!v.category && !v.item) throw new Error("Bitte Kategorie oder Fixposten wählen");
      const andP = (v.and_pattern || "").replace(/\|/g, "").trim() ? v.and_pattern : "", notP = (v.not_pattern || "").replace(/\|/g, "").trim() ? v.not_pattern : "";
      const scopes = { pattern_in: v.pattern_in || "both", and_in: v.and_in || "both", not_in: v.not_in || "both" };
      if (rid) await this.call("update_rule", { id: rid, pattern: v.pattern, category: v.category || null, item: v.item || null, sign: v.sign || null, ...scopes, and_pattern: andP || null, not_pattern: notP || null });
      else await this.call("add_rule", { pattern: v.pattern, ...(v.category ? { category: v.category } : {}), ...(v.item ? { item: v.item } : {}), ...(v.sign ? { sign: v.sign } : {}),
        pattern_in: scopes.pattern_in, ...(andP ? { and_pattern: andP, and_in: scopes.and_in } : {}), ...(notP ? { not_pattern: notP, not_in: scopes.not_in } : {}) });
      this.toast("Regel gespeichert. Auf vorhandene Umsätze wirkt sie erst mit „Regeln neu anwenden“.");
      if (after) setTimeout(after, 80);
    } });
  }
  do_rule_new() { this.ruleForm({}, null, "Neue Regel", "Wenn der Text eines Umsatzes den Suchtext enthält, wird ihm die gewählte Kategorie (oder der Fixposten) zugewiesen. Das Speichern ändert noch nichts: Neue Importe nutzen die Regel sofort, vorhandene Umsätze erst mit „Regeln neu anwenden“ (mit Vorschau). Deine Regeln haben Vorrang vor den Standardregeln."); }
  do_rule_edit(id) { const r = this.D.rules[id]; if (r) this.ruleForm(r, id, "Regel bearbeiten", "Das Speichern ändert noch keine vorhandenen Umsätze. Dafür „Regeln neu anwenden“ wählen: Du siehst vorher, was sich ändert."); }
  do_booking_rule(id) {
    const b = this.D.bookings[id], fold = (t) => String(t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
    const az = (b.amazon && b.amazon.parts) || [];  // Amazon-Umsatz (T-159): Regel auf die Artikelnamen statt auf die Gegenseite
    const azWord = (() => { for (const t of az.map((p) => p.title)) for (const w of fold(t).split(" ")) if (w.length >= 4 && /^[a-z]+$/.test(w)) return w; return ""; })();
    if (azWord) {
      this.ruleForm({ pattern: azWord, pattern_in: "amazon", category: b.locked ? b.category : "", item: b.locked ? b.item : "", sign: b.amount < 0 ? "out" : "in" }, null, "Regel aus diesem Umsatz",
        `Artikel dieses Umsatzes: ${az.map((p) => p.title).join(" · ").slice(0, 300)}. Die Regel sucht im Artikelnamen der Amazon-Bestellung (nicht in der Gegenseite). Kürze den Suchtext auf ein Wort, das nur zu dieser Art von Artikeln passt. Nach dem Speichern „Bestellungen neu zuordnen“ im Reiter Import wählen.`);
      return;
    }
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
      ${table([[""], ["Datum"], ["Gegenseite / Verwendungszweck", "cut cutw"], ["Betrag", "r"], ["Aktuell"], ["Wird geändert zu"], ["Regel", "cut"]], rows)}`, '<button class="b p" data-ra="go">Ausgewählte ändern</button>');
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
  /* Sammelzuweisung des Kontos beim Import (T-103) */
  do_imp_selall() { this._impSel = new Set(((this._dry && this._dry.konten) || []).map((f) => f.datei)); return this.renderImportDry(); }
  do_imp_selnone() { this._impSel = new Set(); return this.renderImportDry(); }
  do_imp_selmissing() { this._impSel = new Set(((this._dry && this._dry.konten) || []).filter((f) => !f.account).map((f) => f.datei)); return this.renderImportDry(); }
  do_imp_assign() {
    const sel = [...(this._impSel || [])];
    const sv = this.shadowRoot.querySelector("#imp_bulk");
    const aid = (sv && sv.value && sv.value !== "__new") ? sv.value : this._impBulk;
    if (!sel.length) { this.toast("Bitte zuerst Dateien markieren", true); return; }
    if (!aid) { this.toast("Bitte ein Konto wählen", true); return; }
    const known = new Set(((this._dry && this._dry.konten) || []).filter((f) => f.how === "erkannt" && f.account && f.account !== aid).map((f) => f.datei));
    const hit = sel.filter((n) => known.has(n));
    let names = sel;
    if (hit.length && !ask(`${hit.length} markierte Datei(en) haben ein am Auszug erkanntes, anderes Konto. Trotzdem überschreiben?`)) names = sel.filter((n) => !known.has(n));
    this._impAcc = { ...(this._impAcc || {}) };
    for (const n of names) this._impAcc[n] = aid;
    this._impSel = new Set();
    this._impBulk = aid;
    this.toast(`Konto für ${names.length} Datei(en) gesetzt`);
    return this.renderImportDry();
  }
  async do_bimport_dry() { this._up = this._up || { statements: [] }; this._upOwn = false; this._impAcc = this._impAcc || {}; return this.renderImportDry(); }  // von Hand abgelegte Importdatei: Schließen löscht sie nicht
  async do_bimport_real(id) {
    const onlyBal = !!this._impSetBal && !(this._dry && (this._dry.neu || this._dry.konto_ergaenzt));
    if (!ask(onlyBal ? "Kontostände jetzt eintragen? Es werden keine neuen Umsätze angelegt. Die Importdatei wird danach gelöscht. Mit „Rückgängig“ im Importprotokoll werden die Stände wieder zurückgenommen." : id === "none" ? "Kontoumsätze ohne Konto importieren? Sie können später einem Konto zugeordnet werden. Die Importdatei wird danach gelöscht." : "Kontoumsätze jetzt wirklich importieren? Die Importdatei wird danach gelöscht.")) return;
    const fa = {}; for (const [k, v] of Object.entries(this._impAcc || {})) if (v) fa[k] = v;
    for (const f of (this._dry && this._dry.konten) || []) if (f.account && !fa[f.datei]) fa[f.datei] = f.account;
    try { const r = await this.call("import_bookings", { dry_run: false, set_balances: !!this._impSetBal, ...(Object.keys(fa).length ? { file_accounts: fa } : {}), ...(id === "none" ? { without_account: true } : {}) }); this._upOwn = false; this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
      // T-117: zuerst kompakt (schmales Fenster): Zusammenfassung und alles, was Aufmerksamkeit braucht; die Details sind eingeklappt und verbreitern das Fenster erst beim Aufklappen
      const nf = (r.dateien || []).length, nSkip = (r.dateien_uebersprungen || []).length;
      this.showInfo("Import erfolgreich", `<div>${r.neu || 0} neue Umsätze importiert.</div>${nf ? `<div class="muted">${nf} Datei(en) verarbeitet.</div>` : ""}${r.konto_ergaenzt ? `<div class="muted">Bei ${r.konto_ergaenzt} vorhandenen Umsätzen wurde das Konto ergänzt.</div>` : ""}${r.duplikate ? `<div class="muted">${r.duplikate} bereits vorhandene Umsätze wurden übersprungen.</div>` : ""}${r.staende_setzen && (r.staende || []).length ? `<div class="muted">${r.staende_zu_setzen ?? r.staende.length} Kontostände gesetzt.</div>` : ""}${r.moegliche_dubletten ? `<div class="err">${r.moegliche_dubletten} mögliche Dubletten bitte prüfen (Reiter Umsätze).</div>` : ""}${nSkip ? `<div class="err">${nSkip} Datei(en) wurden nicht gelesen und übersprungen (siehe Import-Details).</div>` : ""}${this.gapsHtml(r.luecken)}${this.importDetails(r)}`, "", "cmp"); } catch (e) { /* Toast kam schon */ }
  }

  /* ---------- Aktionen: Wertpapierabrechnung (PDF) importieren (T-136) ---------- */
  do_depot_upload() {
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".pdf,application/pdf"; inp.multiple = true;
    inp.addEventListener("change", () => this.depotUploadFiles(Array.from(inp.files || [])));
    inp.click();
  }
  depotUploadRequest(opts) {
    return this._hass.fetchWithAuth
      ? this._hass.fetchWithAuth("/api/finanzcheck/depot_upload", opts)
      : fetch("/api/finanzcheck/depot_upload", { ...opts, headers: { Authorization: `Bearer ${this._hass.auth.data.access_token}` } });
  }
  async depotUploadFiles(files) {
    if (!files.length) return;
    if (files.some((f) => !/\.pdf$/i.test(f.name || ""))) { this.toast("Bitte nur PDF-Dateien der Wertpapierabrechnung wählen", true); return; }
    this.toast("Wertpapierabrechnung wird gelesen und geprüft …");
    const fd = new FormData();
    for (const f of files) fd.append("file", f, f.name);
    let r;
    try { const resp = await this.depotUploadRequest({ method: "POST", body: fd }); r = await resp.json(); } catch (e) { this.toast(e.message || "Upload fehlgeschlagen", true); return; }
    if (!r.ok) {
      this.showInfo("Wertpapierabrechnung abgelehnt (nichts gespeichert)", `${r.error ? `<div class="err">${esc(r.error)}</div>` : ""}${this.skippedFilesHtml(r.skipped)}`);
      return;
    }
    this._dp = { skipped: r.skipped || [], doppelt: r.doppelt || [], create: true }; this._dpOwn = true;
    return this.renderDepotDry();
  }
  /* Prüffenster ohne Import geschlossen: die wartende Datei wird verworfen */
  async discardDepotUpload() {
    if (!this._dpOwn) return;
    this._dpOwn = false; this._dp = null; this._dpDry = null;
    try { await this.depotUploadRequest({ method: "DELETE" }); } catch (e) { /* der nächste Upload ersetzt die Datei ohnehin */ }
  }
  async renderDepotDry() {
    const up = this._dp || { skipped: [], doppelt: [], create: true };
    let dry;
    try { dry = await this.call("import_depot_statements", { dry_run: true, create_positions: up.create !== false }); } catch (e) { return; }
    this._dpDry = dry;
    const ART = { Anlage: "Kauf", Wiederanlage: "Wiederanlage", Verkauf: "Verkauf", "Verkauf mit Kauf": "Verkauf mit Kauf", "Umschichtung Verkauf": "Umschichtung (Verkauf)" };
    const ST = { neu: "neu", vorhanden: "schon vorhanden", doppelt: "doppelt in den Dateien", depot_unbekannt: "Depot unbekannt", position_fehlt: "Position fehlt" };
    const rows = (dry.tabelle || []).map((x) => [dateDe(x.date), `<span class="chip">${esc(ST[x.status] || x.status)}</span>`, esc(x.depot_name || x.depot_nr || ""), esc(x.ud || ""),
      `${esc(x.position_name || x.name || "")}${x.position_new ? '<span class="chip">neue Position</span>' : ""}`, esc(ART[x.art] || x.art), numF(x.units), numF(x.price, 4), eur(x.amount),
      x.fee_included ? eur(x.fee_included) : "", x.tax_info && x.tax_info.steuern ? eur(x.tax_info.steuern) : "", esc(x.reason || "")]);
    const cols = [["Datum"], ["Status"], ["Depot", "cut"], ["UD"], ["Position", "cut cutw"], ["Art"], ["Stück", "r"], ["Kurs", "r"], ["Betrag", "r"], ["Gebühr (Aufschlag)", "r"], ["Steuer", "r"], ["Hinweis", "cut cutw"]];
    const ab = (dry.abgleich || []).map((a) => [esc(a.depot_name || ""), esc(a.ud || ""), esc(a.name || a.isin), dateDe(a.date), numF(a.laut_abrechnung), numF(a.in_finanzcheck),
      a.ok ? '<span class="chip">stimmt</span>' : `<span class="chip warnchip">Abweichung ${numF(a.in_finanzcheck - a.laut_abrechnung)}</span>`]);
    const bad = (dry.abgleich || []).filter((a) => !a.ok).length;
    const sum = `<div>${dry.neu || 0} neue Buchungen${dry.neu ? ` (davon ${dry.wiederanlagen || 0} Wiederanlagen, ${dry.verkaeufe || 0} Verkäufe)` : ""}.</div>
      <div class="muted">${dry.vorhanden || 0} schon vorhanden, ${dry.doppelt || 0} doppelt in den Dateien, ${dry.positionen_neu || 0} neue Positionen.</div>`;
    const files = [...(up.doppelt || []).map((d) => `${esc(String(d.datei).slice(0, 60))} hat denselben Inhalt wie ${esc(String(d.gleich).slice(0, 60))} und wird nur einmal gelesen.`)];
    const oldOv = this.shadowRoot.querySelector(".overlay");
    const pos = this.scrollSnap(oldOv);
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    const ov = this.showInfo("Wertpapierabrechnung geprüft", `${this.skippedFilesHtml(up.skipped)}${files.length ? `<ul>${files.map((f) => `<li>${f}</li>`).join("")}</ul>` : ""}
      ${(dry.hinweise || []).map((h) => `<div class="err">${esc(h)}</div>`).join("")}${sum}
      <div class="bar"><label>Unbekannte Positionen anlegen <select data-act="imp-dp-create"><option value="1" ${up.create !== false ? "selected" : ""}>Ja</option><option value="0" ${up.create === false ? "selected" : ""}>Nein</option></select></label>
      <span class="muted">Positionen werden über Depotnummer, Unterdepot und ISIN zugeordnet. Das Depot muss angelegt sein. „Wiederanlage“ ist ein Kauf aus einer Ausschüttung; die Steuerangaben stehen nur zur Information in der Spalte „Steuer“ der Buchung. Mit „Rückgängig“ im Importprotokoll wird alles wieder entfernt.</span></div>
      ${table(cols, rows)}${dry.tabelle_gekuerzt ? '<div class="muted">Es werden die ersten 400 Zeilen angezeigt.</div>' : ""}
      <h3>Abgleich mit dem Bestand laut Abrechnung</h3>
      ${ab.length ? table([["Depot", "cut"], ["UD"], ["Position", "cut cutw"], ["Stand vom"], ["Laut Abrechnung", "r"], ["In FinanzCheck (nach dem Import)", "r"], ["Ergebnis"]], ab) : '<div class="muted">Kein Bestand zum Abgleichen.</div>'}
      ${bad ? '<div class="muted">Eine Abweichung heißt meist: ältere Abrechnungen oder ein Anfangsbestand fehlen in FinanzCheck, oder eine Buchung wurde von Hand geändert. Der Import ändert dadurch nichts.</div>' : ""}`,
      dry.neu ? btn("Jetzt importieren", "depot-import-real", {}, "p") : "", "imp", () => this.discardDepotUpload());
    this.scrollRestore(ov, pos);
  }
  async do_depot_import_real() {
    const dry = this._dpDry || {};
    if (!ask(`${dry.neu || 0} Buchungen aus den Wertpapierabrechnungen importieren? Mit „Rückgängig“ im Importprotokoll lassen sie sich wieder entfernen.`)) return;
    const create = !(this._dp && this._dp.create === false);
    try {
      const r = await this.call("import_depot_statements", { dry_run: false, create_positions: create });
      this._dpOwn = false; this._dp = null; this._dpDry = null;
      this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
      this.showInfo("Import erfolgreich", `<div>${r.neu || 0} neue Buchungen importiert.</div>${r.positionen_neu ? `<div class="muted">${r.positionen_neu} neue Positionen angelegt.</div>` : ""}${r.vorhanden ? `<div class="muted">${r.vorhanden} schon vorhandene Buchungen wurden übersprungen.</div>` : ""}${(r.abgleich || []).some((a) => !a.ok) ? `<div class="err">${(r.abgleich || []).filter((a) => !a.ok).length} Positionen weichen vom Bestand laut Abrechnung ab (siehe Probelauf).</div>` : ""}<div class="muted">Rückgängig machen: Importprotokoll im Reiter Import.</div>`, "", "cmp");
    } catch (e) { /* Toast kam schon */ }
  }

  /* ---------- Aktionen: Amazon-Bestellungen zuordnen (T-159) ---------- */
  do_amazon_files() {
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".csv,text/csv"; inp.multiple = true;
    inp.addEventListener("change", () => this.amazonReadFiles(Array.from(inp.files || [])));
    inp.click();
  }
  async amazonReadFiles(files) {
    if (!files.length) return;
    const part = {};
    for (const f of files) {
      const t = await f.text();
      const head = t.replace(/^﻿/, "").split("\n", 1)[0];
      if (/Product Name/.test(head) && /Order ID/.test(head)) part.orders_csv = t;
      else if (/Refund Amount/.test(head) && /Order ID/.test(head)) part.refunds_csv = t;
      else { this.toast(TL("„{a}“ ist weder „Order History.csv“ noch „Refund Details.csv“ aus dem Amazon-Export", { a: f.name }), true); return; }
    }
    this._amz = part;
    return this.renderAmazonDry();
  }
  do_amazon_paste() {
    this.openForm({ title: "Text der Amazon-Bestellseite einfügen", submit: "Prüfen", wide: true,
      note: "Amazon öffnen, „Ihre Bestellungen“ (gewünschten Zeitraum wählen, bei vielen Bestellungen Seite für Seite), alles markieren (Strg+A), kopieren (Strg+C) und hier einfügen (Strg+V). Die Seite enthält keine Einzelpreise; eine Aufteilung auf mehrere Kategorien gibt es nur mit den Preisen aus dem Datenexport.",
      fields: [{ n: "text", l: "Text der Seite:", t: "area", v: "" }],
      onSubmit: async (v) => {
        if (!(v.text || "").trim()) throw new Error("Bitte den kopierten Text einfügen");
        this._amz = { page_text: v.text };
        setTimeout(() => this.renderAmazonDry(), 80);
      } });
  }
  do_amazon_rematch() { this._amz = {}; return this.renderAmazonDry(); }
  async renderAmazonDry() {
    let dry;
    try { dry = await this.call("import_amazon", { dry_run: true, ...(this._amz || {}) }); } catch (e) { return; }
    this._amzDry = dry;
    const ex = (dry.beispiele || []).map((x) => [dateDe(x.datum), eur(x.betrag), esc(x.kategorie || ""),
      x.sicher ? '<span class="chip">sicher</span>' : '<span class="chip warnchip">unsicher</span>', esc((x.artikel || []).join(" · ") + (x.weitere ? ` (+${x.weitere})` : ""))]);
    const open = (dry.artikel_ohne_regel || []).map(([t, n]) => `<li>${esc(t)}${n > 1 ? ` (${n}×)` : ""}</li>`).join("");
    this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
    this.showInfo("Amazon-Bestellungen geprüft", `<div>${TH("{a} neue Bestellungen; insgesamt {b} gespeichert.", { a: dry.bestellungen_neu || 0, b: dry.bestellungen_gesamt || 0 })}${dry.bestellungen_ersetzt ? " " + TL("{a} Bestellungen aktualisiert (z. B. mit Preisen oder Warengruppe).", { a: dry.bestellungen_ersetzt }) : ""}${dry.rueckerstattungen ? " " + TL("{a} Rückerstattungen gelesen.", { a: dry.rueckerstattungen }) : ""}</div>
      <div>${TH("{a} Umsätze mit Amazon-Bestellnummer: {b} zugeordnet ({c} sicher, {d} unsicher), {e} ohne passende Bestellung.", { a: dry.umsaetze || 0, b: dry.zugeordnet || 0, c: dry.sicher || 0, d: dry.unsicher || 0, e: dry.ohne_bestellung || 0 })}</div>
      <div class="muted">${TH("„Unsicher“ heißt: der Betrag passt zu keiner Lieferung der Bestellung (z. B. Teil mit Gutschein bezahlt); die Artikel werden dann anteilig angesetzt.")}${dry.ohne_preise ? " " + TH("{a} Umsätze haben Artikel ohne Einzelpreis (Seitentext) und werden nicht aufgeteilt.", { a: dry.ohne_preise }) : ""}${dry.ohne_bestellung ? " " + TH("Umsätze ohne Bestellung: die Bestellung fehlt in den gelesenen Daten (älterer Zeitraum oder Export noch nicht geladen).") : ""}</div>
      <div>${TH("{a} Kategorien ändern sich, {b} Umsätze werden auf mehrere Kategorien aufgeteilt; {c} von dir gesetzte Zuordnungen bleiben unverändert.", { a: dry.kategorie_geaendert || 0, b: dry.aufgeteilt || 0, c: dry.gesperrt || 0 })}</div>
      ${ex.length ? `<h3>Beispiele (neueste zuerst)</h3>${table([["Datum"], ["Betrag", "r"], ["Kategorie", "cut"], ["Sicherheit"], ["Artikel", "cut cutw"]], ex)}` : ""}
      ${open ? `<h3>Artikel ohne Regel (${dry.artikel_ohne_regel_anzahl || 0} verschiedene, die häufigsten)</h3><ul>${open}</ul><div class="muted">Dafür fehlt noch eine Regel mit „Suchen in: Amazon-Artikel“ (Reiter Regeln). Danach hier „Bestellungen neu zuordnen“ wählen. Ohne Regel bleibt die bisherige Kategorie (meist Online-Shopping).</div>` : ""}`,
      dry.zugeordnet ? btn("Jetzt zuordnen", "amazon-import-real", {}, "p") : (dry.bestellungen_neu ? btn("Bestellungen speichern", "amazon-import-real", {}, "p") : ""), "imp");
  }
  async do_amazon_import_real() {
    const dry = this._amzDry || {};
    if (!ask(`${dry.bestellungen_neu || 0} neue Bestellungen speichern und ${dry.zugeordnet || 0} Umsätze zuordnen? Mit „Amazon-Daten entfernen“ lässt sich das wieder zurücknehmen (vorher ist ein Export unter „Einstellungen“ sinnvoll).`)) return;
    try {
      const r = await this.call("import_amazon", { dry_run: false, ...(this._amz || {}) });
      this._amz = null; this._amzDry = null;
      this.shadowRoot.querySelectorAll(".overlay").forEach((o) => o.remove());
      this.showInfo("Amazon-Bestellungen zugeordnet", `<div>${TH("{a} neue Bestellungen gespeichert; {b} Umsätze zugeordnet, {c} Kategorien geändert, {d} aufgeteilt.", { a: r.bestellungen_neu || 0, b: r.zugeordnet || 0, c: r.kategorie_geaendert || 0, d: r.aufgeteilt || 0 })}</div><div class="muted">${TH("Prüfen im Reiter Umsätze (Zeichen „Amazon“ am Umsatz; mit der Maus über das Zeichen siehst du die Artikel).")}</div>`, "", "cmp");
    } catch (e) { /* Toast kam schon */ }
  }
  async do_amazon_clear() {
    let dry;
    try { dry = await this.call("clear_amazon", { dry_run: true }); } catch (e) { return; }
    if (!dry.bestellungen && !dry.umsaetze) { this.toast("Es sind keine Amazon-Daten gespeichert"); return; }
    if (!ask(`${dry.bestellungen} gespeicherte Bestellungen entfernen, bei ${dry.umsaetze} Umsätzen die Amazon-Zuordnung entfernen und ${dry.aufteilungen} automatische Aufteilungen aufheben? Von Hand gesetzte Kategorien bleiben.`)) return;
    try { const r = await this.call("clear_amazon", { dry_run: false }); this.toast(TL("Amazon-Daten entfernt ({a} Umsätze)", { a: r.umsaetze })); } catch (e) { /* Toast kam schon */ }
  }

  /* ---------- Amazon: Warengruppen und gelernte Regeln (T-162) ---------- */
  async do_amazon_groups() {
    let r;
    try { r = await this.call("amazon_groups", {}); } catch (e) { return; }
    const known = r.gruppen || [], all = known.filter((g) => g.umsaetze > 0);  // Gruppen ohne Umsatz ändern nichts und bleiben ausgeblendet
    if (!known.length) { this.showInfo("Amazon-Warengruppen", '<div class="muted">Noch keine Warengruppen bekannt. Zuerst „Order History.csv“ aus dem Amazon-Export einlesen (der kopierte Seitentext enthält keine Warengruppen).</div>'); return; }
    const done = all.filter((g) => g.kategorie).length, showAll = !!this._agAll;
    const list = showAll ? all : all.filter((g) => !g.kategorie);
    this._ag = list;
    const cats = [["", "– keine –"], ...this.catOptions()];
    const tip = (g) => esc((g.beispiele || []).join("\n") + (g.weitere ? "\n" + TL("… und {n} weitere Artikel", { n: g.weitere }) : ""));
    const rows = list.map((g, i) => [esc(g.gruppe), `<span title="${tip(g)}" style="cursor:help;border-bottom:1px dotted currentColor">${g.artikel}</span>`, String(g.umsaetze),
      `<select data-grp="${i}">${cats.map(([v, l]) => `<option value="${esc(v)}" ${v === (g.kategorie || g.vorschlag || "") ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`,
      !g.kategorie && g.vorschlag ? '<span class="chip">Vorschlag</span>' : ""]);
    const toggle = done ? btn(showAll ? "Nur offene Gruppen zeigen" : TL("Zugeordnete Gruppen zeigen ({n})", { n: done }), "amazon-groups-toggle", {}) : "";
    const body = list.length ? table([["Warengruppe", "cut"], ["Artikel", "r"], ["Umsätze", "r"], ["Kategorie"], [""]], rows)
      : '<div class="muted">Alle Warengruppen mit Umsätzen sind zugeordnet. Über „Zugeordnete Gruppen zeigen“ kannst du sie ändern.</div>';
    this.showInfo("Amazon-Warengruppen zuordnen", `<div class="muted">Amazon ordnet jeden Artikel einer Warengruppe zu. Wähle je Gruppe die Kategorie: Sie gilt für alle Artikel dieser Gruppe, auch bei späteren Importen. Eigene Regeln auf Artikelnamen (Reiter Regeln) haben Vorrang. Fahre mit der Maus über die Artikelanzahl, um die Artikel der Gruppe zu sehen. Ein Vorschlag aus deinen Kategorien ist vorbelegt; ändere ihn nach Bedarf, „– keine –“ lässt die Gruppe ohne Zuordnung und sie bleibt in dieser Liste. Bereits zugeordnete Gruppen und Gruppen ohne Umsatz sind ausgeblendet. Danach siehst du im Probelauf, was sich ändert.</div>
      ${body}`, toggle + (list.length ? btn("Speichern und neu zuordnen", "amazon-groups-save", {}, "p") : ""), "imp");
  }
  async do_amazon_groups_toggle() {
    this._agAll = !this._agAll;
    const ov = Array.from(this.shadowRoot.querySelectorAll(".overlay")).pop();
    if (ov) ov.remove();
    return this.do_amazon_groups();
  }
  async do_amazon_groups_save() {
    const ov = Array.from(this.shadowRoot.querySelectorAll(".overlay")).pop();
    const groups = {};
    ov.querySelectorAll("select[data-grp]").forEach((sel) => { const g = (this._ag || [])[Number(sel.getAttribute("data-grp"))]; if (g) groups[g.gruppe] = sel.value || ""; });
    try { await this.call("set_amazon_groups", { groups }); } catch (e) { return; }
    this._amz = {};
    return this.renderAmazonDry();
  }
  async do_amazon_learn() {
    let r;
    try { r = await this.call("amazon_learn", {}); } catch (e) { return; }
    const list = r.vorschlaege || [];
    this._al = list;
    const rows = list.map((v, i) => [`<input type="checkbox" data-al="${i}" checked>`, esc(v.pattern), esc(this.catName(v.category)), esc(`${v.treffer} von ${v.gesamt}`), String(v.offen), esc((v.beispiele || []).join(" · "))]);
    this.showInfo("Amazon-Artikelregeln vorschlagen", `<div class="muted">FinanzCheck zählt lokal (ohne KI und ohne Internet), wie oft du Amazon-Umsätze mit demselben Wort im Artikelnamen gleich zugeordnet hast (mindestens 3-mal und zu mindestens 80 % gleich). Gibt es dazu noch andere Umsätze, wird eine Regel vorgeschlagen. Mit „Ausgewählte Regeln anlegen“ entstehen Regeln mit „Suchen in: Amazon-Artikel“; danach zeigt der Probelauf, was sich ändert.</div>
      ${list.length ? table([[""], ["Artikelname enthält", "cut"], ["Kategorie", "cut"], ["bisher gleich zugeordnet"], ["andere Umsätze", "r"], ["Beispiele", "cut cutw"]], rows) : '<div class="muted">Keine Vorschläge: Es gibt kein Wort, das in mindestens 3 von dir zugeordneten Amazon-Umsätzen gleich eingeordnet wurde und noch andere Umsätze betrifft. Ordne zuerst einige Amazon-Umsätze von Hand zu.</div>'}`,
      list.length ? btn("Ausgewählte Regeln anlegen", "amazon-learn-save", {}, "p") : "", "imp");
  }
  async do_amazon_learn_save() {
    const ov = Array.from(this.shadowRoot.querySelectorAll(".overlay")).pop();
    const chosen = [];
    ov.querySelectorAll("input[data-al]").forEach((c) => { if (c.checked) { const v = (this._al || [])[Number(c.getAttribute("data-al"))]; if (v) chosen.push({ pattern: v.pattern, category: v.category }); } });
    if (!chosen.length) { this.toast("Keine Regel ausgewählt", true); return; }
    try { await this.call("add_amazon_rules", { rules: chosen }); } catch (e) { return; }
    this._amz = {};
    return this.renderAmazonDry();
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
    inp.type = "file"; inp.accept = ".zip,.fcbak,application/zip";
    inp.addEventListener("change", () => this.restorePreview((inp.files || [])[0]));
    inp.click();
  }
  /* Verschlüsselter Export (T-013): Passwort wird im Browser abgefragt und nur für diese Anfrage gesendet */
  do_export_enc() {
    this.openForm({ title: "Verschlüsselter Export", note: "Die Sicherung wird mit AES-256 verschlüsselt (Datei .fcbak). Ohne das Passwort ist sie nicht lesbar; es wird nirgends gespeichert. Bitte gut merken: bei Verlust gibt es keine Wiederherstellung.", fields: [
      { n: "pw", l: "Passwort (mindestens 8 Zeichen)", t: "password", r: true }, { n: "pw2", l: "Passwort wiederholen", t: "password", r: true }],
    onSubmit: async (v) => {
      if (v.pw !== v.pw2) throw new Error("Die Passwörter stimmen nicht überein");
      this.toast("Verschlüsselter Export wird erstellt …");
      const opts = { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password: v.pw }) };
      const resp = this._hass.fetchWithAuth ? await this._hass.fetchWithAuth("/api/finanzcheck/export", opts)
        : await fetch("/api/finanzcheck/export", { ...opts, headers: { ...opts.headers, Authorization: `Bearer ${this._hass.auth.data.access_token}` } });
      if (!resp.ok) { let m = "Export fehlgeschlagen"; try { m = (await resp.json()).error || m; } catch (e) { /* Text bleibt */ } throw new Error(m); }
      const url = URL.createObjectURL(await resp.blob());
      const a = document.createElement("a"); a.href = url; a.download = `finanzcheck_export_${new Date().toISOString().slice(0, 10)}.fcbak`;
      document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 10000);
      this.toast("Verschlüsselter Export heruntergeladen");
    } });
  }
  async postRestore(file, apply, password) {
    const fd = new FormData();
    fd.append("file", file, file.name);
    if (password) fd.append("password", password);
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
    try { r = await this.postRestore(file, false, this._restorePw); } catch (e) { this.toast(e.message || "Wiederherstellung fehlgeschlagen", true); return; }
    if (!r.ok && r.password_required) {
      this._restorePw = "";
      this.openForm({ title: "Passwort für die Sicherung", note: r.error || "", fields: [{ n: "pw", l: "Passwort", t: "password", r: true }], submit: "Prüfen",
        onSubmit: (v) => { this._restorePw = v.pw; return this.restorePreview(file); } });
      return;
    }
    if (!r.ok) { this.showInfo("Wiederherstellung abgelehnt (nichts geändert)", `<div class="err">${esc(r.error || "")}</div>`); return; }
    this._restore = { file, password: this._restorePw || "" };
    this._restorePw = "";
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
    try { r = await this.postRestore(file, true, this._restore.password); } catch (e) { this.toast(e.message || "Wiederherstellung fehlgeschlagen", true); return; }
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
  "Ausgabe oder Einnahme erfassen": "Record an expense or income",
  "Feste Einnahmen (Gehalt, Rente …)": "Fixed income (salary, pension …)", "Einnahmen gesamt": "Total income", "Ausgaben gesamt": "Total expenses",
  "Saldo (Einnahmen − Ausgaben)": "Balance (income − expenses)", "Umbuchungen (eingehend)": "Transfers (incoming)", "Saldo nach Umbuchungen": "Balance after transfers",
  "Saldo und Umbuchungen": "Balance and transfers", "Einnahmen nach Quelle": "Income by source", "– kein Fixposten –": "– no fixed item –",
  "Aufteilen": "Split", "Aufteilung": "Split", "aufgeteilt ({a})": "split ({a})", "aufgeteilt": "split", "Auf mehrere Kategorien aufgeteilt": "Split across several categories", "Umsatz aufteilen": "Split transaction",
  "– wählen –": "– choose –", "Notiz (optional)": "Note (optional)", "Den noch offenen Rest dieser Zeile zuschlagen": "Add the remaining amount to this row", "Rest": "Rest",
  "Zeile entfernen": "Remove row", "+ Zeile hinzufügen": "+ Add row", "Gleichmäßig verteilen": "Distribute evenly", "Aufteilung aufheben": "Remove split", "Aufteilung gespeichert": "Split saved",
  "Aufteilung aufgehoben": "Split removed", "Die Aufteilung wirklich aufheben? Der Umsatz wird danach wie ein neuer Umsatz einer Kategorie zugeordnet.": "Really remove the split? The transaction will then be categorised like a new transaction.",
  "Eine Aufteilung braucht mindestens 2 Zeilen": "A split needs at least 2 rows", "Höchstens 20 Teile": "At most 20 parts", "Bitte für jede Zeile eine Kategorie wählen": "Please choose a category for every row",
  "Bitte für jede Zeile einen Betrag ungleich 0 eintragen": "Please enter a non-zero amount for every row", "Der Rest muss 0 sein (jetzt {a})": "The remainder must be 0 (now {a})",
  "Beträge ohne Vorzeichen eintragen ({a}); ein Rabatt oder Pfand zählt mit Minus. Die Summe muss {b} ergeben.": "Enter amounts without a sign ({a}); a discount or deposit counts with a minus. The sum must be {b}.",
  "Rest: {a} {b}": "Remainder: {a} {b}",
  "Bestand (Stück / Anteile, optional)": "Holding (units, optional)", "Vorhandener Bestand: FinanzCheck legt damit gleich eine erste Kaufbuchung an.": "Existing holding: FinanzCheck creates a first buy booking with it.",
  "Kaufkurs pro Stück ({a}, mit Bestand nötig)": "Buy price per unit ({a}, required with holding)", "Kaufdatum (mit Bestand)": "Buy date (with holding)",
  "Für den Bestand bitte den Kaufkurs eintragen": "Please enter the buy price for the holding", "Der Bestand muss größer 0 sein": "The holding must be greater than 0", "– kein Fixposten (zuerst im Reiter Posten anlegen) –": "– no fixed item (create one in the Items tab first) –",
  "Fixposten, z. B. Gehalt oder Rente: der Umsatz zählt dann als feste Einnahme bzw. Fixposten": "Fixed item, e.g. salary or pension: the transaction then counts as fixed income or fixed expense", "Quelle": "Source",
  "Einnahmen und Ausgaben ohne Umbuchungen zwischen eigenen Konten. „Saldo nach Umbuchungen“ ist die Veränderung des Kontos, auf dem die Umsätze stehen.": "Income and expenses exclude transfers between your own accounts. “Balance after transfers” is the change of the account the transactions belong to.", "Hinzufügen": "Add", "Laufende Ausgaben und Einnahmen nach Kategorie": "Running expenses and income by category",
  "Kontoauszug und Werkzeuge": "Bank statement and tools", "Eigene Regeln": "Own rules", "{n} Umsätze im Monat": "{n} transactions this month", "Anzeige": "View",
  "Alle": "All", "Offen (ohne Zuordnung)": "Open (unassigned)", "Laufende Ausgaben": "Running expenses", "Fixposten (Bank)": "Fixed items (bank)", "Umbuchungen": "Transfers", "Umbuchungen (abgehend)": "Transfers (outgoing)",
  "Sonstige Einnahmen": "Other income", "Manuell erfasst": "Recorded by hand", "Offen": "Open", "Beschreibung, z. B. Einkaufen Edeka": "Description, e.g. Groceries",
  "Regel": "Rule", "Bearbeiten": "Edit", "Löschen": "Delete", "Archivieren": "Archive", "Aktivieren": "Activate", "Korrigieren": "Correct", "Buchung": "Booking", "Buchungen": "Bookings", "Kurs": "Price",
  "Umbuchung → {a}": "Transfer → {a}", "Umbuchung → {a} ✓": "Transfer → {a} ✓", "ohne Kategorie": "no category", "Bank": "Bank",
  "Kontoauszug oder Umsatz-Export hochladen (PDF, CSV, CAMT oder MT940)": "Upload bank statement or transaction export (PDF, CSV, CAMT or MT940)", "Datei(en)": "File(s)", "Erkannte Umsätze ({n})": "Detected transactions ({n})", "Angezeigt werden die ersten {a} von {b}.": "Showing the first {a} of {b}.", "CSV-Profile": "CSV profiles", "Spalten": "Columns", "Zuletzt genutzt": "Last used", "(ohne Name)": "(no name)", "Umbenennen": "Rename", "Noch keine CSV-Zuordnung gemerkt.": "No CSV mapping remembered yet.", "Beim ersten Import einer CSV-Datei merkt sich FinanzCheck die Zuordnung der Spalten. Eine Datei mit denselben Spaltenköpfen wird danach automatisch so gelesen. Hier kannst du einem Profil einen Namen geben oder es löschen, wenn die Zuordnung nicht mehr stimmt (die nächste Datei wird dann wieder neu erkannt). Es bleiben höchstens 10 Profile.": "When you first import a CSV file, FinanzCheck remembers the column mapping. A file with the same column headers is then read that way automatically. Here you can name a profile or delete it if the mapping is no longer right (the next file is then detected afresh). At most 10 profiles are kept.", "CSV-Profil umbenennen": "Rename CSV profile", "Name (z. B. die Bank)": "Name (e.g. the bank)", "Bitte einen Namen eingeben": "Please enter a name", "Dieses CSV-Profil löschen? Die nächste Datei mit diesen Spalten wird wieder automatisch erkannt.": "Delete this CSV profile? The next file with these columns will be detected automatically again.", "unbekannt": "unknown", "Dateien": "Files", "Format": "Format", "Dateiname nicht gespeichert (Import vor dieser Version).": "File name not saved (import before this version).", "CSV": "CSV", "PDF": "PDF", "PDF (VR-Bank)": "PDF (VR bank)", "PDF (Sparkasse)": "PDF (Sparkasse)", "Regeln neu anwenden": "Re-apply rules", "Umbuchungen auf Konten verbuchen …": "Post transfers to accounts …",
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
  "Kategorien": "Categories", "Posten": "Items", "Ist-Beträge": "Actual amounts", "Konten": "Accounts", "Kontostände": "Account balances", "Umsätze": "Transactions", "Regeln": "Rules", "Amazon-Bestellungen": "Amazon orders",
  "{a} neue Bestellungen; insgesamt {b} gespeichert.": "{a} new orders; {b} stored in total.",
  "{a} Bestellungen aktualisiert (z. B. mit Preisen oder Warengruppe).": "{a} orders updated (e.g. with prices or product group).",
  "{a} Rückerstattungen gelesen.": "{a} refunds read.",
  "{a} Umsätze mit Amazon-Bestellnummer: {b} zugeordnet ({c} sicher, {d} unsicher), {e} ohne passende Bestellung.": "{a} transactions with an Amazon order number: {b} assigned ({c} certain, {d} uncertain), {e} without a matching order.",
  "„Unsicher“ heißt: der Betrag passt zu keiner Lieferung der Bestellung (z. B. Teil mit Gutschein bezahlt); die Artikel werden dann anteilig angesetzt.": "“Uncertain” means the amount matches no delivery of the order (e.g. partly paid with a gift card); the items are then allocated proportionally.",
  "{a} Umsätze haben Artikel ohne Einzelpreis (Seitentext) und werden nicht aufgeteilt.": "{a} transactions have items without a single price (page text) and are not split.",
  "Umsätze ohne Bestellung: die Bestellung fehlt in den gelesenen Daten (älterer Zeitraum oder Export noch nicht geladen).": "Transactions without an order: the order is missing in the data read (older period or export not loaded yet).",
  "{a} Kategorien ändern sich, {b} Umsätze werden auf mehrere Kategorien aufgeteilt; {c} von dir gesetzte Zuordnungen bleiben unverändert.": "{a} categories change, {b} transactions are split across several categories; {c} assignments you set yourself stay unchanged.",
  "{a} neue Bestellungen speichern und {b} Umsätze zuordnen? Mit „Amazon-Daten entfernen“ lässt sich das wieder zurücknehmen (vorher ist ein Export unter „Einstellungen“ sinnvoll).": "Save {a} new orders and assign {b} transactions? “Remove Amazon data” undoes this (an export under “Settings” beforehand is a good idea).",
  "{a} neue Bestellungen gespeichert; {b} Umsätze zugeordnet, {c} Kategorien geändert, {d} aufgeteilt.": "{a} new orders stored; {b} transactions assigned, {c} categories changed, {d} split.",
  "Prüfen im Reiter Umsätze (Zeichen „Amazon“ am Umsatz; mit der Maus über das Zeichen siehst du die Artikel).": "Check in the Transactions tab (the “Amazon” mark on a transaction; hover over it to see the items).",
  "{a} gespeicherte Bestellungen entfernen, bei {b} Umsätzen die Amazon-Zuordnung entfernen und {c} automatische Aufteilungen aufheben? Von Hand gesetzte Kategorien bleiben.": "Remove {a} stored orders, remove the Amazon assignment from {b} transactions and undo {c} automatic splits? Categories set by hand stay.",
  "Amazon-Daten entfernt ({a} Umsätze)": "Amazon data removed ({a} transactions)",
  "„{a}“ ist weder „Order History.csv“ noch „Refund Details.csv“ aus dem Amazon-Export": "“{a}” is neither “Order History.csv” nor “Refund Details.csv” from the Amazon export",
  "Amazon: {a} Artikel": "Amazon: {a} items",
  "Amazon (unsicher): {a} Artikel": "Amazon (uncertain): {a} items",
  "Artikel": "Items",
  "Amazon öffnen, „Ihre Bestellungen“ (gewünschten Zeitraum wählen, bei vielen Bestellungen Seite für Seite), alles markieren (Strg+A), kopieren (Strg+C) und hier einfügen (Strg+V). Die Seite enthält keine Einzelpreise; eine Aufteilung auf mehrere Kategorien gibt es nur mit den Preisen aus dem Datenexport.": "Open Amazon, “Your Orders” (choose the period, page by page if there are many orders), select all (Ctrl+A), copy (Ctrl+C) and paste here (Ctrl+V). The page has no single prices; splitting across several categories is only possible with the prices from the data export.",
  "Ordnet Umsätze von Amazon (mit Bestellnummer im Buchungstext) den bestellten Artikeln zu. Zwei Wege: (1) Amazon-Datenexport („Meine Daten anfordern“, Kategorie Bestellungen): die Dateien „Order History.csv“ und optional „Refund Details.csv“ wählen; sie enthalten Preise je Artikel, deshalb kann ein Umsatz genau auf Artikel und Kategorien aufgeteilt werden. (2) Schnell: im Browser die Seite „Ihre Bestellungen“ öffnen, alles markieren (Strg+A), kopieren (Strg+C) und hier einfügen; dort stehen keine Einzelpreise. Danach legst du im Reiter Regeln Regeln mit „Suchen in: Amazon-Artikel“ an (z. B. „batterie|akku“ → Haushalt). Passen die Artikel eines Umsatzes zu mehreren Kategorien, wird er (nur mit Preisen aus dem Export) automatisch aufgeteilt. Von Hand gesetzte Kategorien und eigene Aufteilungen bleiben unverändert. Es werden keine Zugangsdaten zu Amazon gebraucht; die Dateien holst du selbst.": "Assigns Amazon transactions (with an order number in the booking text) to the ordered items. Two ways: (1) Amazon data export (“Request your data”, category Orders): choose the files “Order History.csv” and optionally “Refund Details.csv”; they contain prices per item, so a transaction can be split exactly across items and categories. (2) Quick: open “Your Orders” in the browser, select everything (Ctrl+A), copy (Ctrl+C) and paste it here; there are no single prices on that page. Then create rules in the Rules tab with “Search in: Amazon items” (e.g. “battery|akku” → Household). If the items of a transaction belong to several categories, it is split automatically (only with prices from the export). Categories set by hand and your own splits stay unchanged. No Amazon credentials are needed; you fetch the files yourself.",
  "Artikel dieses Umsatzes: {a}. Die Regel sucht im Artikelnamen der Amazon-Bestellung (nicht in der Gegenseite). Kürze den Suchtext auf ein Wort, das nur zu dieser Art von Artikeln passt. Nach dem Speichern „Bestellungen neu zuordnen“ im Reiter Import wählen.": "Items of this transaction: {a}. The rule searches the product name of the Amazon order (not the counterparty). Shorten the search text to a word that only fits this kind of item. After saving, choose “Reassign orders” in the Import tab.",
  "Du hast die Zuordnung eines Amazon-Umsatzes geändert. Es gibt {n} weitere Amazon-Umsätze, deren Artikelname „{p}“ enthält.": "You changed the assignment of an Amazon transaction. There are {n} more Amazon transactions whose product name contains “{p}”.",
  "Wenn der Artikelname „{p}“ enthält, dann „{k}“.": "If the product name contains “{p}”, then “{k}”.",
  "Gegenseite / Artikel": "Counterparty / item",
  "Warengruppen zuordnen …": "Assign product groups …",
  "Regeln vorschlagen …": "Suggest rules …",
  "Damit du nicht jeden Artikel einzeln regeln musst: „Warengruppen zuordnen …“ ordnet ganze Amazon-Warengruppen (z. B. Küche) einer Kategorie zu (nur mit dem Datenexport). „Regeln vorschlagen …“ lernt Artikelregeln aus deinen bisherigen Zuordnungen.": "So you do not have to set up every item: “Assign product groups …” assigns whole Amazon product groups (e.g. Kitchen) to a category (data export only). “Suggest rules …” learns item rules from your earlier assignments.",
  "Amazon-Warengruppen": "Amazon product groups",
  "… und {n} weitere Artikel": "… and {n} more items",
  "Zugeordnete Gruppen zeigen ({n})": "Show assigned groups ({n})",
  "Nur offene Gruppen zeigen": "Show open groups only",
  "Alle Warengruppen mit Umsätzen sind zugeordnet. Über „Zugeordnete Gruppen zeigen“ kannst du sie ändern.": "All product groups with bookings are assigned. Use “Show assigned groups” to change them.",
  "Noch keine Warengruppen bekannt. Zuerst „Order History.csv“ aus dem Amazon-Export einlesen (der kopierte Seitentext enthält keine Warengruppen).": "No product groups known yet. First read “Order History.csv” from the Amazon export (the copied page text has no product groups).",
  "Amazon-Warengruppen zuordnen": "Assign Amazon product groups",
  "Amazon ordnet jeden Artikel einer Warengruppe zu. Wähle je Gruppe die Kategorie: Sie gilt für alle Artikel dieser Gruppe, auch bei späteren Importen. Eigene Regeln auf Artikelnamen (Reiter Regeln) haben Vorrang. Fahre mit der Maus über die Artikelanzahl, um die Artikel der Gruppe zu sehen. Ein Vorschlag aus deinen Kategorien ist vorbelegt; ändere ihn nach Bedarf, „– keine –“ lässt die Gruppe ohne Zuordnung und sie bleibt in dieser Liste. Bereits zugeordnete Gruppen und Gruppen ohne Umsatz sind ausgeblendet. Danach siehst du im Probelauf, was sich ändert.": "Amazon puts every item into a product group. Choose a category per group: it applies to all items of that group, also in later imports. Your own rules on item names (Rules tab) take precedence. Hover over the item count to see the items of the group. A suggestion from your categories is preselected; change it as needed, “– none –” leaves the group unassigned and it stays in this list. Groups that are already assigned and groups without bookings are hidden. Afterwards the dry run shows what changes.",
  "Warengruppe": "Product group",
  "Speichern und neu zuordnen": "Save and reassign",
  "Amazon-Artikelregeln vorschlagen": "Suggest Amazon item rules",
  "FinanzCheck zählt lokal (ohne KI und ohne Internet), wie oft du Amazon-Umsätze mit demselben Wort im Artikelnamen gleich zugeordnet hast (mindestens 3-mal und zu mindestens 80 % gleich). Gibt es dazu noch andere Umsätze, wird eine Regel vorgeschlagen. Mit „Ausgewählte Regeln anlegen“ entstehen Regeln mit „Suchen in: Amazon-Artikel“; danach zeigt der Probelauf, was sich ändert.": "FinanzCheck counts locally (no AI, no internet) how often you assigned Amazon transactions with the same word in the item name the same way (at least 3 times and at least 80 % equal). If there are other transactions with that word, a rule is suggested. “Create selected rules” creates rules with “Search in: Amazon items”; the dry run then shows what changes.",
  "Artikelname enthält": "Item name contains",
  "andere Umsätze": "other transactions",
  "Beispiele": "Examples",
  "Keine Vorschläge: Es gibt kein Wort, das in mindestens 3 von dir zugeordneten Amazon-Umsätzen gleich eingeordnet wurde und noch andere Umsätze betrifft. Ordne zuerst einige Amazon-Umsätze von Hand zu.": "No suggestions: there is no word that you assigned the same way in at least 3 Amazon transactions and that also affects other transactions. First assign a few Amazon transactions by hand.",
  "Ausgewählte Regeln anlegen": "Create selected rules",
  "Keine Regel ausgewählt": "No rule selected",
  "Amazon-Bestellungen zuordnen": "Assign Amazon orders", "Amazon-Datei(en) wählen …": "Choose Amazon file(s) …", "Text der Bestellseite einfügen …": "Paste order page text …",
  "Bestellungen neu zuordnen": "Reassign orders", "Amazon-Daten entfernen": "Remove Amazon data", "Amazon-Artikel (Artikelnamen der Bestellung)": "Amazon items (product names of the order)",
  "die Artikelnamen der Amazon-Bestellung": "the product names of the Amazon order", "Text der Amazon-Bestellseite einfügen": "Paste text of the Amazon order page",
  "Text der Seite:": "Page text:", "Amazon-Bestellungen geprüft": "Amazon orders checked", "Amazon-Bestellungen zugeordnet": "Amazon orders assigned",
  "Jetzt zuordnen": "Assign now", "Bestellungen speichern": "Save orders", "Bitte den kopierten Text einfügen": "Please paste the copied text",
  "Es sind keine Amazon-Daten gespeichert": "No Amazon data is stored", "Beispiele (neueste zuerst)": "Examples (newest first)", "Sicherheit": "Certainty", "sicher": "certain", "unsicher": "uncertain",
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
  "Datei": "File", "Zeitraum": "Period", "Saldo": "Balance check", "Anschluss": "Continuity", "Probelauf Import": "Import dry run", "Import-Details": "Import details", "{a} Datei(en) wurden nicht gelesen und übersprungen:": "{a} file(s) were not read and skipped:", "übersprungen": "skipped", "Nicht gelesene Dateien": "Files not read", "kein bekanntes Kontoauszug-Layout": "no known bank statement layout", "keine Umsätze gefunden": "no transactions found", "Technische Angaben": "Technical details", "Keine Angaben.": "No details.", "Angabe": "Item", "Neue Umsätze": "New bookings", "Bereits vorhanden (übersprungen)": "Already present (skipped)", "davon gleiche Kennung": "of which same reference", "davon gleicher Umsatz": "of which same booking", "davon gleicher Umsatz, Text anders geschrieben": "of which same booking, text written differently", "Mögliche Dubletten (bitte prüfen)": "Possible duplicates (please check)", "Umbuchungen": "Transfers", "Fixposten zugeordnet": "Fixed items matched", "Manuelle Einträge zugeordnet": "Manual entries matched", "Konto bei vorhandenen Umsätzen ergänzt": "Account added to existing bookings", "Gleiche Umsätze auf anderem Konto": "Same bookings on another account", "Früher gelöschte Umsätze übersprungen": "Previously deleted bookings skipped", "Kategorien der neuen Umsätze": "Categories of the new bookings", "Übersprungene Umsätze": "Skipped bookings", "Import erfolgreich": "Import successful", "{a} neue Umsätze importiert.": "{a} new bookings imported.", "Bei {a} vorhandenen Umsätzen wurde das Konto ergänzt.": "The account was added to {a} existing bookings.", "{a} bereits vorhandene Umsätze wurden übersprungen.": "{a} existing bookings were skipped.", "{a} mögliche Dubletten bitte prüfen (Reiter Umsätze).": "{a} possible duplicates, please check (Bookings tab).", "Dateien: {a}": "Files: {a}", "Hinweis:": "Note:",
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
  "Kurs setzen": "Set price", "Teilzahlung:": "Partial payment:",
  "Watchlist": "Watchlist", "+ Zur Watchlist": "+ Add to watchlist", "Neu auf der Watchlist": "New on the watchlist", "Watchlist-Eintrag bearbeiten": "Edit watchlist entry",
  "Beobachtete Werte ohne Bestand: sie zählen nicht zum Depotwert. Mit „In Bestand übernehmen“ wird daraus eine normale Position; eine Kaufbuchung legst du danach wie gewohnt an.": "Watched values without holdings: they do not count towards the portfolio value. “Take into holdings” turns it into a normal position; you then add a purchase as usual.",
  "Währung": "Currency", "Kursziele": "Price targets", "unter Untergrenze": "below lower limit", "In Bestand übernehmen": "Take into holdings", "Entfernen": "Remove",
  "Position übernommen": "Position taken over", "Entfernt": "Removed", "Von der Watchlist entfernen? Die Position wird archiviert.": "Remove from the watchlist? The position will be archived.",
  "Währung der Kursquelle (leer = Währung von Home Assistant; andere Währungen werden zum Tageskurs umgerechnet)": "Currency of the price source (empty = Home Assistant currency; other currencies are converted at the daily rate)",
  "z. B. USD. Kurse, die du von Hand einträgst, gibst du in der Heimatwährung ein.": "e.g. USD. Prices you enter by hand are entered in the home currency.",
  "Krypto: Yahoo-Symbol eintragen, z. B. BTC-EUR oder ETH-EUR (ohne ISIN).": "Crypto: enter the Yahoo symbol, e.g. BTC-EUR or ETH-EUR (no ISIN needed).",
  "Nur beobachten (Watchlist, kein Bestand)": "Watch only (watchlist, no holdings)", "Anlageklasse (optional, z. B. ETF, Krypto)": "Asset class (optional, e.g. ETF, crypto)",
  "Kurssymbol (optional, z. B. BTC-EUR für Krypto; sonst über die ISIN)": "Price symbol (optional, e.g. BTC-EUR for crypto; otherwise via ISIN)",
  "Vergleichswert (z. B. Welt-ETF auf der Watchlist)": "Benchmark (e.g. world ETF on the watchlist)", "Mit Depot vergleichen": "Compare with portfolio", " (Watchlist)": " (watchlist)",
  "Für einen Vergleichswert lege eine Position mit Kursen auf die Watchlist.": "For a benchmark, put a position with prices on the watchlist.",
  "Für diesen Vergleich fehlen Kurse (mindestens zwei Kurse nach dem ersten Kauf).": "Prices are missing for this comparison (at least two prices after the first purchase).",
  "Kursentwicklung von {a} vom {b} bis {c}: {d}, {e} pro Jahr.": "Price development of {a} from {b} to {c}: {d}, {e} per year.",
  "Depot (IZF) {a} pro Jahr, Unterschied zum Vergleichswert {b} Prozentpunkte.": "Portfolio (IRR) {a} per year, difference to the benchmark {b} percentage points.",
  "Die Rendite des Depots ist nicht berechenbar oder der Zeitraum ist zu kurz.": "The portfolio return cannot be calculated or the period is too short.",
  "Der Vergleich ist vereinfacht: Kurs des Vergleichswerts gegen geldgewichtete Rendite des Depots (Einzahlungen zu unterschiedlichen Zeitpunkten). Kein Steuer- oder Anlagerat.": "The comparison is simplified: price of the benchmark against the money-weighted return of the portfolio (deposits at different times). Not tax or investment advice.",
  "Zins {a} %": "Interest {a} %",
  "Zinssatz in % pro Jahr (Guthaben, monatlich auf den Stand gebucht, nicht bei Schulden)": "Interest rate in % per year (balances, booked monthly onto the balance, not for debts)",
  "Teilzahlung": "Partial payment", "{a} Teilzahlungen": "{a} partial payments", "{a} Teilzahlungen, Rest {b}": "{a} partial payments, {b} remaining", "Rückgängig": "Undo",
  "Das Ist des Monats ist die Summe aller Teilzahlungen. Ein vorher von Hand eingetragener Wert zählt als erste Teilzahlung.": "The actual amount of the month is the sum of all partial payments. A value entered manually before counts as the first partial payment.",
  "Teilzahlung gespeichert": "Partial payment saved", "Teilzahlung gespeichert, Rest {a}": "Partial payment saved, {a} remaining", "Teilzahlung zurückgenommen": "Partial payment undone",
  "Die letzte Teilzahlung zurücknehmen?": "Undo the last partial payment?", "Teilzahlung: {a}": "Partial payment: {a}",
  "wöchentlich / alle 14 / 28 Tage": "weekly / every 14 / 28 days", "Abstand in Tagen": "Interval in days", "7 Tage (wöchentlich)": "7 days (weekly)", "14 Tage": "14 days", "28 Tage": "28 days",
  "Erster Termin (der Betrag fällt bei jedem Termin an)": "First date (the amount is due on every date)", "wöchentlich ab {a}": "weekly from {a}", "alle {a} Tage ab {b}": "every {a} days from {b}",
  "Konto": "Account", "Alle Konten": "All accounts", "ohne Konto": "no account", "Konto zuordnen …": "Assign account …", "Konto der Umsätze": "Account of the bookings", "– bitte Konto wählen –": "– please choose account –",
  "Alle": "All", "Keine": "None", "Alle ohne Konto": "All without account", "– Konto wählen –": "– choose account –", "Konto zuweisen": "Assign account",
  "{a} von {b} Dateien markiert": "{a} of {b} files selected", "Bitte zuerst Dateien markieren": "Please select files first", "Bitte ein Konto wählen": "Please choose an account",
  "{a} markierte Datei(en) haben ein am Auszug erkanntes, anderes Konto. Trotzdem überschreiben?": "{a} selected file(s) have a different account detected from the statement. Overwrite anyway?", "Konto für {a} Datei(en) gesetzt": "Account set for {a} file(s)",
  "Kontostand": "Balance", "Kontostand setzen": "Set balance", "Nein": "No", "Ja": "Yes", "Neuer Stand": "New balance", "Bisher am selben Tag": "Previously on the same day", "{a} Kontostände gesetzt.": "{a} balances set.",
  "Trägt den Endsaldo jedes Auszugs (mit Konto) als Kontostand zum Datum des Auszugs ein. Steht standardmäßig auf Ja, sobald Endsalden und ein Konto vorliegen; du kannst auf Nein umschalten. Gilt für alle Dateien dieses Imports; mit „Rückgängig“ im Importprotokoll wird er wieder zurückgenommen.": "Enters the closing balance of each statement (with an account) as the account balance on the statement date. Defaults to Yes as soon as closing balances and an account are available; you can switch to No. Applies to all files of this import; “Undo” in the import log reverts it.",
  "Keine Stände: Es ist noch kein Konto gewählt oder die Auszüge haben keinen Endsaldo (CSV).": "No balances: no account is chosen yet or the statements have no closing balance (CSV).",
  "davon gleicher Tag und Betrag, ähnlicher Text (z. B. anderes Exportformat)": "of which same day and amount, similar text (e.g. other export format)", "Offene Umsätze": "Open transactions", "nach Gegenseite sortieren": "sort by counterparty", "Häufigste Gegenseiten": "Most frequent counterparties", "Alle markieren": "Select all", "Regel …": "Rule …",
  "Gegenseite oder Zweck": "Counterparty or purpose", "‹ Zurück": "‹ Back", "Weiter ›": "Next ›", "Alle auf der Seite": "All on this page", "Alle gefilterten": "All filtered", "– Kategorie wählen –": "– choose category –",
  "Kategorie zuweisen": "Assign category", "– wählen –": "– choose –", "Keine offenen Umsätze.": "No open transactions.", "Bitte zuerst Umsätze markieren": "Please select transactions first", "Bitte eine Kategorie wählen": "Please choose a category",
  "Seite {a} von {b}": "Page {a} of {b}", "{a} markiert": "{a} selected", "Richtung": "Direction",
  "{a} von {b} offenen Umsätzen, alle Monate.": "{a} of {b} open transactions, all months.", "{a} von {b} offenen Umsätzen (gefiltert), alle Monate.": "{a} of {b} open transactions (filtered), all months.",
  "Eine Zuordnung sperrt den Umsatz wie eine Handzuordnung.": "An assignment locks the transaction like a manual assignment.",
  "Vom Bankkonto abrufen": "Fetch from your bank", "Umsätze jetzt abrufen": "Fetch transactions now", "Abruf läuft …": "Fetching …",
  "Holt Umsätze und Salden über das FinTS-Add-on und importiert sie direkt. Fragt die Bank nach einer Freigabe, bestätige sie in der Banking-App. Rückgängig geht im Importprotokoll.": "Fetches transactions and balances through the FinTS add-on and imports them directly. If the bank asks for an approval, confirm it in your banking app. You can undo it in the import log.",
  "Bankzugang wählen": "Choose bank access", "Bankzugang": "Bank access", "Abrufen": "Fetch", "Bankabruf": "Bank fetch", "Bankabruf fehlgeschlagen": "Bank fetch failed",
  "Neue Umsätze: {a}": "New transactions: {a}", "Bereits vorhanden: {a}": "Already present: {a}", "Mögliche Doppelte, bitte prüfen: {a}": "Possible duplicates, please check: {a}",
  "Vorgemerkt, noch nicht übernommen: {a}": "Pending, not imported yet: {a}", "Konten ohne passende Kontonummer in FinanzCheck: {a}": "Accounts without a matching account number in FinanzCheck: {a}",
  "Von der Bank nicht geliefert: {a}": "Not delivered by the bank: {a}",
  "Diese IBAN beim passenden Konto als Kontonummer eintragen:": "Enter this IBAN as the account number of the matching account:",
  "Mögliche Umbuchungen finden": "Find possible transfers", "Mögliche Umbuchungen": "Possible transfers", "Gegenseite enthält": "Counterparty contains", "Art": "Type", "Vorschlag": "Suggestion",
  "Vorschläge für neue Umsätze": "Suggestions for new transactions", "Regel anlegen": "Create rule", "Regel angelegt": "Rule created", "Als Umbuchung": "As transfer", "Alle als Umbuchung": "All as transfer", "Als Umbuchung markiert": "Marked as transfer",
  "Von Konto": "From account", "Nach Konto": "To account", "Keine möglichen Umbuchungen gefunden.": "No possible transfers found.",
  "{a} von {b} bisher gleich zugeordnet": "{a} of {b} assigned the same way so far", "Erstattung: mindert die Ausgabe dieser Kategorie": "Refund: reduces the expense of this category", "Betrag passt zu diesem Fixposten": "Amount matches this recurring item",
  "Noch keine Erfahrung: bitte Kategorie wählen": "No experience yet: please choose a category",
  "{a} neue Umsätze sind noch keiner Kategorie zugeordnet. Mit „Regel anlegen“ entsteht eine Regel für die Gegenseite; sie gilt für diesen und künftige Importe. Bereits vorhandene Umsätze werden dadurch nicht geändert.": "{a} new transactions are not assigned to a category yet. “Create rule” makes a rule for the counterparty; it applies to this and future imports. Existing transactions are not changed.",
  "Gleicher Betrag mit Gegenvorzeichen auf zwei eigenen Konten, höchstens 3 Tage auseinander. Nichts wird ohne deinen Klick geändert; beide Umsätze werden als Umbuchung markiert.": "Same amount with opposite sign on two of your accounts, at most 3 days apart. Nothing changes without your click; both transactions are marked as transfer.",
  "Sparpläne erkennen": "Detect savings plans", "Keine wiederkehrenden Käufe oder Verkäufe gefunden.": "No recurring purchases or sales found.", "Plan anlegen": "Create plan", "Alle Pläne anlegen": "Create all plans", "Plan angelegt": "Plan created", "Pläne angelegt": "Plans created",
  "Nächster Termin": "Next date", "Bisher": "So far", "Rhythmus": "Rhythm", "monatlich": "monthly", "vierteljährlich": "quarterly", "jährlich": "yearly",
  "Gefunden werden Positionen mit mindestens zwei gleichmäßigen Käufen oder Verkäufen (gleicher Betrag, gleicher Abstand). Anfangsbestände, Ausschüttungen und Umschichtungen zählen nicht. Mit „Plan anlegen“ wird ein Plan ab dem nächsten erwarteten Termin erzeugt; die Buchungen entstehen dann automatisch und lassen sich bestätigen oder korrigieren. Vorhandene Buchungen ändert das nicht.": "Positions with at least two even purchases or sales (same amount, same interval) are found. Opening balances, distributions and switches do not count. “Create plan” creates a plan from the next expected date; the bookings are then created automatically and can be confirmed or corrected. Existing bookings are not changed.",
  "Weniger anzeigen": "Show less", "Ältere anzeigen ({a})": "Show older ({a})", "+ Neues Konto anlegen …": "+ Create new account …", "erkannt": "detected", "archiviert": "archived", "Ohne Konto importieren": "Import without account",
  "Kontoumsätze ohne Konto importieren? Sie können später einem Konto zugeordnet werden. Die Importdatei wird danach gelöscht.": "Import bookings without account? You can assign them to an account later. The import file is deleted afterwards.",
  "{a} neue Umsätze.": "{a} new bookings.", "Bei {a} vorhandenen Umsätzen wird das Konto ergänzt.": "The account is added to {a} existing bookings.",
  "{a} gleiche Umsätze liegen auf einem anderen Konto und werden als eigene Umsätze dieses Kontos angelegt.": "{a} identical bookings are on another account and are created as separate bookings of this account.",
  "Für {a} Datei(en) ist noch kein Konto gewählt. Ohne Konto erscheinen die Umsätze nur unter „Alle Konten“; du kannst sie später zuordnen.": "No account is chosen for {a} file(s) yet. Without an account the bookings only appear under “All accounts”; you can assign them later.",
  "Konto des Umsatzes (ändert keinen Kontostand)": "Account of the booking (does not change any balance)", "Konto zu Umsätzen zuordnen": "Assign account to bookings",
  "Ordnet Umsätze einem Konto zu. Betrag, Kategorie und Kontostand ändern sich nicht. Umsätze, die schon ein Konto haben, bleiben unverändert.": "Assigns bookings to an account. Amount, category and balance do not change. Bookings that already have an account stay unchanged.",
  "Welche Umsätze": "Which bookings", "Lege zuerst im Reiter Konten ein Konto an.": "First create an account in the Accounts tab.",
  "Alle Umsätze ohne Konto ({a})": "All bookings without account ({a})", "Die angezeigten Umsätze dieses Monats ohne Konto ({a})": "The shown bookings of this month without account ({a})",
  "{a} Umsätze zugeordnet": "{a} bookings assigned", "Standardkonto für Umsätze": "Default account for bookings", "Standardkonto gespeichert": "Default account saved",
  "(Auswahl Konto)": "(account selection)", " (Auswahl Konto)": " (account selection)",
  "Kündigungsfrist": "Notice period", "Unerwartete Zahlung": "Unexpected payment", "Vertragsende (optional)": "Contract end (optional)", "Kündigungsfrist in Tagen (optional, Hinweis 30 Tage vor Fristende)": "Notice period in days (optional, alert 30 days before the deadline)",
  "Vertragsende {a}, Kündigung bis {b} (noch {c} Tage)": "Contract end {a}, cancel by {b} ({c} days left)", "Vertragsende {a}, Kündigung bis {b} (seit {c} Tagen verstrichen)": "Contract end {a}, cancel by {b} (passed {c} days ago)",
  "{a}: {b} gebucht, aber in diesem Monat nicht fällig": "{a}: {b} booked, but not due this month", "Aus Vorlage …": "From template …", "Vorlage für einen Fixposten": "Template for a fixed item",
  "Wähle eine Vorlage; sie füllt Name und Rhythmus vor (Betrag, Kategorie und Fälligkeit trägst du im Formular ein). Es wird erst beim Speichern etwas angelegt.": "Choose a template; it prefills name and rhythm (you enter amount, category and due date in the form). Nothing is created until you save.",
  "Versicherung ({a})": "Insurance ({a})", "Strom ({a})": "Electricity ({a})", "Wasser ({a})": "Water ({a})", "Abwasser ({a})": "Sewage ({a})", "Müll ({a})": "Waste ({a})", "Grundsteuer ({a})": "Property tax ({a})",
  "Vereinsbeitrag ({a})": "Club fee ({a})", "Kfz-Steuer ({a})": "Vehicle tax ({a})", "Kfz-Versicherung ({a})": "Vehicle insurance ({a})", "Internet ({a})": "Internet ({a})", "Mobilfunk ({a})": "Mobile phone ({a})", "Streaming-Abo ({a})": "Streaming subscription ({a})",
  "Aufteilung & Kursalarme": "Allocation & price alerts", "Aufteilung und Kursalarme": "Allocation and price alerts", "Nach Anlageklasse": "By asset class", "Nach Depot": "By depot", "Nach Anbieter": "By provider",
  "Anteil": "Share", "Keine Positionen mit Wert.": "No positions with a value.", "Kursalarme": "Price alerts", "Kein Alarm ausgelöst.": "No alert triggered.", "Alarm": "Alert", "Grenze": "Limit", "Kurs vom": "Price of",
  "Untergrenze erreicht": "Lower limit reached", "Obergrenze erreicht": "Upper limit reached", "Anlageklasse (z. B. Aktien, Anleihen, Krypto)": "Asset class (e.g. stocks, bonds, crypto)",
  "Kursalarm: Untergrenze ({a}, leer = aus)": "Price alert: lower limit ({a}, empty = off)", "Kursalarm: Obergrenze ({a}, leer = aus)": "Price alert: upper limit ({a}, empty = off)",
  "Gesamtwert {a}. Die Anlageklasse trägst du an der Position ein (Bearbeiten), den Anbieter nimmst du aus der Bank des Depots. Kursalarme stellst du ebenfalls an der Position ein; sie gelten für den zuletzt bekannten Kurs und stehen auch als Sensor „Kursalarme ausgelöst“ zur Verfügung.": "Total value {a}. You enter the asset class at the position (Edit); the provider is taken from the depot's bank. Price alerts are also set at the position; they apply to the latest known price and are also available as the sensor “Price alerts triggered”.",
  "Verbindlichkeit": "Liability", "Automatische Sparrate zum Monatswechsel": "Automatic savings rate at the turn of the month", "Rate {a}": "Rate {a}", "Rate {a} bis {b}": "Rate {a} up to {b}",
  "Art (z. B. Sparkonto, Bargeld, Immobilie, Bausparvertrag, Darlehen)": "Type (e.g. savings account, cash, property, building society, loan)", "Verbindlichkeit (Schuld, zählt in der Summe negativ)": "Liability (debt, counts negatively in the total)",
  "Monatliche Sparrate ({a}, erhöht den Stand zum Monatswechsel automatisch)": "Monthly savings rate ({a}, raises the balance automatically at the turn of the month)", "Höchstsaldo ({a}, z. B. Bausparsumme)": "Maximum balance ({a}, e.g. building society sum)",
  "Vermögen {a} − Verbindlichkeiten {b} = {c}. Nach Art: {d}": "Assets {a} − liabilities {b} = {c}. By type: {d}",
  "Verschlüsselt exportieren (.fcbak)": "Export encrypted (.fcbak)", "Verschlüsselter Export": "Encrypted export", "Passwort (mindestens 8 Zeichen)": "Password (at least 8 characters)", "Passwort wiederholen": "Repeat password",
  "Die Sicherung wird mit AES-256 verschlüsselt (Datei .fcbak). Ohne das Passwort ist sie nicht lesbar; es wird nirgends gespeichert. Bitte gut merken: bei Verlust gibt es keine Wiederherstellung.": "The backup is encrypted with AES-256 (.fcbak file). It cannot be read without the password; the password is stored nowhere. Please remember it: if it is lost there is no recovery.",
  "Die Passwörter stimmen nicht überein": "The passwords do not match", "Verschlüsselter Export wird erstellt …": "Creating encrypted export …", "Verschlüsselter Export heruntergeladen": "Encrypted export downloaded",
  "Passwort für die Sicherung": "Password for the backup", "Passwort": "Password", "Prüfen": "Check",
  "Diese Sicherung ist verschlüsselt, bitte das Passwort eingeben": "This backup is encrypted, please enter the password", "Das Passwort ist falsch oder die Datei ist beschädigt": "The password is wrong or the file is damaged",
  "Das Passwort muss mindestens 8 Zeichen lang sein": "The password must be at least 8 characters long",
  "Steuer": "Tax", "Steuer ✓": "Tax ✓", "steuerrelevant": "tax relevant", "Als steuerrelevant markiert": "Marked as tax relevant", "Jahresanalyse": "Yearly analysis", "Jahresanalyse {a}": "Yearly analysis {a}",
  "◀ Vorjahr": "◀ Previous year", "Folgejahr ▶": "Next year ▶", "Steuerrelevante Umsätze als CSV": "Tax relevant transactions as CSV", "Davon Fixposten": "Of which fixed items", "Davon laufende Ausgaben": "Of which running expenses",
  "Fixkostenanteil an den Ausgaben": "Fixed cost share of expenses", "Jahr abgeschlossen": "Year completed", "Hochrechnung Ausgaben auf das ganze Jahr": "Projected expenses for the whole year", "Hochrechnung Saldo auf das ganze Jahr": "Projected balance for the whole year",
  "Steuerrelevant markiert (Anzahl)": "Marked tax relevant (count)", "Steuerrelevant: Ausgaben": "Tax relevant: expenses", "Steuerrelevant: Einnahmen": "Tax relevant: income", "Je Monat": "Per month", "Ausgaben je Kategorie": "Expenses per category",
  "Nichts zu exportieren": "Nothing to export", "{a} Umsätze exportiert": "{a} transactions exported", "Keine steuerrelevant markierten Umsätze in diesem Jahr": "No transactions marked tax relevant in this year",
  "Umbuchungen zählen nicht. Die Hochrechnung rechnet die bisherigen Werte nach der vergangenen Zeit des Jahres auf zwölf Monate hoch und ist bei starken Schwankungen (Einmalzahlungen) nur eine grobe Schätzung. Steuerrelevant markierst du Umsätze in der Umsatzliste mit „Steuer“; die Beurteilung, was steuerlich zählt, liegt bei dir.": "Transfers do not count. The projection scales the values so far to twelve months by the elapsed part of the year and is only a rough estimate with strong fluctuations (one-off payments). You mark transactions as tax relevant in the transaction list with “Tax”; deciding what counts for tax is up to you.",
  "Prognose": "Forecast",
  "Kostenbasis-Verfahren im Vergleich (nur Information)": "Cost basis methods compared (information only)", "Verfahren": "Method", "Kostenbasis": "Cost basis", "Realisiert": "Realised", "Nicht realisiert": "Unrealised", "Gesamt": "Total",
  "FIFO (gilt für die deutsche Steuer und in FinanzCheck)": "FIFO (applies to German tax and in FinanzCheck)", "LIFO (zuletzt gekauft, zuerst verkauft)": "LIFO (last bought, first sold)", "HIFO (teuerste zuerst)": "HIFO (most expensive first)", "Gewichteter Durchschnitt": "Weighted average",
  "Die Verfahren ordnen die verkauften Stücke anderen Käufen zu. Der Gesamtgewinn ist gleich, nur die Aufteilung in realisiert und nicht realisiert ändert sich. Alle Auswertungen in FinanzCheck rechnen mit FIFO.": "The methods assign the sold units to different purchases. Total gain is the same, only the split into realised and unrealised changes. All FinanzCheck figures use FIFO.",
  "Kalender & Prognose": "Calendar & forecast", "Kalender und Prognose {a}": "Calendar and forecast {a}", "◀ Vormonat": "◀ Previous month", "Folgemonat ▶": "Next month ▶", "Anstehende Zahlungen im Monat": "Payments due in the month",
  "Fällig": "Due", "Art": "Type", "Einnahme": "Income", "Ausgabe": "Expense", "bezahlt": "paid", "offen": "open", "überfällig": "overdue", "Keine fälligen Fixposten in diesem Monat.": "No fixed items due this month.",
  "Ausgaben fällig: {a}, davon noch offen {b}. Einnahmen fällig: {c}, davon noch offen {d}.": "Expenses due: {a}, of which still open {b}. Income due: {c}, of which still open {d}.",
  "Tatsächliche Ausgaben": "Actual expenses", "Prognose Monatsausgaben": "Forecast of monthly expenses", "Geplante Fixposten": "Planned fixed items", "Bestandteil": "Component", "Bisher gebucht": "Booked so far",
  "Noch offene Fixposten": "Open fixed items", "Laufende Ausgaben für die Resttage (nach bisherigem Tagesdurchschnitt)": "Running expenses for the remaining days (at the daily average so far)", "Voraussichtlich gesamt": "Expected total",
  "Ungewöhnlich hohe Ausgaben": "Unusually high spending", "Üblich": "Usual", "Schwelle": "Threshold", "Keine Auffälligkeiten (geprüft werden Kategorien mit mindestens 4 Vormonaten mit Ausgaben).": "Nothing unusual (categories with at least 4 previous months with spending are checked).",
  "Auffällig heißt: Ausgaben der Kategorie liegen über Durchschnitt + 2 Standardabweichungen der bis zu 6 Vormonate, mindestens 30 % und 10 € darüber. Die Prognose ist eine Hochrechnung, keine Zusage.": "Unusual means: the category's spending is above the average + 2 standard deviations of up to 6 previous months, at least 30 % and 10 € above it. The forecast is an extrapolation, not a promise.",
  "Budget": "Budget", "Entfernen": "Remove", "Ändern": "Change",
  "Budgets": "Budgets", "Budgets {a}": "Budgets {a}", "Budget: {a}": "Budget: {a}", "Verfügbar": "Available", "Ausgegeben": "Spent", "Verbleibend": "Remaining", "Ampel": "Status", "12 Monate": "12 months",
  "in Ordnung": "ok", "ab 80 % verbraucht": "80 % used", "überschritten": "over budget", "Noch keine Budgets.": "No budgets yet.", "Budget für eine weitere Kategorie": "Budget for another category",
  "Alle Kategorien haben ein Budget.": "All categories have a budget.", "Übertrag": "Carry-over", "Budget dieser Kategorie wirklich entfernen?": "Really remove the budget of this category?",
  "Betrag pro Monat ({a})": "Amount per month ({a})", "Nicht Verbrauchtes in den Folgemonat übertragen": "Carry unspent budget over to the next month", "Gilt ab Monat": "Valid from month",
  "Monatsbudget für diese Kategorie. Mit Übertrag wird Nicht-Verbrauchtes in den Folgemonat übernommen.": "Monthly budget for this category. With carry-over, unspent budget is carried to the next month.",
  "Monatsbudget je Ausgaben-Kategorie. „Ausgegeben“ ist die Summe der Ausgaben der Kategorie im Monat (Erstattungen mindern, Umbuchungen zählen nicht). Mit Übertrag wird nicht Verbrauchtes in den Folgemonat übernommen; eine Überschreitung wird nicht vom Folgemonat abgezogen. Ab 80 % steht „ab 80 % verbraucht“, über 100 % „überschritten“. Das Diagramm zeigt die Ausgaben der letzten 12 Monate (rot = über dem verfügbaren Budget). Der Monat folgt der Auswahl oben.": "Monthly budget per expense category. “Spent” is the sum of the category's expenses in the month (refunds reduce it, transfers do not count). With carry-over, unspent budget is carried to the next month; an overspend is not deducted from the next month. From 80 % it says “80 % used”, above 100 % “over budget”. The chart shows spending of the last 12 months (red = above the available budget). The month follows the selection above.",
  "Gegenseite": "Counterparty", "Jahr": "Year", "Ausschüttungen": "Distributions",
  "Erkennen & Hinweise": "Detect & alerts", "Wiederkehrende Zahlungen und Hinweise": "Recurring payments and alerts", "Hinweise zu deinen Fixposten": "Alerts for your fixed items",
  "Betrag geändert": "Amount changed", "Zahlung ausgeblieben": "Payment missing", "Einzelheiten": "Details", "Hinweis": "Alert", "Gefunden": "Found",
  "{a}: geplant {b}, gebucht {c} ({d} %)": "{a}: planned {b}, booked {c} ({d} %)", "Fällig im {a} ({b}), geplant {c}, nichts gebucht": "Due in {a} ({b}), planned {c}, nothing booked",
  "{a}×, zuletzt {b}": "{a}×, last {b}", "monatlich": "monthly", "vierteljährlich": "quarterly", "jährlich": "yearly", "Als Posten anlegen": "Create as item", "Zusammenführen …": "Merge …", "mdi:home": "mdi:home", "Symbol wählen …": "Choose icon …", "Symbol wählen": "Choose icon", "Suchbegriff, z. B. Haus, Auto, Strom, Versicherung": "Search term, e.g. house, car, electricity, insurance", "Kein Symbol": "No icon", "Kein Symbol gefunden. Den Namen kannst du auch selbst im Formular eintragen (z. B. mdi:home).": "No icon found. You can also type the name yourself in the form (e.g. mdi:home).", "Anderes Symbol? Den Namen (z. B. mdi:home) kannst du im Formular auch von Hand eintragen.": "Another icon? You can also type the name (e.g. mdi:home) in the form.", "Löschen": "Delete", "Kategorie „{a}“ wirklich löschen? Das geht nur, wenn sie nirgends verwendet wird.": "Really delete category “{a}”? This only works if it is not used anywhere.", "Kategorie gelöscht": "Category deleted", "Es gibt keine andere aktive Kategorie mit gleicher Richtung.": "There is no other active category with the same direction.", "Kategorie zusammenführen": "Merge category", "„{a}“ wird in die gewählte Kategorie zusammengeführt und danach gelöscht. Vorher siehst du, was sich ändert.": "“{a}” will be merged into the chosen category and then deleted. You will see what changes first.", "Weiter": "Continue", "Zusammenführen in": "Merge into", "– bitte wählen –": "– please choose –", "Bitte eine Zielkategorie wählen": "Please choose a target category", "{a} Umsätze, {b} Posten und {c} Regeln werden in „{d}“ übernommen. „{e}“ wird danach gelöscht. Fortfahren?": "{a} bookings, {b} items and {c} rules will be moved to “{d}”. “{e}” will be deleted afterwards. Continue?", "{a} Umsätze, {b} Posten und {c} Regeln werden in „{d}“ übernommen (das Budget wird mit übernommen). „{e}“ wird danach gelöscht. Fortfahren?": "{a} bookings, {b} items and {c} rules will be moved to “{d}” (the budget is carried over). “{e}” will be deleted afterwards. Continue?", "Nicht zusammengeführt": "Not merged", "Kategorien zusammengeführt": "Categories merged", "Frühere Umsätze kannst du im nächsten Schritt zuordnen.": "You can assign earlier bookings in the next step.", "Frühere Umsätze zuordnen?": "Assign earlier bookings?", "{a} bereits importierte Umsätze passen zu diesem Posten. Sollen sie ihm zugeordnet werden?": "{a} already imported bookings match this item. Assign them to it?", "… und {a} weitere": "… and {a} more", "Mit „Schließen“ bleibt alles unverändert. Später geht es auch über „Regeln neu anwenden“ im Reiter Umsätze.": "Closing leaves everything unchanged. You can also do this later with “Apply rules again” on the Bookings tab.", "Zuordnen": "Assign", "{a} Umsätze zugeordnet": "{a} bookings assigned", "Diese Zahlung ist eine Einnahme. Wähle eine Einnahme-Kategorie, sonst wird sie dem Posten nicht zugeordnet.": "This payment is income. Choose an income category, otherwise it will not be matched to the item.", "Diese Zahlung ist eine Ausgabe. Wähle eine Ausgaben-Kategorie, sonst wird sie dem Posten nicht zugeordnet.": "This payment is an expense. Choose an expense category, otherwise it will not be matched to the item.",
  "Keine Auffälligkeiten: keine geänderten Beträge (mehr als 5 %) und keine ausgebliebenen Zahlungen.": "Nothing unusual: no changed amounts (more than 5 %) and no missing payments.",
  "Erkannte wiederkehrende Zahlungen (noch kein Fixposten)": "Detected recurring payments (not yet a fixed item)", "Keine Vorschläge.": "No suggestions.",
  "Gefunden in deinen Umsätzen ohne Fixposten: gleiche Gegenseite, ähnlicher Betrag (±7,5 %), regelmäßiger Abstand (monatlich und vierteljährlich ab 3, jährlich ab 2 Zahlungen) und noch nicht beendet. Es sind nur Vorschläge: „Als Posten anlegen“ öffnet das Formular zum Prüfen, bestehende Umsätze und Kategorien werden nicht verändert.": "Found in your transactions without a fixed item: same counterparty, similar amount (±7.5 %), regular interval (monthly and quarterly from 3, yearly from 2 payments) and not ended. These are suggestions only: “Create as item” opens the form for review; existing transactions and categories are not changed.",
  "Jahresentwicklung": "Yearly development", "Depotentwicklung je Jahr": "Depot development by year", "{a} (laufend)": "{a} (ongoing)", "Eingezahlt": "Paid in", "davon Sparplan": "of which savings plan", "Erlöse": "Proceeds",
  "Wert Jahresende": "Year-end value", "Wertzuwachs durch Kurse": "Gain from prices",
  "Je Jahr: Einzahlungen (Käufe inkl. Gebühren, davon aus Sparplänen), Erlöse aus Verkäufen, Ausschüttungen (netto), Wert zum Jahresende und der Wertzuwachs durch Kurse = Wert Ende − Wert Anfang − Einzahlungen + Erlöse. Ausschüttungen stehen zusätzlich. So siehst du, wie viel des Wachstums von deinem eigenen Geld und wie viel von den Kursen kommt. „–“: für das Jahr fehlt ein Kurs (es wird nie 0 angenommen). Basis sind alle erfassten Buchungen, nicht der Stichtag der Gewinnrechnung.": "Per year: deposits (purchases incl. fees, of which from savings plans), proceeds from sales, distributions (net), year-end value and the gain from prices = end value − start value − deposits + proceeds. Distributions are shown in addition. This shows how much of the growth comes from your own money and how much from prices. “–”: a price is missing for that year (0 is never assumed). Based on all recorded transactions, not on the profit calculation start date.",
  "Geldgewichtete Rendite (IZF) p. a.": "Money-weighted return (IRR) p.a.", "Zeitgewichtete Rendite (TWR) gesamt": "Time-weighted return (TWR) total", "Zeitgewichtete Rendite (TWR) p. a.": "Time-weighted return (TWR) p.a.",
  "Renditen": "Returns", "Renditen der Positionen": "Returns of the positions", "Eingesetzt": "Invested", "Wertentwicklung": "Performance", "IZF p. a.": "IRR p.a.", "TWR gesamt": "TWR total", "TWR p. a.": "TWR p.a.",
  "Alle Positionen zusammen (IZF p. a.): {a}": "All positions together (IRR p.a.): {a}", "nicht berechenbar (bei Positionen fehlt der Kurs)": "not computable (a price is missing for some positions)",
  "Geldgewichtet (IZF/XIRR): berücksichtigt, wann Geld eingezahlt wurde; Wertentwicklung inkl. Ausschüttungen, in % pro Jahr. Zeitgewichtet (TWR): bereinigt um Ein- und Auszahlungen, zeigt die Entwicklung des Kurses selbst; „p. a.“ erst ab einem Jahr. „–“ heißt: nicht berechenbar (zum Beispiel fehlt ein Kurs); es wird nie 0 angenommen. Hohe Werte bei sehr kurzen Zeiträumen sind rechnerisch, nicht aussagekräftig.": "Money-weighted (IRR/XIRR): takes into account when money was paid in; performance incl. distributions, in % per year. Time-weighted (TWR): adjusted for deposits and withdrawals, shows the development of the price itself; “p.a.” only from one year. “–” means not computable (for example a price is missing); 0 is never assumed. High values over very short periods are mathematical, not meaningful.",
  "G/V realisiert": "Realised G/L", "Erträge": "Income",
  "G/V gesamt = G/V historisch + G/V realisiert (verkauft) + G/V offen (nicht verkauft, zum letzten Kurs). „Erträge“ sind erfasste Ausschüttungen (netto) und stehen zusätzlich, sie sind in G/V gesamt nicht enthalten; Details und Gesamtertrag im Verlauf der Position.": "Total G/L = historic G/L + realised G/L (sold) + open G/L (not sold, at the latest price). “Income” are recorded distributions (net) and are shown in addition; they are not part of total G/L. Details and total return are in the position history.",
  "Verlauf": "History", "Verlauf: {a}": "History: {a}", "Ausschüttung erfassen": "Record distribution", "Ausschüttung": "Distribution", "Diese Ausschüttung wirklich löschen?": "Really delete this distribution?",
  "Nettobetrag, der auf dem Konto ankam. Ändert weder Bestand noch Einstand, zählt aber in Verlauf und Wertentwicklung der Position.": "Net amount credited to the account. Changes neither holdings nor cost basis but counts in the position's history and performance.",
  "Zahltag": "Payment date", "Nettobetrag ({a})": "Net amount ({a})", "Abgeführte Steuern ({a}, nur Info)": "Taxes withheld ({a}, information only)", "Kennzahl": "Metric", "Betrag": "Amount",
  "Eingesetzt (Käufe inkl. Gebühren)": "Invested (purchases incl. fees)", "Erlöse aus Verkäufen": "Proceeds from sales", "Ausschüttungen (netto)": "Distributions (net)", "Aktueller Wert": "Current value",
  "Kursgewinn (Wert + Erlöse − Eingesetzt)": "Price gain (value + proceeds − invested)", "Wertentwicklung (inkl. Ausschüttungen)": "Performance (incl. distributions)", "Rendite auf Eingesetztes": "Return on invested amount",
  "Gebühren / Steuern (Info)": "Fees / taxes (info)", "Geldfluss": "Cash flow", "Bestand danach": "Holdings after", "Netto eingesetzt": "Net invested", "Noch keine Buchungen.": "No transactions yet.",
  "Alle erfassten Buchungen und Ausschüttungen dieser Position in zeitlicher Reihenfolge. „Geldfluss“: Käufe negativ (Kurs × Stück + Gebühren), Verkäufe und Ausschüttungen positiv. „Netto eingesetzt“ = Käufe − Erlöse − Ausschüttungen. Der letzte Kurs bestimmt den Wert. Das ist der Gesamtertrag seit Erfassung; „G/V gesamt“ im Depot gilt ab dem Stichtag der Gewinnrechnung und enthält keine Ausschüttungen.": "All recorded transactions and distributions of this position in chronological order. “Cash flow”: purchases negative (price × units + fees), sales and distributions positive. “Net invested” = purchases − proceeds − distributions. The latest price determines the value. This is the total return since recording; “Total G/L” in the depot applies from the profit calculation start date and excludes distributions.",
  "Vorschläge aus Zuordnungen": "Suggestions from assignments", "Vorschläge aus deinen bisherigen Zuordnungen": "Suggestions from your earlier assignments",
  "FinanzCheck zählt lokal (ohne KI und ohne Internet), wie oft du dieselbe Gegenseite gleich zugeordnet hast. Gibt es dazu noch offene Umsätze, wird eine Regel vorgeschlagen. Es wird nichts automatisch angewendet: „Regel anlegen“ öffnet das Regelformular, danach siehst du in „Regeln neu anwenden“ vorher, was sich ändert.": "FinanzCheck counts locally (no AI, no internet) how often you assigned the same counterparty the same way. If there are still open transactions for it, a rule is suggested. Nothing is applied automatically: \"Create rule\" opens the rule form, and \"Reapply rules\" then shows beforehand what would change.",
  "Schwelle (gleiche Zuordnungen)": "Threshold (equal assignments)", "Aus": "Off", "Schwelle speichern": "Save threshold", "Schwelle gespeichert": "Threshold saved", "Vorschläge ausgeschaltet": "Suggestions turned off",
  "Gegenseite enthält": "Counterparty contains", "Vorschlag": "Suggestion", "bisher gleich zugeordnet": "assigned the same way so far", "offene Umsätze": "open transactions",
  "{a} von {b}": "{a} of {b}", "Regel aus deinen Zuordnungen": "Rule from your assignments",
  "Keine Vorschläge: Es gibt keine Gegenseite, die oft genug gleich zugeordnet wurde und noch offene Umsätze hat.": "No suggestions: no counterparty has been assigned the same way often enough and still has open transactions.",
  "Die Vorschläge sind ausgeschaltet.": "Suggestions are turned off.",
  "{a}: Saldo weicht um {b} EUR ab": "{a}: balance differs by {b} EUR", "{a}: Saldo weicht um {b} EUR ab (Konto {c})": "{a}: balance differs by {b} EUR (account {c})",
  "{a}: keine Umsätze gefunden": "{a}: no transactions found", "{a}: Anfangs- oder Endsaldo fehlt in der Datei, die Salden konnten nicht geprüft werden": "{a}: opening or closing balance missing in the file, balances could not be checked",
  "{a}: {b} vorgemerkte Umsätze übersprungen (noch nicht endgültig gebucht, beim nächsten Export dabei)": "{a}: {b} pending transactions skipped (not booked yet, included in the next export)",
  "{a}: enthält {b} Kontoauszüge; alle Umsätze werden übernommen": "{a}: contains {b} statements; all transactions are taken over",
  "{a}: Das Format wurde nicht erkannt. Erwartet wird CAMT.053 (XML) oder MT940 (Text). Alternativ den Auszug als CSV exportieren.": "{a}: Format not recognised. Expected CAMT.053 (XML) or MT940 (text). Alternatively export the statement as CSV.",
  "Bitte entweder nur CAMT-/MT940-Dateien oder nur CSV-Dateien wählen": "Please choose either only CAMT/MT940 files or only CSV files",
  "Kontoauszug (CAMT.053/MT940) wird gelesen und geprüft …": "Reading and checking bank statement (CAMT.053/MT940) …",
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
  // --- T-154: kompakte Dashboard-Vorlage (Mushroom)
  "Kompakte Ansicht mit Mushroom-Karten (Drittanbieter, über HACS zu installieren: „Mushroom“) und der mitgelieferten Karte „custom:finanzcheck-month-card“. Fixkosten, laufende Ausgaben, Depot-Ergebnis und Hinweise stehen oben, die Diagramme daneben. Die Kategorien der Fixkosten werden aus deinen Posten erzeugt.": "Compact view with Mushroom cards (third party, install via HACS: “Mushroom”) and the bundled card “custom:finanzcheck-month-card”. Fixed costs, running expenses, portfolio result and notices are at the top, the charts next to them. The fixed-cost categories are generated from your items.",
  "Gewinn/Verlust je Anlage": "Gain/loss per holding", "Gewinn/Verlust je Anlage (Woche, Monat, Quartal, Jahr)": "Gain/loss per holding (week, month, quarter, year)",
  "Standard-Vorlage": "Standard template", "Kompakte Vorlage (Mushroom)": "Compact template (Mushroom)", "kompakt": "compact", "FinanzCheck öffnen": "Open FinanzCheck",
  "Fixkosten, Sparen und Vorsorge (Monat)": "Fixed costs, savings and provision (month)", "Geplant": "Planned", "Bezahlt": "Paid", "Noch offen": "Still open",
  "Bisher im Monat (ohne Posten)": "So far this month (without items)", "Depot (Gewinne/Verluste)": "Portfolio (gains/losses)", "Seit Anfang": "Since the start", "zu bestätigen": "to confirm",
  "Gewinne/Verluste Depot gesamt": "Portfolio gains/losses total", "seit Kauf (inkl. historisch)": "since purchase (incl. historic)", "Gewinne/Verluste je Depot (seit Kauf)": "Gains/losses per portfolio (since purchase)",
  "Wohin das Geld geht": "Where the money goes", "Ausgaben je Monat (Plan und Ist)": "Expenses per month (plan and actual)", "Fixkosten, Sparen und Vorsorge pro Monat nach Kategorie": "Fixed costs, savings and provision per month by category",
  "Dashboard-Vorlage": "Dashboard template", "FinanzCheck-Dashboard (Vorlage)": "FinanzCheck dashboard (template)",
  "Laufende Ausgaben pro Monat nach Kategorie": "Running expenses per month by category", "Vermögen": "Net worth", "Vermögen im Verlauf": "Net worth over time", "Ausgaben pro Monat: Plan und Ist": "Expenses per month: plan and actual",
  "Einnahmen Plan": "Income plan", "Einnahmen Ist": "Income actual", "Ausgaben Plan": "Expenses plan", "Ausgaben Ist": "Expenses actual", "Saldo Plan": "Balance plan",
  "Kontostände gesamt": "Account balances total", "Hinweise": "Notices", "Budgets überschritten": "Budgets exceeded", "Budgets ab 80 % verbraucht": "Budgets at 80 % or more", "Budgets im Rahmen (keine überschritten)": "Budgets within limits (none exceeded)", "Hinweise zu Fixposten": "Notices on fixed items", "Kursalarme": "Price alerts", "Vermögen und Schulden": "Net worth and liabilities", "Guthaben auf Konten": "Account assets", "Schulden": "Liabilities", "Kontostände nach Abzug der Schulden": "Account balances after liabilities", "Guthaben und Schulden im Verlauf": "Assets and liabilities over time", "Einnahmen und Ausgaben pro Monat (Plan)": "Income and expenses per month (plan)", "Depot Einstandswert": "Portfolio cost basis", "Depot Gewinn/Verlust (offen)": "Portfolio gain/loss (unrealized)", "Depot Gewinn/Verlust seit Kauf": "Portfolio gain/loss since purchase",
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
  "Hinweis: Es fehlt vermutlich ein Auszug (Lücke in der Kette). Die vorhandenen Auszüge wurden importiert. Den fehlenden kannst du später nachimportieren; die Kette schließt sich dann.": "Note: a statement is probably missing (gap in the chain). The statements you have were imported. You can import the missing one later; the chain is then closed.",
  "{a}: Lücke zwischen {b} und {c}": "{a}: gap between {b} and {c}",
  "{a}: Lücke in der Kette{b}: Der Anfangssaldo ({c}) passt nicht zum Endsaldo ({d}) des vorherigen Auszugs (bis {e}). Vermutlich fehlt ein Auszug zwischen {f} und {g}; er lässt sich später nachimportieren.": "{a}: gap in the chain{b}: the opening balance ({c}) does not match the closing balance ({d}) of the previous statement (until {e}). A statement between {f} and {g} is probably missing; you can import it later.",
  "Ausführliche Anleitung mit Fehlersuche: „docs/GRAFANA.md“ im Repository (https://github.com/Reluca/ha-finanzcheck).": "Detailed instructions with troubleshooting: “docs/GRAFANA.md” in the repository (https://github.com/Reluca/ha-finanzcheck).",
  // T-096 bis T-127 (Tabellen, Fenster, Import)
  "Groß": "Large",
  "Normal": "Normal",
  "Verkleinern": "Shrink",
  "Tabelle groß anzeigen": "Show table large",
  "Fenster vergrößern oder verkleinern (Esc schließt)": "Enlarge or shrink the window (Esc closes)",
  "Kontostände gesetzt": "Balances set",
  "{a} Datei(en) verarbeitet.": "{a} file(s) processed.",
  "{a} Datei(en) wurden nicht gelesen und übersprungen (siehe Import-Details).": "{a} file(s) could not be read and were skipped (see import details).",
  "Alle Jahre": "All years",
  "Alle Monate": "All months",
  "{a} von {b} offenen Umsätzen (gefiltert).": "{a} of {b} open transactions (filtered).",
  "Keine neuen Umsätze, aber {a} Kontostände zu setzen.": "No new transactions, but {a} balances to set.",
  "Die Stände sind schon vorhanden.": "The balances already exist.",
  "Kontostände übernehmen": "Apply balances",
  "Kontostände übernehmen (Dateien ohne Konto bleiben ohne)": "Apply balances (files without an account stay without)",
  "Kontostände jetzt eintragen? Es werden keine neuen Umsätze angelegt. Die Importdatei wird danach gelöscht. Mit „Rückgängig“ im Importprotokoll werden die Stände wieder zurückgenommen.": "Enter the balances now? No new transactions are created. The import file is deleted afterwards. “Undo” in the import log takes the balances back.",
  "Stände": "Balances",
  // --- Regeln: Suchen in, UND, Ausschluss, Richtung (T-124)
  "Gegenseite und Verwendungszweck": "Counterparty and purpose", "nur Gegenseite": "Counterparty only", "nur Verwendungszweck": "Purpose only",
  "↓ Ausgaben": "↓ Expenses", "↑ Einnahmen": "↑ Income", "↕ Alle": "↕ All",
  "Suchen in": "Search in", "UND enthält": "AND contains", "Enthält nicht": "Does not contain",
  "WENN der Text enthält:": "IF the text contains:", "Suchen in:": "Search in:",
  "UND zusätzlich enthält (optional):": "AND also contains (optional):", "UND-Text suchen in:": "Search the AND text in:",
  "Enthält NICHT (Ausschluss, optional):": "Does NOT contain (exclusion, optional):", "Ausschluss suchen in:": "Search the exclusion in:",
  "RICHTUNG: Die Regel gilt für:": "DIRECTION: The rule applies to:", "Alle Umsätze (Ausgaben und Einnahmen)": "All transactions (expenses and income)",
  "Nur Ausgaben (Geld geht raus)": "Expenses only (money goes out)", "Nur Einnahmen (Geld kommt rein)": "Income only (money comes in)",
  "Die Regel greift nur, wenn auch dieser Text vorkommt, z. B. fressnapf. Mehrere Alternativen mit | trennen.": "The rule only applies if this text also occurs, e.g. fressnapf. Separate several alternatives with |.",
  "Die Regel greift nicht, wenn dieser Text vorkommt, z. B. tankstelle|pfand. Mehrere mit | trennen.": "The rule does not apply if this text occurs, e.g. tankstelle|pfand. Separate several with |.",
  "Mehrere Begriffe trennst du mit | (oder). „UND enthält“ muss zusätzlich vorkommen, „Enthält nicht“ darf nicht vorkommen; „Suchen in“ legt fest, wo gesucht wird. Die erste passende Regel in dieser Reihenfolge gilt; mit „Hoch“ und „Runter“ änderst du sie. Danach folgen deine Fixposten, dann die Standardregeln. Von Hand gesetzte Kategorien werden nie überschrieben. Welche Regel einen Umsatz zugeordnet hat, steht im Reiter Umsätze in der Spalte „Herkunft“.": "Separate several terms with | (or). “AND contains” must also occur, “Does not contain” must not occur; “Search in” sets where to look. The first matching rule in this order applies; change the order with “Up” and “Down”. Your fixed items follow, then the default rules. Categories set by hand are never overwritten. Which rule assigned a transaction is shown in the Transactions tab, column “Source”.",
  "Nur offene anzeigen": "Show open only", "Davon gebucht": "Of which booked", "Davon automatisch": "Of which automatic", "Noch erwartet": "Still expected", "Überfällig": "Overdue", "Nicht gebucht": "Not booked", "Gebucht": "Booked", "Teilweise": "Partial", "Erwartet": "Expected", "Automatisch": "Automatic", "Teilweise, Rest {a}": "Partial, {a} remaining", "Überfällig seit {a} Tagen": "Overdue for {a} days", "Überfällig seit 1 Tag": "Overdue for 1 day", "überfällig seit {a} Tagen": "overdue for {a} days", "überfällig seit 1 Tag": "overdue for 1 day", "{a} gebuchte oder automatische Posten ausgeblendet. Die Summen oben zählen alle Posten.": "{a} booked or automatic items hidden. The totals above count all items.", "Status: Gebucht = Ist deckt den Plan (Bank, Eingabe oder Teilzahlungen). Teilweise = Ist kleiner als Plan. Erwartet = Fälligkeitstag noch nicht vorbei. Überfällig = Fälligkeitstag vorbei, aber keine Buchung. Automatisch = gilt ab Fälligkeit als Ist ohne Bankbuchung. Posten ohne Fälligkeitstag und Rhythmen länger als ein Monat sind nie überfällig; in vergangenen Monaten heißen sie Nicht gebucht. Der Status ist nur eine Anzeige, das Ist ändert er nicht.": "Status: Booked = actual covers the plan (bank, entry or partial payments). Partial = actual is less than plan. Expected = due date not yet passed. Overdue = due date passed but no booking. Automatic = counts as actual from the due date without a bank booking. Items without a due day and rhythms longer than a month are never overdue; in past months they are shown as Not booked. The status is only a display, it does not change the actual.",
  "{a} Zuordnungen, {b} Umsätze": "{a} assignments, {b} transactions", "0 bis 100, Standard 100 (z. B. 50 bei Telefon zur Hälfte beruflich)": "0 to 100, default 100 (e.g. 50 for a phone that is half business use)", "Anzahl {a}, Brutto {b}, absetzbar {c}": "Count {a}, gross {b}, deductible {c}", "Absetzbar": "Deductible", "Als CSV exportieren": "Export as CSV", "Als PDF exportieren": "Export as PDF", "Anteil absetzbar in %": "Share deductible in %", "Anteil absetzbar in % (nur dieser Umsatz)": "Share deductible in % (this transaction only)", "Automatisch (nach Zuordnung)": "Automatic (by assignment)", "Beleghinweis": "Receipt note", "Betrag im Vorjahr": "Amount last year", "Brutto": "Gross", "Die Liste ist vorbelegt und frei änderbar; sie hängt nicht an den Ausgaben-Kategorien. Eine Steuerart lässt sich erst löschen, wenn keine Zuordnung und kein markierter Umsatz mehr daran hängt.": "The list is pre-filled and freely changeable; it is independent of the expense categories. A tax type can only be deleted when no assignment and no marked transaction uses it any more.", "Diese Steuerart löschen?": "Delete this tax type?", "Diese Zuordnung entfernen? Die Umsätze verlieren die Steuerart (Einzelmarkierungen bleiben).": "Remove this assignment? The transactions lose the tax type (single marks stay).", "Eine Kategorie": "A category", "Ein Posten": "An item", "Einzelmarkierung": "Single mark", "Verwendung": "Usage", "Freitext, z. B. Beleg vorhanden und Ablageort. Es wird keine Datei gespeichert.": "Free text, e.g. receipt available and where it is filed. No file is stored.", "Hinweis: Ausgaben, die nach einer Steuerart aussehen, aber nicht markiert sind": "Hint: expenses that look like a tax type but are not marked", "Hinweis: im Vorjahr gezahlt, in diesem Jahr keine Buchung": "Hint: paid last year, no booking this year", "Keine Buchungen mit Steuerart in diesem Jahr": "No transactions with a tax type in this year", "Keine Steuerart (auch bei Zuordnung)": "No tax type (even with an assignment)", "Leer = Anteil der Zuordnung, sonst 100. Der Wert hier hat Vorrang.": "Empty = share of the assignment, otherwise 100. The value here takes priority.", "Letzte Zahlung im Vorjahr": "Last payment last year", "Markieren": "Mark", "Markiert": "Marked", "Neue Steuerart": "New tax type", "Neue Zuordnung": "New assignment", "Steuerart": "Tax type", "Steuerart im Steuerjahr": "Tax type in the tax year", "Steuerart umbenennen": "Rename tax type", "Steuerarten": "Tax types", "Steuerarten …": "Tax types …", "Steuerjahr": "Tax year", "Steuerjahr öffnen": "Open tax year", "Steuerjahr: Brutto": "Tax year: gross", "Steuerjahr: absetzbar": "Tax year: deductible", "Steuerjahr: markierte Ausgaben (Anzahl)": "Tax year: marked expenses (count)", "Zuordnung gespeichert": "Assignment saved", "Zuordnungen zu Steuerarten": "Assignments to tax types", "Zuordnungen …": "Assignments …", "Wirksam: {a}, Anteil {b}. „Automatisch“ gilt die Zuordnung von Posten oder Kategorie. Eine Einzelmarkierung bleibt bei „Regeln neu anwenden“ erhalten. Nur Ausgaben zählen.": "Effective: {a}, share {b}. “Automatic” applies the assignment of the item or category. A single mark is kept when you “Re-apply rules”. Only expenses count.", "Zurzeit keine Steuerart. „Automatisch“ gilt die Zuordnung von Posten oder Kategorie. Eine Einzelmarkierung bleibt bei „Regeln neu anwenden“ erhalten. Nur Ausgaben zählen.": "No tax type at the moment. “Automatic” applies the assignment of the item or category. A single mark is kept when you “Re-apply rules”. Only expenses count.", "Steuerjahr: {a}": "Tax year: {a}", "Übersicht {a}": "Overview {a}", "Steuer: {a}": "Tax: {a}", "Steuer: {a} {b}": "Tax: {a} {b}", "Ausgaben, die einer Steuerart zugeordnet sind (Posten oder Kategorie unter „Zuordnungen“) oder von Hand markiert wurden (Reiter Umsätze, Knopf „Steuer“). Maßgeblich ist das Buchungsdatum (Zahlungstag). Nur Ausgaben, nur die Gesamtsumme des Haushalts; Umbuchungen zählen nicht. Der absetzbare Betrag ist Brutto mal Anteil, je Buchung auf Cent gerundet. Keine Steuerberechnung und keine Prüfung, ob etwas absetzbar ist: das beurteilst du.": "Expenses that are assigned to a tax type (item or category under “Assignments”) or marked by hand (Transactions tab, “Tax” button). The booking date (payment day) counts. Expenses only, household total only; transfers do not count. The deductible amount is gross times share, rounded to the cent per transaction. No tax calculation and no check whether something is deductible: that is for you to judge.", "Alle Ausgaben eines Postens oder einer Kategorie (auch künftige) gehören dann zur Steuerart. Gilt für alle Jahre. Ein Posten hat Vorrang vor seiner Kategorie, eine Einzelmarkierung am Umsatz vor beidem. Der Anteil absetzbar gilt für alle diese Umsätze, außer ein Umsatz hat einen eigenen Anteil.": "All expenses of an item or category (including future ones) then belong to the tax type. Applies to all years. An item takes priority over its category, a single mark on a transaction over both. The share deductible applies to all these transactions unless a transaction has its own share.", "Keine Kandidaten gefunden.": "No candidates found.", "Keine Auffälligkeiten.": "Nothing unusual.", "Das Steuerjahr (eigener Reiter) wertet die markierten Ausgaben aus; die Beurteilung, was steuerlich zählt, liegt bei dir.": "The tax year (own tab) evaluates the marked expenses; judging what counts for tax is up to you.", "Posten oder Gegenseite": "Item or counterparty", "{a} Buchungen exportiert": "{a} transactions exported", "Bitte einen Posten wählen": "Please choose an item", "Zuordnung ändern: {a}": "Change assignment: {a}", "Eigener Anteil an diesem Umsatz": "Own share for this transaction", "einzeln": "single",
  "Suche": "Search",
  "Posten, Kategorie, Wer, Vertrag": "Item, category, who, contract",
  "Mit Zuordnung ({a})": "With assignments ({a})",
  "▸ Noch ohne Umsätze ({a})": "▸ Still without transactions ({a})",
  "▾ Noch ohne Umsätze ({a})": "▾ Still without transactions ({a})",
  "Posten mit einem Umsatz in den letzten 12 Monaten, geplante Posten (Start in diesem oder dem nächsten Monat) und Posten mit „Ist automatisch“.": "Items with a transaction in the last 12 months, planned items (start this or next month) and items set to \"Actual automatic\".",
  "Kein Treffer in diesem Abschnitt.": "No match in this section.",
  "Noch kein Posten mit Zuordnung.": "No item with assignments yet.",
  "Posten ohne Umsatz in den letzten 12 Monaten (Vorlagen, spätere oder frühere Posten). Sobald ein Umsatz zugeordnet wird, steht der Posten oben.": "Items without a transaction in the last 12 months (templates, later or earlier items). As soon as a transaction is assigned, the item moves to the top.",
  "In Worten": "In words",
  "greift nie": "never applies",
  "kein Treffer": "no match",
  "Alles, was zu dieser Regel passt, wird schon von einer früheren Regel oder einem Fixposten zugeordnet. Schiebe die Regel mit „Hoch“ nach oben oder ändere den Suchtext.": "Everything that matches this rule is already assigned by an earlier rule or a fixed item. Move the rule up with \"Up\" or change the search text.",
  "Zurzeit passt kein vorhandener Umsatz zu dieser Regel; für künftige Importe gilt sie weiter.": "No existing transaction matches this rule at the moment; it still applies to future imports.",
  "Mehrere Begriffe trennst du mit | (oder). „UND enthält“ muss zusätzlich vorkommen, „Enthält nicht“ darf nicht vorkommen; „Suchen in“ legt fest, wo gesucht wird. So wird ein Umsatz zugeordnet: Erst gilt die erste passende Regel in dieser Liste (mit „Hoch“ und „Runter“ änderst du die Reihenfolge; neue Regeln stehen ganz unten), passt keine, folgen deine Fixposten, dann Regeln mit „erst nach Fixposten“, zuletzt die Standardregeln. Von Hand gesetzte Kategorien werden nie überschrieben. Regeln mit „greift nie“ werden von einer früheren Regel oder einem Fixposten verdeckt. Warum ein Umsatz so zugeordnet ist, zeigt „Warum?“ in der Spalte „Herkunft“ im Reiter Umsätze.": "Separate several terms with | (or). \"AND contains\" must also occur, \"Does not contain\" must not occur; \"Search in\" sets where to search. This is how a transaction is assigned: first the first matching rule in this list applies (change the order with \"Up\" and \"Down\"; new rules are added at the bottom), if none matches your fixed items follow, then rules marked \"only after fixed items\", finally the default rules. Categories set by hand are never overwritten. Rules marked \"never applies\" are covered by an earlier rule or a fixed item. \"Why?\" in the \"Source\" column of the Transactions tab shows why a transaction was assigned the way it was.",
  "So liest sich die Regel:": "How the rule reads:",
  "Gib einen Suchtext ein, dann siehst du hier, welche Umsätze die Regel trifft.": "Enter a search text and you will see here which transactions the rule hits.",
  "Die Trefferliste konnte nicht berechnet werden.": "The hit list could not be calculated.",
  "Diese Regel trifft bisher keinen vorhandenen Umsatz.": "This rule does not hit any existing transaction yet.",
  "Diese Regel würde 1 Umsatz treffen:": "This rule would hit 1 transaction:",
  "Wirkung": "Effect",
  "Warum?": "Why?",
  "Zur Regel": "Go to rule",
  "Warum diese Zuordnung?": "Why this assignment?",
  "Kategorie oder Fixposten hast du von Hand gesetzt. Regeln überschreiben das nie.": "You set the category or fixed item by hand. Rules never overwrite that.",
  "Weil diese Regel in der Liste vor allen anderen passenden steht, gilt sie.": "It applies because it comes before all other matching rules in the list.",
  "Keine deiner Regeln trifft den Umsatz; deshalb gilt der Fixposten.": "None of your rules hits the transaction, so the fixed item applies.",
  "Die IBAN gehört zu einem eigenen Konto, der Umsatz ist eine Umbuchung.": "The IBAN belongs to one of your own accounts, so the transaction is a transfer.",
  "Es greift keine Regel und kein Fixposten; der Umsatz bleibt bei „Sonstige Ausgaben“ bzw. „Sonstige Einnahmen“.": "No rule and no fixed item applies; the transaction stays under \"Other expenses\" or \"Other income\".",
  "Hinweis: Die gespeicherte Zuordnung weicht von dieser Rechnung ab (zum Beispiel wurden Regeln geändert). „Regeln neu anwenden“ gleicht das an.": "Note: The stored assignment differs from this calculation (for example rules were changed). \"Apply rules again\" aligns them.",
  /* T-136: Wertpapierabrechnung */
  "Wertpapierabrechnung (PDF) importieren": "Import securities statement (PDF)",
  /* T-145: im Reiter Import */
  "Wertpapierabrechnung importieren …": "Import securities statement …",
  "Wertpapierabrechnung importieren": "Import securities statement",
  "Wertpapierabrechnung (PDF) hochladen": "Upload securities statement (PDF)",
  "Liest Wertpapierabrechnungen (PDF, mehrere Dateien möglich) im Layout eines Fondsanbieters: Käufe, Wiederanlagen, Verkäufe und Umschichtungen je Unterdepot. Ist das Layout unbekannt (anderer Anbieter, Quartalsauszug) oder geht der Bestand der Abrechnung nicht auf, wird die Datei gemeldet und nichts importiert. Danach folgt der Probelauf mit dem Abgleich „Bestand am …“; importiert wird erst nach deiner Bestätigung. Das Depot mit der Depotnummer der Abrechnung muss im Reiter Depot angelegt sein. Mit „Rückgängig“ im Importprotokoll wird alles wieder entfernt. Dieselbe Funktion erreichst du im Reiter Depot über „Wertpapierabrechnung importieren …“.":
    "Reads securities statements (PDF, several files possible) in the layout of one fund provider: purchases, reinvestments, sales and switches per sub-depot. If the layout is unknown (another provider, quarterly statement) or the holdings of a statement do not add up, the file is reported and nothing is imported. The dry run with the “Holdings on …” comparison follows; nothing is imported until you confirm. The depot with the depot number of the statement must exist on the Depot tab. “Undo” in the import log removes everything again. The same function is available on the Depot tab as “Import securities statement …”.",
  "Bitte nur PDF-Dateien der Wertpapierabrechnung wählen": "Please choose only PDF files of the securities statement",
  "Wertpapierabrechnung wird gelesen und geprüft …": "Reading and checking the securities statement …",
  "Wertpapierabrechnung abgelehnt (nichts gespeichert)": "Securities statement rejected (nothing saved)",
  "Wertpapierabrechnung geprüft": "Securities statement checked",
  "{a} neue Buchungen (davon {b} Wiederanlagen, {c} Verkäufe).": "{a} new transactions ({b} reinvestments, {c} sales).",
  "{a} neue Buchungen.": "{a} new transactions.",
  "{a} schon vorhanden, {b} doppelt in den Dateien, {c} neue Positionen.": "{a} already present, {b} duplicated within the files, {c} new positions.",
  "{a} hat denselben Inhalt wie {b} und wird nur einmal gelesen.": "{a} has the same content as {b} and is read only once.",
  "Unbekannte Positionen anlegen": "Create unknown positions",
  "Positionen werden über Depotnummer, Unterdepot und ISIN zugeordnet. Das Depot muss angelegt sein. „Wiederanlage“ ist ein Kauf aus einer Ausschüttung; die Steuerangaben stehen nur zur Information in der Spalte „Steuer“ der Buchung. Mit „Rückgängig“ im Importprotokoll wird alles wieder entfernt.": "Positions are matched by depot number, sub-depot and ISIN. The depot must exist. “Reinvestment” is a purchase from a distribution; the tax figures are shown for information only in the “Tax” column of the transaction. “Undo” in the import log removes everything again.",
  "Gebühr (Aufschlag)": "Fee (surcharge)",
  "Abgleich mit dem Bestand laut Abrechnung": "Comparison with the holdings according to the statement",
  "Kein Bestand zum Abgleichen.": "No holdings to compare.",
  "Laut Abrechnung": "According to statement",
  "In FinanzCheck (nach dem Import)": "In FinanzCheck (after the import)",
  "stimmt": "matches",
  "Abweichung {a}": "Deviation {a}",
  "Eine Abweichung heißt meist: ältere Abrechnungen oder ein Anfangsbestand fehlen in FinanzCheck, oder eine Buchung wurde von Hand geändert. Der Import ändert dadurch nichts.": "A deviation usually means: older statements or an opening balance are missing in FinanzCheck, or a transaction was changed by hand. The import does not change this.",
  "Es werden die ersten 400 Zeilen angezeigt.": "The first 400 rows are shown.",
  "schon vorhanden": "already present",
  "doppelt in den Dateien": "duplicated within the files",
  "Depot unbekannt": "Depot unknown",
  "Position fehlt": "Position missing",
  "neue Position": "new position",
  "Wiederanlage": "Reinvestment",
  "Umschichtung (Verkauf)": "Switch (sale)",
  "Verkauf mit Kauf": "Sale with purchase",
  "{a} Buchungen aus den Wertpapierabrechnungen importieren? Mit „Rückgängig“ im Importprotokoll lassen sie sich wieder entfernen.": "Import {a} transactions from the securities statements? You can remove them again with “Undo” in the import log.",
  "{a} neue Buchungen importiert.": "{a} new transactions imported.",
  "{a} neue Positionen angelegt.": "{a} new positions created.",
  "{a} schon vorhandene Buchungen wurden übersprungen.": "{a} transactions that were already present were skipped.",
  "{a} Positionen weichen vom Bestand laut Abrechnung ab (siehe Probelauf).": "{a} positions differ from the holdings according to the statement (see dry run).",
  "Rückgängig machen: Importprotokoll im Reiter Import.": "To undo: import log in the Import tab.",
  "{a} · Wertpapierabrechnung": "{a} · securities statement",
  "Neu importiert (Buchungen)": "Newly imported (transactions)",
  "davon Wiederanlagen": "of which reinvestments",
  "davon Verkäufe": "of which sales",
  "Neue Positionen": "New positions",
  "Schon vorhanden (übersprungen)": "Already present (skipped)",
  "Doppelt in den Dateien": "Duplicated within the files",
  "PDF (Wertpapierabrechnung)": "PDF (securities statement)",
  "Es werden {a} Buchungen dieses Imports entfernt.": "{a} transactions of this import will be removed.",
  "Es werden {a} Buchungen dieses Imports entfernt und {b} dabei angelegte Positionen.": "{a} transactions of this import and {b} positions created with it will be removed.",
  "{a} dabei angelegte Positionen bleiben bestehen, weil sie schon anders verwendet werden (Buchungen, Kurse oder Pläne).": "{a} positions created with it remain because they are used elsewhere (transactions, prices or plans).",
  "Die Buchungen lassen sich danach durch erneutes Hochladen der Abrechnungen wieder importieren.": "The transactions can be imported again afterwards by uploading the statements again.",
  "{a} Buchungen entfernt": "{a} transactions removed",
  "Kein Text im PDF gefunden (gescannt oder leer)": "No text found in the PDF (scanned or empty)",
  "Das ist ein Auszug oder eine Bestandsübersicht, keine Wertpapierabrechnung (nichts importiert)": "This is a statement or holdings overview, not a securities statement (nothing imported)",
  "Unbekanntes Layout: keine Wertpapierabrechnung im unterstützten Format": "Unknown layout: not a securities statement in the supported format",
  "Unbekanntes Layout: Depotnummer oder Unterdepot nicht gefunden": "Unknown layout: depot number or sub-depot not found",
  "Unterdepot passt nicht zur Depotnummer der Abrechnung": "Sub-depot does not match the depot number of the statement",
  "Fonds im Vortrag nicht eindeutig zuzuordnen": "Fund in the carry-forward line cannot be matched unambiguously",
  "Fonds im Bestand nicht eindeutig zuzuordnen": "Fund in the holdings line cannot be matched unambiguously",
  "Fonds einer Buchung nicht eindeutig zuzuordnen": "Fund of a transaction cannot be matched unambiguously",
  "Umsatzart „{a}“ wird nicht unterstützt (nichts importiert)": "Transaction type “{a}” is not supported (nothing imported)",
  "Zeile mit unerwarteter Spaltenzahl in der Umsatztabelle": "Row with an unexpected number of columns in the transaction table",
  "Buchung ohne Datum": "Transaction without a date",
  "{a} Zeile(n) der Umsatztabelle nicht erkannt (nichts importiert)": "{a} row(s) of the transaction table not recognised (nothing imported)",
  "Keine Buchung in der Abrechnung gefunden": "No transaction found in the statement",
  "Prüfung nicht bestanden: Bestand fehlt (nichts importiert)": "Check failed: holdings line missing (nothing imported)",
  "Prüfung nicht bestanden: Vortrag fehlt (nichts importiert)": "Check failed: carry-forward line missing (nothing imported)",
  "Prüfung nicht bestanden: Bestand stimmt nicht mit Vortrag und Buchungen überein (nichts importiert)": "Check failed: holdings do not match the carry-forward and the transactions (nothing imported)",
  "Nicht lesbar ({a})": "Not readable ({a})",
  "PDF nicht lesbar ({a})": "PDF not readable ({a})",
  "Dieselbe Buchung steht schon in einer anderen Datei dieses Uploads": "The same transaction is already in another file of this upload",
  "Kein Depot mit dieser Nummer angelegt": "No depot with this number exists",
  "Keine Position mit dieser ISIN im Unterdepot": "No position with this ISIN in the sub-depot",
  "gleicher Schlüssel wie bisheriger Import": "same key as the earlier import",
  "gleiche Buchung vorhanden": "same transaction already present",
  "gleiche Buchung vorhanden (Datum weicht um {a} Tage ab)": "same transaction already present (date differs by {a} days)",
  "Depot nicht angelegt, nichts importiert für Depotnummer: {a}. Bitte zuerst das Depot mit dieser Nummer anlegen.": "Depot not created, nothing imported for depot number: {a}. Please create the depot with this number first.",
  "{a} Buchungen ohne passende Position (Anlegen neuer Positionen ist ausgeschaltet).": "{a} transactions without a matching position (creating new positions is turned off).",
  "Bitte nur PDF-Dateien der Wertpapierabrechnung hochladen": "Please upload only PDF files of the securities statement",
  "Keine Wertpapierabrechnung hochgeladen (Datei finanzcheck_import/depot_statements.json nicht gefunden)": "No securities statement uploaded (file finanzcheck_import/depot_statements.json not found)",
  "depot_statements.json ist kein gültiges JSON": "depot_statements.json is not valid JSON",
  // --- Sammelabbuchungen und Vertragsnummer (T-142)
  "Gegenseite, Zweck, Vertragsnummer": "Counterparty, purpose, contract number", "Vertrag: {a}": "Contract: {a}", "Vertragsnummer": "Contract number", "Vertragsnummer: {a}": "Contract number: {a}",
  "Sammelabbuchung: {a} Verträge": "Collective debit: {a} contracts", "Sammelabbuchung aufteilen": "Split collective debit",
  "Im Verwendungszweck stehen mehrere Verträge mit Beträgen, deren Summe genau dem Umsatz entspricht": "The purpose lists several contracts with amounts whose sum exactly equals the transaction",
  "Nicht aufgeteilt: Summe passt nicht": "Not split: sum does not match",
  "Im Verwendungszweck stehen mehrere Verträge, aber die Summe der Beträge passt nicht zum Umsatz. Der Umsatz bleibt unverändert.": "The purpose lists several contracts, but the sum of the amounts does not match the transaction. The transaction stays unchanged.",
  "Vorschau: Die Teile stammen aus dem Verwendungszweck (Vertragsnummer und Betrag). Erst „Speichern“ teilt den Umsatz auf; „Aufteilung aufheben“ macht es rückgängig.": "Preview: the parts come from the purpose (contract number and amount). Only “Save” splits the transaction; “Remove split” undoes it.",
  "Der Fixposten des Umsatzes wird durch die Posten der Teile ersetzt.": "The fixed item of the transaction is replaced by the items of the parts.",
  "Fehlt bei einem Teil die Kategorie, wähle sie aus.": "If a part has no category, choose one.",
  "Vertrag abgelaufen": "Contract expired", "Vertrag abgelaufen: Posten beenden?": "Contract expired: end the item?", "Zum Vertragsende beenden": "End at contract end", "Ignorieren": "Ignore",
  "Vertragsende": "Contract end", "Plan endet nach": "Plan ends after", "Vertragsende {a}: Posten beenden?": "Contract end {a}: end the item?",
  "Posten beendet": "Item ended", "Hinweis ausgeblendet": "Alert hidden", "Posten zum Vertragsende automatisch beenden": "End items automatically at contract end",
  "Setzt das Ende eines Postens selbst, sobald sein Vertragsende vorbei ist (Standard aus). Rückgängig: das Ende im Posten leeren.": "Sets the end of an item by itself once its contract end has passed (default off). To undo, clear the end in the item.",
  "Eingeschaltet: Posten mit abgelaufenem Vertragsende werden automatisch beendet.": "On: items with an expired contract end are ended automatically.", "Ausgeschaltet": "Off",
  "Automatisch zum Vertragsende gesetzt. Leeren macht es rückgängig; der Posten bleibt dann aktiv.": "Set automatically at the contract end. Clearing it undoes this; the item then stays active.",
  "Bisheriger Text nicht lesbar: {a}. Formate: JJJJ-MM-TT oder TT.MM.JJJJ.": "Previous text not readable: {a}. Formats: YYYY-MM-DD or DD.MM.YYYY.",
  "Nach diesem Datum kann der Posten zum Vertragsende beendet werden (Hinweis im Reiter Posten).": "After this date the item can be ended at the contract end (alert in the Items tab).",
  "Posten „{a}“ zum Vertragsende ({b}) beenden? Der Plan endet damit nach diesem Monat (Monat, Prognose, Kalender). Gebuchte Umsätze, auch eine Einmalzahlung zum Vertragsende, bleiben dem Posten zugeordnet. Im Posten lässt sich das Ende wieder entfernen.": "End item “{a}” at the contract end ({b})? The plan then stops after that month (month view, forecast, calendar). Booked transactions, including a one-off payment at the contract end, stay assigned to the item. You can remove the end in the item again.",
  "Keine Sammelabbuchung erkannt": "No collective debit detected", "Vertrag {a}": "Contract {a}", "Posten: {a}": "Item: {a}", "Vertragsnr.": "Contract no.",
};

/* Bausteine für zusammengesetzte Sätze (Klartext der Regeln, Trefferliste, Erklärung; T-125): werden nur über TL() gelesen, nicht als Muster auf andere Texte angewendet */
const ENX = {
  "{a} oder {b}": "{a} or {b}",
  "{a} und {b}": "{a} and {b}",
  "{a}, {b}": "{a}, {b}",
  "{a} {b} enthält": "{a} contains {b}",
  "{a} nicht {b} enthält": "{a} does not contain {b}",
  "der Text aus Gegenseite und Verwendungszweck": "the text of counterparty and purpose combined",
  "die Gegenseite": "the counterparty",
  "der Verwendungszweck": "the purpose",
  "Gilt für Ausgaben": "Applies to expenses",
  "Gilt für Einnahmen": "Applies to income",
  "Gilt für Ausgaben und Einnahmen": "Applies to expenses and income",
  "Kategorie {a}": "category {a}",
  "Fixposten {a}": "fixed item {a}",
  "keine Zuordnung": "no assignment",
  "{a}, wenn {b}. Ergebnis: {c}.": "{a} if {b}. Result: {c}.",
  "Nur wenn kein Fixposten passt.": "Only if no fixed item matches.",
  "Regel Nr. {a}": "rule no. {a}",
  "verdeckt von {a}": "covered by {a}",
  "wird neu zugeordnet": "will be reassigned",
  "schon so zugeordnet": "already assigned this way",
  "von Hand gesetzt, bleibt": "set by hand, stays",
  "von Hand": "by hand",
  "offen": "open",
  "in der Gegenseite": "in the counterparty",
  "im Verwendungszweck": "in the purpose",
  "im Text (Gegenseite zusammen mit Verwendungszweck)": "in the text (counterparty together with purpose)",
  "Diese Regel würde {a} Umsätze treffen:": "This rule would hit {a} transactions:",
  "{a} würden bei „Regeln neu anwenden“ neu zugeordnet": "{a} would be reassigned by \"Apply rules again\"",
  "{a} sind schon so zugeordnet": "{a} are already assigned this way",
  "{a} von Hand gesetzt (bleiben unverändert)": "{a} set by hand (stay unchanged)",
  "{a} von einer früheren Regel oder einem Fixposten abgedeckt": "{a} covered by an earlier rule or a fixed item",
  "{a} Umsätze, die bisher durch diese Regel zugeordnet sind, treffen die geänderte Fassung nicht mehr und würden bei „Regeln neu anwenden“ anders zugeordnet.": "{a} transactions currently assigned by this rule no longer match the changed version and would be assigned differently by \"Apply rules again\".",
  "Achtung: {a} Treffer sind bisher von Hand oder durch eine andere Regel oder einen Fixposten anders zugeordnet. Prüfe die Beispiele, bevor du speicherst.": "Warning: {a} hits are currently assigned differently, by hand or by another rule or a fixed item. Check the examples before you save.",
  "Achtung: Die Regel trifft sehr viele Umsätze ({a} von {b}). Ist der Suchtext zu allgemein? Mit „UND enthält“ oder „Enthält nicht“ lässt sie sich eingrenzen.": "Warning: The rule hits very many transactions ({a} of {b}). Is the search text too general? \"AND contains\" or \"Does not contain\" can narrow it down.",
  "Diese Regel würde nie greifen: Alle passenden Umsätze sind schon zugeordnet durch {a}. Neue Regeln stehen ganz unten; mit „Hoch“ in der Regelliste rückst du sie nach oben, oder ändere den Suchtext.": "This rule would never apply: All matching transactions are already assigned by {a}. New rules are added at the bottom; move them up with \"Up\" in the rule list, or change the search text.",
  "Gezeigt werden die {a} neuesten von {b} Treffern.": "Showing the {a} newest of {b} hits.",
  "Heute würde deine Regel Nr. {a} greifen:": "Your rule no. {a} would apply today:",
  "Zugeordnet durch deine Regel Nr. {a}:": "Assigned by your rule no. {a}:",
  "Getroffener Text: {a}": "Text that matched: {a}",
  "Zusätzlich (UND) gefunden: {a}": "Also found (AND): {a}",
  "Heute würde der Fixposten {a} passen.": "The fixed item {a} would match today.",
  "Zugeordnet zum Fixposten {a}.": "Assigned to the fixed item {a}.",
  "Die Vertragsnummer {a} des Postens steht im Text.": "The contract number {a} of the item appears in the text.",
  "Der Name des Postens ({a}) steht im Text.": "The item name ({a}) appears in the text.",
  "Wörter aus dem Postennamen stehen im Text: {a}.": "Words from the item name appear in the text: {a}.",
  "Der Betrag {a} passt zum Plan ({b}, Abweichung bis 15 %).": "The amount {a} fits the plan ({b}, deviation up to 15 %).",
  "Der Betrag {a} passt zu einem früheren oder späteren Plan-Betrag.": "The amount {a} fits an earlier or later planned amount.",
  "Eingebaute Standardregel: {a}. Keine deiner Regeln und kein Fixposten passt. Mit „Regel“ legst du eine eigene Regel an.": "Built-in default rule: {a}. None of your rules and no fixed item matches. Use \"Rule\" to create your own rule.",
};

FinanzCheckPanel.iconSearch = iconSearch;
if (!customElements.get("finanzcheck-panel")) customElements.define("finanzcheck-panel", FinanzCheckPanel);
