"""Schnittstelle für Add-ons (T-262): Umsätze und Salden entgegennehmen (Dienst `import_transactions`).

Ein Add-on (eigene Integration, z. B. Bankabruf) liefert Daten je eigenem Konto. Prüfung und Aufbereitung geschehen hier, danach
läuft dieselbe Verarbeitung wie beim Datei-Import (`bookings.plan_import`, `Store.apply_import`). Den Dubletten-Schlüssel bildet
FinanzCheck. Es wird nie ein Konto angelegt. Dieses Modul braucht kein Home Assistant.
"""
from __future__ import annotations

import math
import re
from datetime import date
from typing import Any

from . import bookings as bk
from .bankstatement import assign_unique_keys, booking_key

VERSION = 1
MAX_ACCOUNTS = 20
MAX_TRANSACTIONS = 5000
MAX_AMOUNT = 1e12

SOURCE_RX = re.compile(r"[\w .\-]{1,30}")
IBAN_RX = re.compile(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}")
DATE_RX = re.compile(r"\d{4}-\d{2}-\d{2}")

ACCOUNT_KEYS = {"iban", "transactions", "balance"}
TRANSACTION_KEYS = {"date", "valuta", "amount", "currency", "counterparty", "purpose", "iban", "type", "status"}
BALANCE_KEYS = {"date", "amount", "currency"}


