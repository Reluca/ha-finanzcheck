"""Persistenz in der HA-Storage der Integration (keine Extra-Datei/-DB)."""

from __future__ import annotations

import copy
import hashlib
import logging
import shutil
import uuid
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from . import accounts as accounts_logic
from . import bookings as booking_logic
from . import migrations
from . import rhythm
from .const import STORAGE_KEY, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


def csv_profile_id(header: list[str]) -> str:
    """Kennung eines CSV-Profils (aus den Spaltenköpfen; dieselbe Formel steht in paneldata.py)."""
    return hashlib.sha1("|".join(header).encode("utf-8")).hexdigest()[:8]


class FinanzStore:
    """Kategorien, Posten und Ist-Buchungen."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self.price_status: dict[str, Any] | None = None  # Ergebnis des letzten Online-Kursabrufs (nur im Speicher, nicht gespeichert)
        self.blocked: str | None = None  # Grund, warum die Daten nicht geladen wurden (zu neues Schema, fehlgeschlagene Migration)
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._listeners: list = []
        self.categories: dict[str, dict[str, Any]] = {}
        self.items: dict[str, dict[str, Any]] = {}
        self.actuals: dict[str, float] = {}  # "<item_id>|YYYY-MM" -> Betrag
        self.positions: dict[str, dict[str, Any]] = {}
        self.prices: dict[str, dict[str, float]] = {}  # position_id -> {Datum: Kurs}
        self.price_live: dict[str, dict[str, str]] = {}  # position_id -> {"day", "time"}: Kurs von heute ist noch Zwischenstand
        self.transactions: dict[str, dict[str, Any]] = {}
        self.plans: dict[str, dict[str, Any]] = {}
        self.depots: dict[str, dict[str, Any]] = {}
        self.settings: dict[str, Any] = {}
        self.bookings: dict[str, dict[str, Any]] = {}
        self.rules: dict[str, dict[str, Any]] = {}
        self.accounts: dict[str, dict[str, Any]] = {}
        self.balances: dict[str, dict[str, float]] = {}  # account_id -> {Datum: Stand}

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.blocked = None
        if data:
            try:
                if migrations.needs_migration(data):
                    await self._hass.async_add_executor_job(self._backup_before_migration, migrations.version_of(data))
                data, _ = migrations.migrate(data)
            except (migrations.SchemaTooNew, migrations.MigrationError) as err:
                # Nichts laden und nichts schreiben: die Datei bleibt unverändert, der Nutzer bekommt eine Meldung.
                self.blocked = str(err)
                _LOGGER.error("FinanzCheck lädt die Daten nicht: %s", err)
                return
        self.categories = data.get("categories", {})
        self.items = data.get("items", {})
        self.actuals = data.get("actuals", {})
        self.positions = data.get("positions", {})
        self.prices = data.get("prices", {})
        self.price_live = data.get("price_live", {})
        self.transactions = data.get("transactions", {})
        self.plans = data.get("plans", {})
        self.depots = data.get("depots", {})
        self.settings = data.get("settings", {})
        self.bookings = data.get("bookings", {})
        self.rules = data.get("rules", {})
        self.accounts = data.get("accounts", {})
        self.balances = data.get("balances", {})

    def _backup_before_migration(self, from_version: int) -> None:
        """Kopie der Datendatei neben der Hauptdatei, bevor Migrationsschritte laufen."""
        path = self._store.path
        try:
            shutil.copy2(path, f"{path}.bak_schema{from_version}")
        except FileNotFoundError:
            pass

    def restore_all(self, data: dict[str, Any]) -> None:
        """Ersetzt den gesamten Datenbestand durch `data` (aus `restore.read_export`). Bei einem Fehler bleibt der alte Stand."""
        if self.blocked:
            raise RuntimeError("Die Daten wurden nicht geladen; Wiederherstellung nicht möglich.")
        keys = [k for k in self._as_dict() if k != migrations.SCHEMA_KEY]
        before = {k: getattr(self, k) for k in keys}
        try:
            for k in keys:
                setattr(self, k, copy.deepcopy(data.get(k) or {}))
            self._save()
        except Exception:
            for k, v in before.items():
                setattr(self, k, v)
            raise

    def add_listener(self, callback):
        """Meldet Änderungen (für Sensoren und Statistik). Gibt eine Abmelde-Funktion zurück."""
        self._listeners.append(callback)
        return lambda: self._listeners.remove(callback) if callback in self._listeners else None

    def _save(self) -> None:
        if self.blocked:
            return  # Daten wurden nicht geladen (zu neues Schema): nie über die vorhandene Datei schreiben
        self._store.async_delay_save(self._as_dict, 1)
        for cb in list(self._listeners):
            try:
                cb()
            except Exception:  # noqa: BLE001 - ein Listener darf das Speichern nicht stören
                _LOGGER.exception("Listener-Fehler")

    def export_dict(self) -> dict[str, Any]:
        """Unabhängige Kopie des gesamten Datenbestands (für den Export)."""
        return copy.deepcopy(self._as_dict())

    def _as_dict(self) -> dict[str, Any]:
        return {
            migrations.SCHEMA_KEY: migrations.SCHEMA_VERSION,
            "categories": self.categories,
            "items": self.items,
            "actuals": self.actuals,
            "positions": self.positions,
            "prices": self.prices,
            "price_live": self.price_live,
            "transactions": self.transactions,
            "plans": self.plans,
            "depots": self.depots,
            "settings": self.settings,
            "bookings": self.bookings,
            "rules": self.rules,
            "accounts": self.accounts,
            "balances": self.balances,
        }

    # Kontoumsätze und Regeln
    def find_category(self, name: str) -> str | None:
        """Wie category_by_name, legt aber nichts an (für Probeläufe)."""
        keys = booking_logic.category_alias_keys(name)
        for cid, c in self.categories.items():
            if not c.get("archived") and booking_logic.fold(c["name"]) in keys:
                return cid
        return None

    def category_by_name(self, name: str) -> str:
        """Kategorie mit diesem Namen (ohne Beachtung von Groß-/Kleinschreibung und Umlauten) oder neu anlegen."""
        keys = booking_logic.category_alias_keys(name)  # Starter-Kategorien: deutscher und englischer Name sind dieselbe Kategorie
        for cid, c in self.categories.items():
            if not c.get("archived") and booking_logic.fold(c["name"]) in keys:
                return cid
        base = booking_logic.canonical_category(name) or name
        direction, icon = booking_logic.CATEGORIES.get(base, ("expense", None))
        label = booking_logic.category_label(name, self.settings.get("language"))
        return self.add_category(name=label, direction=direction, **({"icon": icon} if icon else {}))

    def add_booking(self, **fields: Any) -> str:
        bid = _new_id()
        self.bookings[bid] = {"source": "manual", "kind": "normal", "locked": False, "posted": False, "note": "",
                              "type": "Manuell", "iban": None, **fields}
        self._save()
        return bid

    IMPORT_LOG_MAX = 30  # so viele Importe bleiben im Protokoll (und damit rückgängig machbar)
    DELETED_MAX = 5000  # so viele gelöschte Bank-Umsätze werden gemerkt

    def apply_import(self, add: list[dict[str, Any]], remove: list[str], stats: dict[str, int] | None = None,
                     skipped: list[dict[str, Any]] | None = None, now: str | None = None, files: list[dict[str, Any]] | None = None,
                     possible: list[dict[str, Any]] | None = None, assign: dict[str, str] | None = None) -> int:
        """Umsätze übernehmen. Jeder Import bekommt eine Kennung (`import_id` an den Umsätzen) und einen Protokolleintrag;
        zusammengeführte manuelle Einträge werden darin aufbewahrt, damit der Import rückgängig gemacht werden kann."""
        iid = _new_id()
        merged = {bid: self.bookings.pop(bid) for bid in remove if bid in self.bookings}
        for rec in add:
            self.bookings[_new_id()] = {**rec, "import_id": iid}
        assigned = [bid for bid in (assign or {}) if bid in self.bookings]  # vorhandene Umsätze ohne Konto, die das Konto ergänzt bekommen (T-081)
        for bid in assigned:
            self.bookings[bid]["own_account"] = assign[bid]
        log = self.settings.setdefault("import_log", [])
        log.append({"id": iid, "time": now or datetime.now().isoformat(timespec="minutes"), "added": len(add), "stats": dict(stats or {}),
                    "skipped": (skipped or [])[:30], "merged": merged, "files": list(files or []), "possible": (possible or [])[:30],
                    "assigned": assigned})
        del log[: -self.IMPORT_LOG_MAX]
        self._save()
        return len(add)

    def import_log(self) -> list[dict[str, Any]]:
        return self.settings.get("import_log", [])

    def undo_import(self, iid: str, dry_run: bool = True) -> dict[str, int]:
        """Macht einen Import rückgängig: entfernt genau seine Umsätze und stellt die dabei zusammengeführten manuellen Einträge wieder her.
        Gemerkte gelöschte Umsätze bleiben unberührt; ein Rückgängig zählt nicht als Löschen (die Datei lässt sich erneut einlesen)."""
        entry = next((e for e in self.import_log() if e["id"] == iid), None)
        if entry is None:
            raise KeyError(f"Import {iid} unbekannt (oder schon aus dem Protokoll gefallen)")
        if entry.get("undone"):
            raise KeyError("Dieser Import wurde schon rückgängig gemacht")
        ids = [bid for bid, b in self.bookings.items() if b.get("import_id") == iid]
        assigned = [bid for bid in entry.get("assigned", []) if bid in self.bookings]
        info = {"konto_zurueckgesetzt": len(assigned), "entfernt": len(ids), "bearbeitet": sum(1 for i in ids if self.bookings[i].get("locked")),
                "verbucht": sum(1 for i in ids if self.bookings[i].get("posted")),
                "manuell_wiederhergestellt": len(entry.get("merged", {}))}
        if dry_run:
            return info
        for bid in ids:
            del self.bookings[bid]
        for bid in assigned:
            self.bookings[bid].pop("own_account", None)
        entry["assigned"] = []
        for bid, rec in entry.get("merged", {}).items():
            self.bookings.setdefault(bid, rec)
        entry["merged"] = {}
        entry["undone"] = datetime.now().isoformat(timespec="minutes")
        self._save()
        return info

    def deleted_bookings(self) -> list[dict[str, Any]]:
        return self.settings.get("deleted_bookings", [])

    def forget_deleted(self) -> int:
        """Vergisst die gemerkten gelöschten Umsätze: sie kommen beim nächsten Import wieder."""
        n = len(self.deleted_bookings())
        if n:
            self.settings["deleted_bookings"] = []
            self._save()
        return n

    def update_booking(self, bid: str, **fields: Any) -> None:
        if bid not in self.bookings:
            raise KeyError(f"Umsatz {bid} unbekannt")
        self.bookings[bid].update(fields)
        self._save()

    def delete_booking(self, bid: str) -> None:
        gone = self.bookings.pop(bid, None)
        if gone is None:
            raise KeyError(f"Umsatz {bid} unbekannt")
        if gone.get("source") == "bank" and gone.get("key"):  # merken, damit ein erneuter Import ihn nicht wieder anlegt
            mem = self.settings.setdefault("deleted_bookings", [])
            mem.append({"key": gone["key"], "sig": booking_logic.booking_sig(gone), "date": gone.get("date")})
            del mem[: -self.DELETED_MAX]
        self._save()

    def add_rule(self, **fields: Any) -> str:
        rid = _new_id()
        self.rules[rid] = {"archived": False, **fields}
        self._save()
        return rid

    def update_rule(self, rid: str, **fields: Any) -> None:
        if rid not in self.rules:
            raise KeyError(f"Regel {rid} unbekannt")
        self.rules[rid].update(fields)
        self._save()

    def move_rule(self, rid: str, direction: str) -> bool:
        """Regel in der Reihenfolge eine Stelle nach oben ("up") oder unten ("down") schieben (T-004). Die erste passende Regel gilt;
        archivierte Regeln zählen nicht mit und bleiben an ihrer Stelle. Rückgabe: False, wenn die Regel schon ganz oben/unten steht."""
        if rid not in self.rules:
            raise KeyError(f"Regel {rid} unbekannt")
        if direction not in ("up", "down"):
            raise ValueError("Richtung muss up oder down sein")
        keys = list(self.rules)
        slots = [n for n, k in enumerate(keys) if not self.rules[k].get("archived")]
        order = [keys[n] for n in slots]
        if rid not in order:
            raise KeyError(f"Regel {rid} ist archiviert")
        i = order.index(rid)
        j = i - 1 if direction == "up" else i + 1
        if j < 0 or j >= len(order):
            return False
        order[i], order[j] = order[j], order[i]
        for n, k in zip(slots, order):
            keys[n] = k
        self.rules = {k: self.rules[k] for k in keys}
        self._save()
        return True

    def delete_rule(self, rid: str) -> None:
        if self.rules.pop(rid, None) is None:
            raise KeyError(f"Regel {rid} unbekannt")
        self._save()

    # Einstellungen
    @property
    def pnl_start(self) -> str | None:
        """Startdatum der Gewinn-/Verlustrechnung (YYYY-MM-DD)."""
        return self.settings.get("pnl_start")

    @property
    def last_statement(self) -> dict[str, Any] | None:
        """Zuletzt importierter Kontoauszug ({"date", "closing"}) für die Lückenprüfung beim Upload."""
        return self.settings.get("last_statement")

    def set_last_statement(self, day: str, closing: float) -> None:
        cur = self.settings.get("last_statement")
        if not cur or day > cur.get("date", ""):
            self.settings["last_statement"] = {"date": day, "closing": closing}
            self._save()

    @property
    def csv_profiles(self) -> list[dict[str, Any]]:
        """Gemerkte CSV-Spaltenzuordnungen ({"header", "fields", "options"}), neueste zuerst; gleiche Kopfzeile = gleiches Profil."""
        return list(self.settings.get("csv_profiles", []))

    CSV_PROFILES_MAX = 10

    def save_csv_profile(self, header: list[str], fields: dict[str, Any], options: dict[str, Any], columns: list[str] | None = None,
                         name: str | None = None, today: str | None = None) -> None:
        """Zuordnung für Dateien mit diesen Spaltenköpfen merken. Name (frei wählbar), Spaltennamen und letzte Nutzung bleiben dabei erhalten."""
        old = next((p for p in self.csv_profiles if p.get("header") == header), {})
        rest = [p for p in self.csv_profiles if p.get("header") != header]
        prof = {"header": header, "fields": fields, "options": options, "name": old.get("name") or (name or "")[:60],
                "columns": (columns or old.get("columns") or [])[:30], "used": today or datetime.now().date().isoformat()}
        self.settings["csv_profiles"] = ([prof] + rest)[: self.CSV_PROFILES_MAX]
        self._save()

    def rename_csv_profile(self, pid: str, name: str) -> None:
        prof = next((p for p in self.csv_profiles if csv_profile_id(p.get("header", [])) == pid), None)
        if prof is None:
            raise KeyError("Profil unbekannt")
        prof["name"] = name.strip()[:60]
        self.settings["csv_profiles"] = self.csv_profiles
        self._save()

    def delete_csv_profile(self, pid: str) -> None:
        rest = [p for p in self.csv_profiles if csv_profile_id(p.get("header", [])) != pid]
        if len(rest) == len(self.csv_profiles):
            raise KeyError("Profil unbekannt")
        self.settings["csv_profiles"] = rest
        self._save()
        self._save()

    @property
    def learn_threshold(self) -> int:
        """Schwelle für Kategorievorschläge aus bisherigen Zuordnungen (T-031); 0 = aus."""
        v = self.settings.get("learn_threshold", booking_logic.LEARN_DEFAULT)
        return v if isinstance(v, int) and 0 <= v <= 50 else booking_logic.LEARN_DEFAULT

    def set_learn_threshold(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or not (value == 0 or 2 <= value <= 50):
            raise ValueError("Schwelle: 0 (aus) oder 2 bis 50")
        self.settings["learn_threshold"] = value
        self._save()

    def set_default_account(self, aid: str | None) -> None:
        """Standardkonto für den Reiter Umsätze (T-081); None = alle Konten."""
        if aid:
            if aid not in self.accounts:
                raise KeyError(f"Konto {aid} unbekannt")
            self.settings["default_account"] = aid
        else:
            self.settings.pop("default_account", None)
        self._save()

    def assign_account(self, aid: str | None, ids: list[str] | None = None, import_id: str | None = None, only_unassigned: bool = True) -> int:
        """Konto nachträglich zuordnen (T-081): für eine Auswahl von Umsätzen oder für alle eines Imports. Ändert keine Beträge und keinen Kontostand.
        aid None löscht die Zuordnung. Ohne ids/import_id: alle Umsätze ohne Konto."""
        if aid and aid not in self.accounts:
            raise KeyError(f"Konto {aid} unbekannt")
        n = 0
        for bid, b in self.bookings.items():
            if ids is not None and bid not in ids:
                continue
            if import_id is not None and b.get("import_id") != import_id:
                continue
            if only_unassigned and aid and b.get("own_account"):
                continue
            if (b.get("own_account") or None) == (aid or None):
                continue
            if aid:
                b["own_account"] = aid
            else:
                b.pop("own_account", None)
            n += 1
        if n:
            self._save()
        return n

    def set_pnl_start(self, day: str) -> None:
        self.settings["pnl_start"] = day
        self._save()

    @property
    def language(self) -> str:
        """Sprache für neu angelegte Namen (Starterpaket, Demo, automatisch angelegte Kategorien): "de" oder "en"."""
        return "en" if booking_logic.is_english(self.settings.get("language")) else "de"

    def set_language(self, language: str | None) -> None:
        if language:
            lang = "en" if booking_logic.is_english(language) else "de"
            if self.settings.get("language") != lang:
                self.settings["language"] = lang
                self._save()

    def ensure_default_language(self, language: str | None) -> None:
        """Erste Einrichtung: Sprache von Home Assistant übernehmen; später entscheidet die Wahl im Panel."""
        if "language" not in self.settings:
            self.settings["language"] = "en" if booking_logic.is_english(language or "de") else "de"
            self._save()

    def ensure_default_pnl_start(self, today_iso: str) -> None:
        if not self.settings.get("pnl_start"):
            self.settings["pnl_start"] = today_iso
            self._save()

    # Konten
    def add_account(self, **fields: Any) -> str:
        aid = _new_id()
        self.accounts[aid] = {"archived": False, **fields}
        self._save()
        return aid

    def update_account(self, aid: str, **fields: Any) -> None:
        if aid not in self.accounts:
            raise KeyError(f"Konto {aid} unbekannt")
        self.accounts[aid].update(fields)
        self._save()

    def set_balance(self, aid: str, day: str, balance: float) -> None:
        """Neuer Stand; frühere Stände bleiben erhalten, am selben Tag wird überschrieben."""
        if aid not in self.accounts:
            raise KeyError(f"Konto {aid} unbekannt")
        self.balances.setdefault(aid, {})[day] = balance
        self._save()

    def apply_account_rates(self, today: Any) -> int:
        """Automatische Sparraten buchen (T-023); gibt die Zahl neuer Stände zurück."""
        n = 0
        for u in accounts_logic.rate_updates(self.accounts, self.balances, today):
            for day, bal in u["entries"]:
                self.balances.setdefault(u["account"], {})[day] = bal
                n += 1
            self.accounts[u["account"]]["rate_applied"] = u["applied"]
        if n or any(a.get("rate") or a.get("interest") for a in self.accounts.values()):
            self._save()
        return n

    def delete_balance(self, aid: str, day: str) -> None:
        if self.balances.get(aid, {}).pop(day, None) is None:
            raise KeyError(f"Kein Stand für {aid} am {day}")
        self._save()

    # Depots (Depotnummer, Inhaber)
    def add_depot(self, **fields: Any) -> str:
        did = _new_id()
        self.depots[did] = {"archived": False, "owners": [], **fields}
        self._save()
        return did

    def update_depot(self, did: str, **fields: Any) -> None:
        if did not in self.depots:
            raise KeyError(f"Depot {did} unbekannt")
        self.depots[did].update(fields)
        self._save()

    # Depot
    def save(self) -> None:
        self._save()

    def add_position(self, **fields: Any) -> str:
        if fields.get("depot") and fields["depot"] not in self.depots:
            raise KeyError(f"Depot {fields['depot']} unbekannt")
        pid = _new_id()
        self.positions[pid] = {"archived": False, **fields}
        self._save()
        return pid

    def update_position(self, pid: str, **fields: Any) -> None:
        if pid not in self.positions:
            raise KeyError(f"Position {pid} unbekannt")
        self.positions[pid].update(fields)
        self._save()

    def set_price(self, pid: str, day: str, price: float) -> None:
        if pid not in self.positions:
            raise KeyError(f"Position {pid} unbekannt")
        self.prices.setdefault(pid, {})[day] = price
        if self.price_live.get(pid, {}).get("day") == day:  # von Hand gesetzt: kein Zwischenstand mehr
            del self.price_live[pid]
        self._save()

    def set_prices(self, pid: str, new: dict[str, float], live: dict[str, str] | None = None) -> int:
        """Mehrere Kurse übernehmen; gibt die Zahl neuer oder geänderter Einträge zurück.

        live: {"day", "time"}, wenn der Kurs des laufenden Handelstages nur ein Zwischenstand ist
        (wird beim nächsten Abruf überschrieben); None, sobald der Schlusskurs vorliegt.
        """
        hist = self.prices.setdefault(pid, {})
        changed = sum(1 for d, p in new.items() if hist.get(d) != p)
        hist.update(new)
        if (self.price_live.get(pid) or None) != live:
            changed += 1
            if live:
                self.price_live[pid] = live
            else:
                self.price_live.pop(pid, None)
        if changed:
            self._save()
        return changed

    def add_transaction(self, **fields: Any) -> str:
        if fields["position"] not in self.positions:
            raise KeyError(f"Position {fields['position']} unbekannt")
        tid = _new_id()
        self.transactions[tid] = {"status": "confirmed", "plan_id": None, "slot": None, **fields}
        self._save()
        return tid

    def add_generated(self, txs: list[dict[str, Any]]) -> int:
        for t in txs:
            self.transactions[_new_id()] = t
        if txs:
            self._save()
        return len(txs)

    def add_distribution(self, pid: str, day: str, amount: float, tax: float | None, note: str) -> str:
        """Ausschüttung/Dividende einer Position (T-007): Nettobetrag, der aufs Konto kam; Steuer nur zur Information."""
        if pid not in self.positions:
            raise KeyError(f"Position {pid} unbekannt")
        did = _new_id()
        entry = {"id": did, "date": day, "amount": amount, "note": note}
        if tax is not None:
            entry["tax"] = tax
        self.positions[pid].setdefault("distributions", []).append(entry)
        self._save()
        return did

    def delete_distribution(self, pid: str, did: str) -> None:
        if pid not in self.positions:
            raise KeyError(f"Position {pid} unbekannt")
        rest = [d for d in self.positions[pid].get("distributions", []) if d.get("id") != did]
        if len(rest) == len(self.positions[pid].get("distributions", [])):
            raise KeyError("Ausschüttung unbekannt")
        self.positions[pid]["distributions"] = rest
        self._save()

    def delete_transaction(self, tid: str) -> None:
        if self.transactions.pop(tid, None) is None:
            raise KeyError(f"Transaktion {tid} unbekannt")
        self._save()

    def add_plan(self, **fields: Any) -> str:
        pid = _new_id()
        self.plans[pid] = {"archived": False, "overrides": {}, **fields}
        self._save()
        return pid

    def update_plan(self, pid: str, **fields: Any) -> None:
        if pid not in self.plans:
            raise KeyError(f"Plan {pid} unbekannt")
        self.plans[pid].update(fields)
        self._save()

    # Kategorien
    def add_category(self, **fields: Any) -> str:
        cid = _new_id()
        self.categories[cid] = {"archived": False, "extra_fields": [], **fields}
        self._save()
        return cid

    def update_category(self, cid: str, **fields: Any) -> None:
        if cid not in self.categories:
            raise KeyError(f"Kategorie {cid} unbekannt")
        self.categories[cid].update(fields)
        self._save()

    def category_usage(self, cid: str) -> dict[str, int]:
        """Wo wird die Kategorie verwendet (T-093)? Umsätze (auch Teile aufgeteilter), Posten, Regeln und ein eigenes Budget."""
        if cid not in self.categories:
            raise KeyError(f"Kategorie {cid} unbekannt")
        umsaetze = sum(1 for b in self.bookings.values() if cid == b.get("category") or any(sp.get("category") == cid for sp in b.get("splits") or []))
        return {"umsaetze": umsaetze, "posten": sum(1 for i in self.items.values() if i.get("category") == cid),
                "regeln": sum(1 for r in self.rules.values() if r.get("category") == cid), "budget": 1 if self.categories[cid].get("budget") else 0}

    def delete_category(self, cid: str) -> None:
        """Löscht eine Kategorie, die nirgends verwendet wird (keine Umsätze, Posten, Regeln, kein Budget)."""
        use = self.category_usage(cid)
        if any(use.values()):
            parts = [f"{n} {w}" for n, w in ((use["umsaetze"], "Umsätze"), (use["posten"], "Posten"), (use["regeln"], "Regeln"), (use["budget"], "Budget")) if n]
            raise ValueError("Die Kategorie wird noch verwendet (" + ", ".join(parts) + "). Zuerst in eine andere Kategorie zusammenführen.")
        del self.categories[cid]
        self._save()

    def merge_categories(self, source: str, target: str, dry_run: bool = True) -> dict[str, Any]:
        """Kategorie `source` in `target` zusammenführen (gleiche Richtung): alle Verweise zeigen danach auf `target`, `source` wird gelöscht.
        Mit dry_run nur zählen. Ein Budget der Quelle geht auf das Ziel über, wenn das Ziel keins hat."""
        if source == target:
            raise ValueError("Quelle und Ziel sind dieselbe Kategorie")
        src, dst = self.categories.get(source), self.categories.get(target)
        if src is None or dst is None:
            raise KeyError("Kategorie unbekannt")
        if src.get("direction") != dst.get("direction"):
            raise ValueError("Zusammenführen geht nur bei gleicher Richtung (Ausgabe, Einnahme oder Sparen)")
        if dst.get("archived"):
            raise ValueError("Die Zielkategorie ist archiviert")
        use = self.category_usage(source)
        out: dict[str, Any] = {"dry_run": dry_run, **use, "budget_uebernommen": bool(src.get("budget") and not dst.get("budget"))}
        if dry_run:
            return out

        def fix(b: dict[str, Any]) -> None:
            if b.get("category") == source:
                b["category"] = target
            for sp in b.get("splits") or []:
                if sp.get("category") == source:
                    sp["category"] = target

        for b in self.bookings.values():
            fix(b)
        for entry in self.settings.get("import_log", []):  # zusammengeführte manuelle Einträge im Protokoll (Rückgängig)
            for b in (entry.get("merged") or {}).values():
                fix(b)
        for coll in (self.items, self.rules):
            for x in coll.values():
                if x.get("category") == source:
                    x["category"] = target
        if out["budget_uebernommen"]:
            for k in ("budget", "budget_carry", "budget_from"):
                if k in src:
                    dst[k] = src[k]
        del self.categories[source]
        self._save()
        return out

    # Posten
    def add_item(self, amount: float, amount_from: str, **fields: Any) -> str:
        if fields["category"] not in self.categories:
            raise KeyError(f"Kategorie {fields['category']} unbekannt")
        iid = _new_id()
        self.items[iid] = {
            "archived": False,
            "extra": {},
            "amounts": [{"from": amount_from, "amount": amount}],
            **fields,
        }
        self._save()
        return iid

    def update_item(self, iid: str, **fields: Any) -> None:
        if iid not in self.items:
            raise KeyError(f"Posten {iid} unbekannt")
        self.items[iid].update(fields)
        if fields.get("start"):
            rhythm.align_first_amount(self.items[iid], fields["start"])
        self._save()

    def set_amount(self, iid: str, amount_from: str, amount: float) -> None:
        """Neuen Plan-Betrag ab einem Monat (Beitragserhöhung), Vergangenheit bleibt."""
        if iid not in self.items:
            raise KeyError(f"Posten {iid} unbekannt")
        amounts = [a for a in self.items[iid]["amounts"] if a["from"] != amount_from]
        amounts.append({"from": amount_from, "amount": amount})
        self.items[iid]["amounts"] = sorted(amounts, key=lambda a: a["from"])
        self._save()

    def partials(self, ym: str | None = None) -> dict[str, list[dict[str, Any]]]:
        """Teilzahlungen (T-075): "Posten|Monat" -> Liste {id, amount, date}; mit ym nur dieser Monat, Schlüssel dann nur die Posten-ID."""
        all_parts = self.settings.get("partials", {})
        if ym is None:
            return all_parts
        return {k.split("|")[0]: v for k, v in all_parts.items() if k.endswith("|" + ym)}

    def add_partial(self, iid: str, ym: str, amount: float, day: str | None = None) -> float:
        """Teilzahlung zum Posten und Monat; das Ist ist die Summe der Teilzahlungen. Gibt das neue Ist zurück."""
        if iid not in self.items:
            raise KeyError(f"Posten {iid} unbekannt")
        key = f"{iid}|{ym}"
        parts = self.settings.setdefault("partials", {}).setdefault(key, [])
        if not parts and key in self.actuals:  # vorher von Hand erfasster Wert wird als erste Teilzahlung übernommen
            parts.append({"id": _new_id(), "amount": round(self.actuals[key], 2), "date": None})
        parts.append({"id": _new_id(), "amount": round(float(amount), 2), "date": day})
        self.actuals[key] = round(sum(p["amount"] for p in parts), 2)
        self._save()
        return self.actuals[key]

    def undo_partial(self, iid: str, ym: str) -> float | None:
        """Nimmt die letzte Teilzahlung zurück. Gibt das neue Ist zurück (None, wenn keine Teilzahlung mehr da ist)."""
        key = f"{iid}|{ym}"
        parts = self.settings.get("partials", {}).get(key)
        if not parts:
            raise KeyError("Keine Teilzahlung vorhanden")
        parts.pop()
        if parts:
            self.actuals[key] = round(sum(p["amount"] for p in parts), 2)
        else:
            self.settings["partials"].pop(key, None)
            self.actuals.pop(key, None)
        self._save()
        return self.actuals.get(key)

    def set_actual(self, iid: str, ym: str, amount: float | None) -> None:
        if iid not in self.items:
            raise KeyError(f"Posten {iid} unbekannt")
        key = f"{iid}|{ym}"
        self.settings.get("partials", {}).pop(key, None)  # ein von Hand gesetzter Wert ersetzt die Teilzahlungen
        if amount is None:
            self.actuals.pop(key, None)
        else:
            self.actuals[key] = amount
        self._save()
