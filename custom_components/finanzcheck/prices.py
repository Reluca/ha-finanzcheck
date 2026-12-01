"""Kursquelle Yahoo Finance (inoffiziell). Parser sind rein und testbar, Netzwerk nur in YahooProvider.

Die ISIN wird per Yahoo-Suche in ein Börsensymbol aufgelöst (Xetra vor Frankfurt vor Stuttgart ...)
und danach gecacht. Es werden nur Kurse in EUR übernommen.
Nur für den privaten Gebrauch; Nutzungsbedingungen von Yahoo beachten.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

_LOGGER = logging.getLogger(__name__)

SEARCH_URL = "https://query1.finance.yahoo.com/v1/finance/search"
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
HEADERS = {"User-Agent": "Mozilla/5.0"}
EXCHANGE_PREFERENCE = ("XETRA", "Frankfurt", "Stuttgart", "Tradegate", "Berlin", "Munich", "Hamburg")
QUOTE_TYPES = {"EQUITY", "ETF", "MUTUALFUND"}


class ProviderError(Exception):
    """Kursquelle lieferte nichts Brauchbares."""


def pick_symbol(search: dict[str, Any]) -> str | None:
    """Bestes Symbol aus einer Yahoo-Suchantwort (bevorzugte deutsche Börsenplätze)."""
    quotes = [
        q
        for q in search.get("quotes", [])
        if q.get("symbol") and q.get("quoteType", "EQUITY") in QUOTE_TYPES
    ]
    if not quotes:
        return None

    def rank(q: dict[str, Any]) -> int:
        exch = q.get("exchDisp") or ""
        return EXCHANGE_PREFERENCE.index(exch) if exch in EXCHANGE_PREFERENCE else len(EXCHANGE_PREFERENCE)

    return min(quotes, key=rank)["symbol"]


def rank_symbols(search: dict[str, Any]) -> list[str]:
    """Alle Symbole einer Yahoo-Suchantwort, deutsche Börsenplätze zuerst."""
    quotes = [
        q
        for q in search.get("quotes", [])
        if q.get("symbol") and q.get("quoteType", "EQUITY") in QUOTE_TYPES
    ]

    def rank(q: dict[str, Any]) -> int:
        exch = q.get("exchDisp") or ""
        return EXCHANGE_PREFERENCE.index(exch) if exch in EXCHANGE_PREFERENCE else len(EXCHANGE_PREFERENCE)

    return [q["symbol"] for q in sorted(quotes, key=rank)]


# OpenFIGI-Börsencode -> Yahoo-Suffix (deutsche Plätze, Reihenfolge = Vorrang)
FIGI_SUFFIX = {"GY": ".DE", "GR": ".DE", "GF": ".F", "GS": ".SG", "GM": ".MU", "GB": ".BE", "GH": ".HM", "GD": ".DU"}
FIGI_URL = "https://api.openfigi.com/v3/mapping"


def figi_candidates(figi_item: dict[str, Any]) -> list[str]:
    """Yahoo-Symbole aus einem OpenFIGI-Mapping-Ergebnis (ein Eintrag der Antwortliste)."""
    order = list(FIGI_SUFFIX)
    rows = [x for x in figi_item.get("data", []) if x.get("ticker") and x.get("exchCode") in FIGI_SUFFIX]
    rows.sort(key=lambda x: order.index(x["exchCode"]))
    out: list[str] = []
    for x in rows:
        sym = x["ticker"].replace(" ", "-") + FIGI_SUFFIX[x["exchCode"]]
        if sym not in out:
            out.append(sym)
    return out


def parse_chart(data: dict[str, Any], now_ts: float | None = None) -> tuple[dict[str, float], str | None]:
    """Tagesschlusskurse {YYYY-MM-DD: kurs} und Währung aus einer Yahoo-Chartantwort.

    Der Eintrag des laufenden Handelstages wird verworfen, solange der Handel noch läuft
    (sonst würde ein Zwischenstand als Schlusskurs gebucht).
    """
    out, currency, live = parse_chart_live(data, now_ts)
    if live:
        del out[live["day"]]
    return out, currency


def parse_chart_live(
    data: dict[str, Any], now_ts: float | None = None
) -> tuple[dict[str, float], str | None, dict[str, str] | None]:
    """Wie parse_chart, behält aber den Zwischenstand des laufenden Handelstages.

    Dritter Wert: {"day": YYYY-MM-DD, "time": HH:MM} (Börsenzeit des letzten Kurses), wenn der
    Kurs des heutigen Tages noch kein Schlusskurs ist, sonst None.
    """
    chart = data.get("chart") or {}
    results = chart.get("result")
    if not results:
        raise ProviderError(str((chart.get("error") or {}).get("description", "keine Daten")))
    res = results[0]
    meta = res.get("meta", {})
    stamps = res.get("timestamp") or []
    closes = ((res.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    offset = int(meta.get("gmtoffset", 0))
    out: dict[str, float] = {}
    for ts, close in zip(stamps, closes):
        if close is None:
            continue
        day = (datetime.fromtimestamp(ts, timezone.utc) + timedelta(seconds=offset)).date().isoformat()
        out[day] = round(float(close), 4)
    live = None
    if now_ts is not None and out:
        end = ((meta.get("currentTradingPeriod") or {}).get("regular") or {}).get("end")
        today = (datetime.fromtimestamp(now_ts, timezone.utc) + timedelta(seconds=offset)).date().isoformat()
        if end is not None and now_ts < end and today in out:
            quoted = meta.get("regularMarketTime")
            when = datetime.fromtimestamp(quoted if quoted else now_ts, timezone.utc) + timedelta(seconds=offset)
            live = {"day": today, "time": when.strftime("%H:%M")}
    return out, meta.get("currency"), live


class YahooProvider:
    def __init__(self, session) -> None:
        self._session = session

    async def _request(self, method: str, url: str, **kw: Any) -> dict[str, Any]:
        import aiohttp

        async with self._session.request(
            method, url, headers={**HEADERS, **kw.pop("headers", {})},
            timeout=aiohttp.ClientTimeout(total=20), **kw
        ) as resp:
            resp.raise_for_status()
            return await resp.json(content_type=None)

    async def async_resolve(self, isin: str) -> str | None:
        return pick_symbol(await self._request("GET", SEARCH_URL, params={"q": isin}))

    async def async_history(
        self, symbol: str, range_: str
    ) -> tuple[dict[str, float], str | None, dict[str, str] | None]:
        data = await self._request(
            "GET", CHART_URL.format(symbol=symbol), params={"range": range_, "interval": "1d"}
        )
        return parse_chart_live(data, datetime.now(timezone.utc).timestamp())

    async def _try(self, symbol: str, range_: str) -> tuple[dict[str, float], dict[str, str] | None] | None:
        """Kurse eines Symbols (mit Zwischenstand von heute), nur wenn in EUR und nicht leer."""
        try:
            hist, currency, live = await self.async_history(symbol, range_)
        except Exception:  # noqa: BLE001 - Symbol unbrauchbar, nächster Kandidat
            return None
        return (hist, live) if hist and currency == "EUR" else None

    async def async_find(
        self, isin: str | None, cached: str | None, range_: str
    ) -> tuple[str, dict[str, float], dict[str, str] | None] | None:
        """Bestes Symbol mit EUR-Kursen: gemerktes Symbol, Yahoo-Suche, dann OpenFIGI.

        Ergebnis: (Symbol, Kurse, Zwischenstand-Info oder None). Der Kurs des laufenden Handelstages
        ist in den Kursen enthalten und wird bei jedem Abruf überschrieben, bis der Schlusskurs kommt.
        """
        tried: set[str] = set()

        async def attempt(symbol: str):
            if symbol in tried:
                return None
            tried.add(symbol)
            got = await self._try(symbol, range_)
            return (symbol, got[0], got[1]) if got else None

        if cached and (found := await attempt(cached)):
            return found
        if not isin:
            return None
        try:
            symbols = rank_symbols(await self._request("GET", SEARCH_URL, params={"q": isin}))
        except Exception:  # noqa: BLE001
            symbols = []
        for sym in symbols:
            if found := await attempt(sym):
                return found
        try:
            res = await self._request(
                "POST", FIGI_URL, json=[{"idType": "ID_ISIN", "idValue": isin}],
                headers={"Content-Type": "application/json"},
            )
            figi_syms = figi_candidates(res[0]) if res else []
        except Exception:  # noqa: BLE001
            figi_syms = []
        for sym in figi_syms:
            if found := await attempt(sym):
                return found
        return None
