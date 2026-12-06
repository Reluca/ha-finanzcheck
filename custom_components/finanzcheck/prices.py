"""Kursquelle Yahoo Finance (inoffiziell). Parser sind rein und testbar, Netzwerk nur in YahooProvider.

Die ISIN wird per Yahoo-Suche in ein Börsensymbol aufgelöst (Xetra vor Frankfurt vor Stuttgart ...)
und danach gecacht. Es werden nur Kurse in der Währung der Auswertung übernommen (Standard EUR).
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


def online_enabled(settings: dict[str, Any] | None) -> bool:
    """Ist die Online-Kursabfrage (Yahoo, OpenFIGI, Alpha Vantage) eingeschaltet? Ohne Eintrag: aus."""
    return bool((settings or {}).get("online_prices", False))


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


def convert_series(prices: dict[str, float], fx: dict[str, float]) -> dict[str, float]:
    """Rechnet Kurse einer Fremdwährung mit Tageskursen (Wechselkurs je Tag) in die Heimatwährung um (T-076).

    Fehlt für einen Tag der Wechselkurs (Wochenende, Feiertag), gilt der letzte frühere; liegt keiner davor, der erste spätere. Tage ohne
    jeden Wechselkurs entfallen (leere Kursreihe heißt: nicht umrechenbar)."""
    days = sorted(fx)
    out: dict[str, float] = {}
    for day, price in prices.items():
        if not days:
            break
        earlier = [d for d in days if d <= day]
        rate = fx[earlier[-1]] if earlier else fx[days[0]]
        out[day] = round(price * rate, 4)
    return out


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

    async def async_fx(self, from_cur: str, to_cur: str, range_: str) -> dict[str, float] | None:
        """Tageskurse der Fremdwährung in `to_cur` (Yahoo-Symbol z. B. USDEUR=X) für die Umrechnung von Kursen (T-076); None ohne Treffer."""
        got = await self._try(f"{from_cur.upper()}{to_cur.upper()}=X", range_, to_cur)
        return got[0] if got else None

    async def _try(
        self, symbol: str, range_: str, currency: str = "EUR"
    ) -> tuple[dict[str, float], dict[str, str] | None] | None:
        """Kurse eines Symbols (mit Zwischenstand von heute), nur wenn in der gewünschten Währung und nicht leer."""
        try:
            hist, found_cur, live = await self.async_history(symbol, range_)
        except Exception:  # noqa: BLE001 - Symbol unbrauchbar, nächster Kandidat
            return None
        return (hist, live) if hist and (found_cur or "").upper() == currency.upper() else None

    async def async_find(
        self, isin: str | None, cached: str | None, range_: str, currency: str = "EUR"
    ) -> tuple[str, dict[str, float], dict[str, str] | None] | None:
        """Bestes Symbol mit Kursen in der Währung `currency`: gemerktes Symbol, Yahoo-Suche, dann OpenFIGI.

        Ergebnis: (Symbol, Kurse, Zwischenstand-Info oder None). Der Kurs des laufenden Handelstages
        ist in den Kursen enthalten und wird bei jedem Abruf überschrieben, bis der Schlusskurs kommt.
        """
        tried: set[str] = set()

        async def attempt(symbol: str):
            if symbol in tried:
                return None
            tried.add(symbol)
            got = await self._try(symbol, range_, currency)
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


# ---------------------------------------------------------------- Zweite Kursquelle: Alpha Vantage (optional, eigener kostenloser API-Schlüssel)
AV_URL = "https://www.alphavantage.co/query"
AV_SUFFIX = {".DE": ".DEX", ".F": ".FRK"}  # Yahoo-Endung -> Alpha-Vantage-Endung (Xetra, Frankfurt)


class RateLimited(ProviderError):
    """Das Tageskontingent des kostenlosen Schlüssels ist aufgebraucht (oder zu viele Abrufe pro Minute)."""


def _av_check(data: dict[str, Any]) -> None:
    """Fehler- und Limit-Antworten von Alpha Vantage (HTTP 200 mit Hinweistext) erkennen."""
    for key in ("Error Message", "Information", "Note"):
        if key in data:
            text = str(data[key])
            if "rate limit" in text.lower() or "requests per" in text.lower() or "premium" in text.lower() or key == "Note":
                raise RateLimited(text[:160])
            raise ProviderError(text[:160])


def to_av_symbol(symbol: str | None) -> str | None:
    """Yahoo-Symbol in die Schreibweise von Alpha Vantage umsetzen (SAP.DE -> SAP.DEX); ohne bekannte Endung unverändert."""
    if not symbol:
        return None
    for yahoo, av in AV_SUFFIX.items():
        if symbol.upper().endswith(yahoo):
            return symbol[: -len(yahoo)] + av
    return symbol


def parse_av_daily(data: dict[str, Any], today_iso: str | None = None) -> dict[str, float]:
    """Tagesschlusskurse {YYYY-MM-DD: Kurs} aus TIME_SERIES_DAILY; der heutige Tag wird verworfen (kann ein Zwischenstand sein)."""
    _av_check(data)
    series = data.get("Time Series (Daily)")
    if not series:
        raise ProviderError("keine Kursreihe in der Antwort")
    out = {day: round(float(v["4. close"]), 4) for day, v in series.items() if v.get("4. close") not in (None, "")}
    if today_iso:
        out.pop(today_iso, None)
    return out


def parse_av_search(data: dict[str, Any], currency: str) -> list[str]:
    """Symbole aus SYMBOL_SEARCH, deren Handelswährung `currency` ist (beste Trefferquote zuerst; GBX/Pence zählt nicht als GBP)."""
    _av_check(data)
    rows = [m for m in data.get("bestMatches", []) if (m.get("8. currency") or "").upper() == currency.upper() and m.get("1. symbol")]
    rows.sort(key=lambda m: -float(m.get("9. matchScore") or 0))
    return [m["1. symbol"] for m in rows]


class AlphaVantageProvider:
    """Rückfall, wenn Yahoo nichts liefert. Braucht einen eigenen (kostenlosen) Schlüssel; das Tageskontingent ist klein (25 Abrufe)."""

    def __init__(self, session, api_key: str) -> None:
        self._session = session
        self._key = api_key

    async def _query(self, **params: str) -> dict[str, Any]:
        import aiohttp

        async with self._session.get(
            AV_URL, params={**params, "apikey": self._key}, timeout=aiohttp.ClientTimeout(total=20)
        ) as resp:
            resp.raise_for_status()
            return await resp.json(content_type=None)

    async def _daily(self, symbol: str, today_iso: str) -> dict[str, float] | None:
        try:
            hist = parse_av_daily(await self._query(function="TIME_SERIES_DAILY", symbol=symbol, outputsize="compact"), today_iso)
        except RateLimited:
            raise
        except Exception:  # noqa: BLE001 - Symbol unbrauchbar, nächster Kandidat
            return None
        return hist or None

    async def async_find(
        self, isin: str | None, symbol: str | None, alt_symbol: str | None, currency: str, today_iso: str
    ) -> tuple[str, dict[str, float]] | None:
        """(Symbol, Kurse): gemerktes Alpha-Vantage-Symbol, das umgesetzte Yahoo-Symbol, dann Suche nach der ISIN (Währung wird geprüft)."""
        tried: set[str] = set()
        candidates = [s for s in (alt_symbol, to_av_symbol(symbol)) if s]
        for cand in candidates:
            if cand not in tried:
                tried.add(cand)
                if hist := await self._daily(cand, today_iso):
                    return cand, hist
        if isin:
            try:
                found = parse_av_search(await self._query(function="SYMBOL_SEARCH", keywords=isin), currency)
            except RateLimited:
                raise
            except Exception:  # noqa: BLE001
                found = []
            for cand in found[:3]:
                if cand not in tried:
                    tried.add(cand)
                    if hist := await self._daily(cand, today_iso):
                        return cand, hist
        return None
