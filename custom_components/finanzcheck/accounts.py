"""Konten (z. B. Sparkonten) mit Stand-Historie, ohne Home-Assistant-Abhängigkeit.

  account:  {"name", "bank", "number", "owner", "kind", "archived", optional "liability" (Verbindlichkeit: Stand zählt negativ),
             "rate" (monatliche Sparrate), "interest" (Zinssatz in % pro Jahr, monatlich auf den Stand gebucht, T-075), "cap" (Höchstsaldo), "rate_applied" (letzter Monat, für den die Rate gebucht wurde)}
  balances: {account_id: {"YYYY-MM-DD": kontostand}}   (alte Stände bleiben für den Verlauf erhalten)
"""

from __future__ import annotations

from datetime import date
from typing import Any


def mask(number: str | None) -> str | None:
    """Kontonummer gekürzt: nur die letzten 4 Zeichen sichtbar."""
    if not number:
        return None
    n = number.replace(" ", "")
    return "••••" + n[-4:] if len(n) > 4 else "••••"


def summary(
    accounts: dict[str, dict[str, Any]],
    balances: dict[str, dict[str, float]],
    upto: str | None = None,
) -> dict[str, Any]:
    """Aktueller und vorheriger Stand, Änderung und Verlauf je Konto; Summe aller aktiven Konten.

    upto (YYYY-MM-DD) begrenzt auf Stände bis zu diesem Tag (für rückwirkende Summen).
    """
    rows = []
    total = 0.0
    assets = liabilities = 0.0
    kinds: dict[str, float] = {}
    for aid, acc in accounts.items():
        if acc.get("archived"):
            continue
        hist = {d: v for d, v in balances.get(aid, {}).items() if upto is None or d <= upto}
        dates = sorted(hist)
        cur = hist[dates[-1]] if dates else None
        prev = hist[dates[-2]] if len(dates) > 1 else None
        if cur is not None:
            liab = bool(acc.get("liability"))
            total += -cur if liab else cur
            if liab:
                liabilities += cur
            else:
                assets += cur
            label = (acc.get("kind") or "").strip() or "Sonstige"
            kinds[label] = kinds.get(label, 0.0) + (-cur if liab else cur)
        rows.append(
            {
                "id": aid,
                "name": acc["name"],
                "bank": acc.get("bank"),
                "owner": acc.get("owner"),
                "kind": acc.get("kind"),
                "liability": bool(acc.get("liability")),
                "rate": acc.get("rate"),
                "cap": acc.get("cap"),
                "interest": acc.get("interest"),
                "number": mask(acc.get("number")),
                "balance": cur,
                "balance_date": dates[-1] if dates else None,
                "previous": prev,
                "previous_date": dates[-2] if len(dates) > 1 else None,
                "change": round(cur - prev, 2) if cur is not None and prev is not None else None,
                "history": [{"date": d, "balance": hist[d]} for d in dates],
            }
        )
    by_kind = [{"kind": k, "sum": round(v, 2)} for k, v in sorted(kinds.items(), key=lambda kv: -abs(kv[1]))]
    return {"accounts": rows, "total": round(total, 2), "assets": round(assets, 2), "liabilities": round(liabilities, 2), "by_kind": by_kind}


def rate_updates(accounts: dict[str, dict[str, Any]], balances: dict[str, dict[str, float]], today: date) -> list[dict[str, Any]]:
    """Automatische Sparraten und Zinsen (T-023, T-075): Konten mit `rate` und/oder `interest` (% p. a., nicht bei Schulden) erhöhen ihren Stand zum Monatswechsel um Zinsen auf den Vormonatsstand plus die Rate, höchstens bis `cap`.

    Gebucht wird je Monat nach `rate_applied` bis zum laufenden Monat, jeweils mit Datum 1. des Monats auf dem letzten bekannten Stand. Ohne
    `rate_applied` (Rate gerade gesetzt) wird nur der Monat gemerkt, rückwirkend entsteht nichts. Rückgabe je Konto: {"account", "applied" (neuer
    Monatsmerker), "entries": [(Datum, neuer Stand)]}; der Aufrufer schreibt sie."""
    out = []
    this_ym = today.strftime("%Y-%m")
    for aid, acc in accounts.items():
        rate = acc.get("rate") or 0.0
        interest = 0.0 if acc.get("liability") else float(acc.get("interest") or 0.0)  # Zinsen (T-075) nur auf Guthaben, nicht auf Schulden
        if acc.get("archived") or (rate <= 0 and interest <= 0):
            continue
        last = acc.get("rate_applied")
        if not last:
            out.append({"account": aid, "applied": this_ym, "entries": []})
            continue
        hist = balances.get(aid, {})
        cur = hist[max(hist)] if hist else 0.0
        cap = acc.get("cap")
        y, m = int(last[:4]), int(last[5:7])
        entries = []
        while f"{y:04d}-{m:02d}" < this_ym:
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
            new = round(cur + cur * interest / 1200.0, 2) + rate  # Zinsen auf den Stand des Vormonats (monatlich verzinst), dann die Sparrate
            if cap:
                new = min(new, float(cap))
            new = round(max(new, cur) if cap and cur >= cap else new, 2)
            if new != cur:
                entries.append((f"{y:04d}-{m:02d}-01", new))
            cur = new
        if entries or last != this_ym:
            out.append({"account": aid, "applied": f"{y:04d}-{m:02d}", "entries": entries})
    return out
