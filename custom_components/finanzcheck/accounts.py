"""Konten (z. B. Sparkonten) mit Stand-Historie, ohne Home-Assistant-Abhängigkeit.

  account:  {"name", "bank", "number", "owner", "kind", "archived"}
  balances: {account_id: {"YYYY-MM-DD": kontostand}}   (alte Stände bleiben für den Verlauf erhalten)
"""

from __future__ import annotations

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
    for aid, acc in accounts.items():
        if acc.get("archived"):
            continue
        hist = {d: v for d, v in balances.get(aid, {}).items() if upto is None or d <= upto}
        dates = sorted(hist)
        cur = hist[dates[-1]] if dates else None
        prev = hist[dates[-2]] if len(dates) > 1 else None
        if cur is not None:
            total += cur
        rows.append(
            {
                "id": aid,
                "name": acc["name"],
                "bank": acc.get("bank"),
                "owner": acc.get("owner"),
                "kind": acc.get("kind"),
                "number": mask(acc.get("number")),
                "balance": cur,
                "balance_date": dates[-1] if dates else None,
                "previous": prev,
                "previous_date": dates[-2] if len(dates) > 1 else None,
                "change": round(cur - prev, 2) if cur is not None and prev is not None else None,
                "history": [{"date": d, "balance": hist[d]} for d in dates],
            }
        )
    return {"accounts": rows, "total": round(total, 2)}
