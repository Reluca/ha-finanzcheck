"""Einmaliger, idempotenter Import eines Importplans (JSON) ohne Home-Assistant-Abhängigkeit.

Der Plan entsteht lokal mit import/parse_input.py. Mehrfaches Ausführen legt nichts doppelt an:
Depots werden über die Depotnummer erkannt, Positionen über Depot+Unterdepot+ISIN, Buchungen und
Anfangsbestände über einen eindeutigen Schlüssel (`slot`).
"""

from __future__ import annotations

import copy
import uuid
from collections import Counter
from typing import Any

OPENING_NOTE = "Anfangsbestand (neutral zum Kurs bei Import)"


class DryStore:
    """Probelauf: arbeitet auf einer Kopie der Daten, schreibt nichts. Gleiche Schnittstelle wie FinanzStore."""

    def __init__(self, store: Any) -> None:
        for attr in ("depots", "positions", "transactions", "accounts", "balances", "categories", "items"):
            setattr(self, attr, copy.deepcopy(getattr(store, attr)))

    @staticmethod
    def _id() -> str:
        return uuid.uuid4().hex[:8]

    def add_depot(self, **f: Any) -> str:
        i = self._id()
        self.depots[i] = {"archived": False, "owners": [], **f}
        return i

    def add_position(self, **f: Any) -> str:
        i = self._id()
        self.positions[i] = {"archived": False, **f}
        return i

    def add_transaction(self, **f: Any) -> str:
        if f["position"] not in self.positions:
            raise KeyError(f"Position {f['position']} unbekannt")
        i = self._id()
        self.transactions[i] = {"status": "confirmed", "plan_id": None, "slot": None, **f}
        return i

    def add_account(self, **f: Any) -> str:
        i = self._id()
        self.accounts[i] = {"archived": False, **f}
        return i

    def set_balance(self, aid: str, day: str, balance: float) -> None:
        self.balances.setdefault(aid, {})[day] = balance

    def add_category(self, **f: Any) -> str:
        i = self._id()
        self.categories[i] = {"archived": False, "extra_fields": [], **f}
        return i

    def add_item(self, amount: float, amount_from: str, **f: Any) -> str:
        if f["category"] not in self.categories:
            raise KeyError(f"Kategorie {f['category']} unbekannt")
        i = self._id()
        self.items[i] = {"archived": False, "extra": {}, "amounts": [{"from": amount_from, "amount": amount}], **f}
        return i

    def save(self) -> None:  # Probelauf: nichts zu speichern
        return None


def _clean(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}