def _obj(value: Any, allowed: set[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: Objekt erwartet")
    unknown = sorted(str(k) for k in set(value) - allowed)
    if unknown:
        raise ValueError(f"{where}: unbekannte Felder {', '.join(unknown)[:100]}")
    return value


def _list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{where}: Liste erwartet")
    return value


def _date(value: Any, where: str) -> str:
    if isinstance(value, date):  # YAML macht aus 2026-01-31 ein Datum
        value = value.isoformat()[:10]
    if isinstance(value, str) and DATE_RX.fullmatch(value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    raise ValueError(f"{where}: Datum im Format JJJJ-MM-TT erwartet")


def _amount(value: Any, where: str) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and abs(value) < MAX_AMOUNT:
        return round(float(value), 2)
    raise ValueError(f"{where}: Zahl erwartet")


def _text(value: Any, limit: int, where: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{where}: Text erwartet")
    return re.sub(r"\s+", " ", value).strip()[:limit]  # gleiche Kürzung wie beim CAMT-Import, damit Schlüssel übereinstimmen


def _foreign(entry: dict[str, Any], base: str, where: str) -> bool:
    cur = _text(entry.get("currency"), 3, f"{where}.currency").upper()
    return bool(cur) and cur != base


def parse(payload: dict[str, Any], base_currency: str = "EUR") -> dict[str, Any]:
    """Eingabe prüfen und vereinheitlichen. Wirft ValueError (ohne IBAN oder Inhalte im Text)."""
    if payload.get("version") != VERSION:
        raise ValueError(f"Nicht unterstützte Schnittstellen-Version (unterstützt: {VERSION})")
    source = payload.get("source")
    if not isinstance(source, str) or not SOURCE_RX.fullmatch(source.strip()):
        raise ValueError("source: Name des Add-ons erwartet (bis 30 Zeichen: Buchstaben, Ziffern, Leerzeichen, . - _)")
    raw = _list(payload.get("accounts"), "accounts")
    if not 1 <= len(raw) <= MAX_ACCOUNTS:
        raise ValueError(f"accounts: 1 bis {MAX_ACCOUNTS} Konten erwartet")
    accounts: list[dict[str, Any]] = []
    seen: set[str] = set()
    total = 0
    for i, entry in enumerate(raw):
        where = f"accounts[{i}]"
        entry = _obj(entry, ACCOUNT_KEYS, where)
        iban = bk.norm_iban(entry.get("iban") if isinstance(entry.get("iban"), str) else "")
        if not IBAN_RX.fullmatch(iban):
            raise ValueError(f"{where}.iban: gültige IBAN des eigenen Kontos erwartet")
        if iban in seen:
            raise ValueError(f"{where}.iban: Konto doppelt angegeben")
        seen.add(iban)
        transactions = _list(entry.get("transactions", []), f"{where}.transactions")
        total += len(transactions)
        if total > MAX_TRANSACTIONS:
            raise ValueError(f"Höchstens {MAX_TRANSACTIONS} Umsätze je Aufruf")
        acc: dict[str, Any] = {"iban": iban, "bookings": [], "balance": None, "pending": 0, "foreign": 0}
        for j, t in enumerate(transactions):
            at = f"{where}.transactions[{j}]"
            t = _obj(t, TRANSACTION_KEYS, at)
            status = t.get("status", "booked")
            if status not in ("booked", "pending"):
                raise ValueError(f"{at}.status: booked oder pending erwartet")
            if status == "pending":  # vorgemerkte Umsätze ändern sich noch: erst gebucht übernehmen
                acc["pending"] += 1
                continue
            if _foreign(t, base_currency, at):
                acc["foreign"] += 1
                continue
            booked = _date(t.get("date"), f"{at}.date")
            booking = {
                "date": booked,
                "valuta": _date(t["valuta"], f"{at}.valuta") if t.get("valuta") else booked,
                "amount": _amount(t.get("amount"), f"{at}.amount"),
                "type": _text(t.get("type"), 60, f"{at}.type") or "Umsatz",
                "counterparty": _text(t.get("counterparty"), 70, f"{at}.counterparty"),
                "purpose": _text(t.get("purpose"), 400, f"{at}.purpose"),
                "iban": bk.norm_iban(_text(t.get("iban"), 50, f"{at}.iban")) or None,
            }
            booking["key"] = booking_key(booking)
            acc["bookings"].append(booking)
        assign_unique_keys(acc["bookings"])
        if entry.get("balance") is not None:
            at = f"{where}.balance"
            bal = _obj(entry["balance"], BALANCE_KEYS, at)
            if _foreign(bal, base_currency, at):
                acc["foreign"] += 1
            else:
                acc["balance"] = {"date": _date(bal.get("date"), f"{at}.date"), "amount": _amount(bal.get("amount"), f"{at}.amount")}
        accounts.append(acc)
    return {"source": source.strip(), "accounts": accounts}


def run(store: Any, payload: dict[str, Any], dry_run: bool, set_balances: bool, base_currency: str, now: str) -> dict[str, Any]:
    """Probelauf oder Import. Schreibt nur, wenn `dry_run` aus ist und sich etwas ändert (häufige Abrufe füllen das Protokoll nicht)."""
    data = parse(payload, base_currency)
    by_iban = {bk.norm_iban(a.get("number")): aid for aid, a in store.accounts.items() if not a.get("archived") and bk.norm_iban(a.get("number"))}
    new: list[dict[str, Any]] = []
    files: list[dict[str, Any]] = []  # je bekanntem Konto, für Protokoll und Kontostände
    balances: list[dict[str, Any]] = []
    known: list[dict[str, Any]] = []
    unknown: list[str] = []
    unknown_iban: list[str] = []  # volle IBAN: Unterkonten enden oft gleich (nur in der Antwort, Dienst ist Administratoren vorbehalten)
    for i, acc in enumerate(data["accounts"]):
        aid = by_iban.get(acc["iban"])
        tail = acc["iban"][-4:]
        if aid is None:
            unknown.append(f"…{tail}")
            unknown_iban.append(acc["iban"])
            continue
        label = f"{data['source']} …{tail}"
        if any(f["datei"] == label for f in files):
            label = f"{label} ({i + 1})"
        for b in acc["bookings"]:
            new.append({**b, "own_account": aid})
        days = [b["date"] for b in acc["bookings"]]
        files.append({"datei": label, "format": "addon", "von": min(days, default=None), "bis": max(days, default=None), "anzahl": len(days)})
        if acc["balance"]:
            balances.append({"datei": label, "bis": acc["balance"]["date"], "endsaldo": acc["balance"]["amount"]})
        known.append({"konto": store.accounts[aid].get("name", ""), "iban_ende": tail, "account": aid, "datei": label, "anzahl": len(days)})

    resolver = (lambda name: store.find_category(name) or f"name:{name}") if dry_run else store.category_by_name
    plan = bk.plan_import(store.bookings, new, store.items, store.accounts, store.rules, resolver, store.deleted_bookings())
    stands = bk.plan_balances(balances, known, store.accounts, store.balances)
    changed = bk.changed_balances(stands)
    result: dict[str, Any] = {
        "dry_run": dry_run, "version": VERSION, **plan["stats"],
        "uebersprungen": plan["skipped"][:30], "moegliche": plan["possible"][:30],
        "konten": [{k: f[k] for k in ("konto", "iban_ende", "anzahl")} for f in known],
        "unbekannte_konten": unknown,
        "unbekannte_konten_iban": unknown_iban,
        "vorgemerkt_uebersprungen": sum(a["pending"] for a in data["accounts"]),
        "fremdwaehrung_uebersprungen": sum(a["foreign"] for a in data["accounts"]),
        "staende": [{**s, "konto": store.accounts[s["account"]].get("name", "")} for s in stands],
        "staende_setzen": set_balances, "staende_zu_setzen": len(changed),
    }
    if not dry_run and (plan["add"] or plan["remove"] or plan.get("assign") or (set_balances and changed)):
        touched = {b["own_account"] for b in plan["add"]} | {s["account"] for s in (changed if set_balances else [])}
        used = bk.import_files([f for f, k in zip(files, known) if k["anzahl"] or k["account"] in touched])
        store.apply_import(plan["add"], plan["remove"], plan["stats"], plan["skipped"], now, used, plan["possible"],
                           plan.get("assign"), changed if set_balances else None)
        result["protokoll_id"] = store.import_log()[-1]["id"]
    return result