def apply_plan(store: Any, plan: dict[str, Any]) -> dict[str, int]:
    """Plan einspielen. store ist FinanzStore oder DryStore. Gibt Zähler zurück."""
    c: Counter = Counter()

    depot_by_name: dict[str, str] = {}
    for d in plan.get("depots", []):
        did = next((i for i, x in store.depots.items() if x.get("number") == d["number"]), None)
        if did is None:
            did = store.add_depot(**_clean({"name": d["name"], "number": d["number"],
                                            "owners": d["owners"], "kind": d.get("kind")}))
            c["depots_neu"] += 1
        else:
            c["depots_vorhanden"] += 1
        depot_by_name[d["name"]] = did

    pos_by_key: dict[tuple[str, str, str], str] = {}
    for p in plan.get("positions", []):
        if p["depot"] not in depot_by_name:
            raise ValueError(f"Position {p['name']}: Depot {p['depot']} nicht im Plan")
        did = depot_by_name[p["depot"]]
        pid = next((i for i, x in store.positions.items()
                    if x.get("depot") == did and x.get("ud") == p["ud"] and x.get("isin") == p["isin"]), None)
        if pid is None:
            pid = store.add_position(**_clean({"name": p["name"], "isin": p["isin"], "depot": did, "ud": p["ud"],
                                               "group": p.get("group"), "asset_class": p.get("asset_class")}))
            c["positionen_neu"] += 1
        else:
            c["positionen_vorhanden"] += 1
        pos_by_key[(p["depot"], p["ud"], p["isin"])] = pid

    slots = {t.get("slot") for t in store.transactions.values() if t.get("slot")}

    def book(key: tuple[str, str, str], slot: str, fix_price: bool = False, **fields: Any) -> None:
        if slot in slots:
            existing = next(t for t in store.transactions.values() if t.get("slot") == slot)
            if fix_price and abs(existing["price"] - fields["price"]) > 1e-9:
                existing["price"] = fields["price"]
                c["anfangsbestaende_korrigiert"] += 1
            else:
                c["buchungen_vorhanden"] += 1
            return
        if key not in pos_by_key:
            raise ValueError(f"Buchung für unbekannte Position {key[2]} im Depot {key[0]}")
        store.add_transaction(position=pos_by_key[key], fees=0.0, slot=slot, status="confirmed", **_clean(fields))
        slots.add(slot)
        c["buchungen_neu"] += 1

    for t in plan.get("transactions", []):
        key = (t["depot"], t["ud"], t["isin"])
        book(key, f"import|{t['depot']}|{t['ud']}|{t['isin']}|{t['date']}|{t['side']}|{t['units']}",
             date=t["date"], side=t["side"], units=t["units"], price=t["price"], tax=t.get("tax"),
             note=t.get("art", ""))

    for o in plan.get("opening", []):
        key = (o["depot"], o["ud"], o["isin"])
        book(key, f"import|opening|{o['depot']}|{o['ud']}|{o['isin']}",
             fix_price=True, date=plan["opening_date"], side="buy", units=o["units"], price=o["price"],
             note=OPENING_NOTE)

    cat_by_name: dict[str, str] = {}
    for cat in plan.get("categories", []):
        cid = next((i for i, x in store.categories.items() if x["name"] == cat["name"]), None)
        if cid is None:
            cid = store.add_category(**_clean({"name": cat["name"], "direction": cat["direction"],
                                               "group": cat.get("group"), "icon": cat.get("icon"),
                                               "auto_actual": cat.get("auto_actual")}))
            c["kategorien_neu"] += 1
        else:
            c["kategorien_vorhanden"] += 1
        cat_by_name[cat["name"]] = cid
    for it in plan.get("items", []):
        if it["category"] not in cat_by_name:
            raise ValueError(f"Posten {it['name']}: Kategorie {it['category']} nicht im Plan")
        cid = cat_by_name[it["category"]]
        nr = (it.get("extra") or {}).get("Vertragsnummer")
        exists = any(x["name"] == it["name"] and (x.get("extra") or {}).get("Vertragsnummer") == nr
                     for x in store.items.values())
        if exists:
            c["posten_vorhanden"] += 1
            continue
        store.add_item(it["amount"], it["amount_from"], **_clean({
            "name": it["name"], "category": cid, "direction": it["direction"], "rhythm": it["rhythm"],
            "start": it["amount_from"], "due_day": it.get("due_day"), "extra": it.get("extra"),
            "note": it.get("note")}))
        c["posten_neu"] += 1

    for k in plan.get("konto_kandidaten", []):
        number = f"{k['depot_number']} UD{k['ud']}"
        aid = next((i for i, x in store.accounts.items() if x.get("number") == number and x["name"] == k["name"]), None)
        if aid is None:
            aid = store.add_account(**_clean({"name": k["name"], "number": number, "kind": "Riester",
                                              "owner": ", ".join(k.get("owners", []))}))
            c["konten_neu"] += 1
        else:
            c["konten_vorhanden"] += 1
        if k["balance_date"] not in store.balances.get(aid, {}):
            store.set_balance(aid, k["balance_date"], k["value"])
            c["staende_neu"] += 1
    if c.get("anfangsbestaende_korrigiert") and hasattr(store, "save"):
        store.save()
    return dict(c)
