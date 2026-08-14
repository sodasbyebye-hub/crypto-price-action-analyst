#!/usr/bin/env python3
"""Fetch free public crypto data and produce a normalized analysis snapshot."""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import math
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable


USER_AGENT = "crypto-price-action-analyst/1.0"
TIMEOUT_SECONDS = 12


def utc_iso(timestamp_ms: int | float | None = None) -> str:
    stamp = (timestamp_ms / 1000) if timestamp_ms is not None else time.time()
    return dt.datetime.fromtimestamp(stamp, tz=dt.timezone.utc).isoformat().replace("+00:00", "Z")


def get_json(base: str, path: str, params: dict[str, Any]) -> Any:
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    url = f"{base}{path}" + (f"?{query}" if query else "")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(0.35)
    raise RuntimeError(f"request failed after retry: {last_error}")


def f(value: Any, default: float | None = None) -> float | None:
    try:
        number = float(value)
        return number if math.isfinite(number) else default
    except (TypeError, ValueError):
        return default


def pct_change(new: float | None, old: float | None) -> float | None:
    if new is None or old is None or old == 0:
        return None
    return (new / old - 1.0) * 100.0


def r(value: float | None, digits: int = 6) -> float | None:
    return round(value, digits) if value is not None and math.isfinite(value) else None


def weighted_average(items: list[tuple[float, float]]) -> float | None:
    usable = [(value, weight) for value, weight in items if weight > 0 and math.isfinite(value) and math.isfinite(weight)]
    total = sum(weight for _, weight in usable)
    return sum(value * weight for value, weight in usable) / total if total else None


def closed_candles(candles: list[dict[str, float]], interval_ms: int) -> list[dict[str, float]]:
    now_ms = int(time.time() * 1000)
    return [bar for bar in candles if int(bar["time"]) + interval_ms <= now_ms]


def parse_binance_klines(rows: list[list[Any]]) -> list[dict[str, float]]:
    result = []
    for row in rows:
        quote = f(row[7], 0.0) or 0.0
        taker_buy_quote = f(row[10], 0.0) or 0.0
        result.append({
            "time": int(row[0]), "open": f(row[1], 0.0) or 0.0, "high": f(row[2], 0.0) or 0.0,
            "low": f(row[3], 0.0) or 0.0, "close": f(row[4], 0.0) or 0.0,
            "base_volume": f(row[5], 0.0) or 0.0, "quote_volume": quote,
            "taker_buy_quote": taker_buy_quote, "taker_sell_quote": max(quote - taker_buy_quote, 0.0),
        })
    return result


def parse_bybit_klines(rows: list[list[Any]]) -> list[dict[str, float]]:
    result = [{
        "time": int(row[0]), "open": f(row[1], 0.0) or 0.0, "high": f(row[2], 0.0) or 0.0,
        "low": f(row[3], 0.0) or 0.0, "close": f(row[4], 0.0) or 0.0,
        "base_volume": f(row[5], 0.0) or 0.0, "quote_volume": f(row[6], 0.0) or 0.0,
    } for row in rows]
    return sorted(result, key=lambda item: item["time"])


def parse_okx_klines(rows: list[list[Any]]) -> list[dict[str, float]]:
    result = [{
        "time": int(row[0]), "open": f(row[1], 0.0) or 0.0, "high": f(row[2], 0.0) or 0.0,
        "low": f(row[3], 0.0) or 0.0, "close": f(row[4], 0.0) or 0.0,
        "base_volume": f(row[5], 0.0) or 0.0,
        "quote_volume": f(row[7], f(row[6], 0.0)) or 0.0,
    } for row in rows]
    return sorted(result, key=lambda item: item["time"])


def binance_bundle(symbol: str, interval: str, interval_ms: int, limit: int) -> dict[str, Any]:
    futures_base = "https://fapi.binance.com"
    spot_base = "https://api.binance.com"
    futures = parse_binance_klines(get_json(futures_base, "/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit}))
    context_interval = "4h" if interval == "1h" else "1d"
    context_interval_ms = 14_400_000 if interval == "1h" else 86_400_000
    context = parse_binance_klines(get_json(futures_base, "/fapi/v1/klines", {"symbol": symbol, "interval": context_interval, "limit": limit}))
    spot = parse_binance_klines(get_json(spot_base, "/api/v3/klines", {"symbol": symbol, "interval": interval, "limit": limit}))
    period = "1h" if interval == "1h" else "4h"
    oi_rows = get_json(futures_base, "/futures/data/openInterestHist", {"symbol": symbol, "period": period, "limit": min(limit, 500)})
    funding_rows = get_json(futures_base, "/fapi/v1/fundingRate", {"symbol": symbol, "limit": 20})
    depth = get_json(futures_base, "/fapi/v1/depth", {"symbol": symbol, "limit": 500})
    return {
        "exchange": "binance", "futures": futures, "spot": spot,
        "oi": [{"time": int(x["timestamp"]), "usd": f(x.get("sumOpenInterestValue"))} for x in oi_rows],
        "funding": [{"time": int(x["fundingTime"]), "rate": f(x["fundingRate"])} for x in funding_rows],
        "book": {"bids": [[f(x[0]), f(x[1])] for x in depth["bids"]], "asks": [[f(x[0]), f(x[1])] for x in depth["asks"]]},
        "interval_ms": interval_ms, "context": context, "context_interval": context_interval,
        "context_interval_ms": context_interval_ms,
    }


def bybit_bundle(symbol: str, interval: str, interval_ms: int, limit: int) -> dict[str, Any]:
    base = "https://api.bybit.com"
    bybit_interval = "60" if interval == "1h" else "240"
    kline = get_json(base, "/v5/market/kline", {"category": "linear", "symbol": symbol, "interval": bybit_interval, "limit": limit})
    oi = get_json(base, "/v5/market/open-interest", {"category": "linear", "symbol": symbol, "intervalTime": "1h" if interval == "1h" else "4h", "limit": min(limit, 200)})
    funding = get_json(base, "/v5/market/funding/history", {"category": "linear", "symbol": symbol, "limit": 20})
    depth = get_json(base, "/v5/market/orderbook", {"category": "linear", "symbol": symbol, "limit": 500})
    if kline.get("retCode") != 0 or oi.get("retCode") != 0 or funding.get("retCode") != 0 or depth.get("retCode") != 0:
        raise RuntimeError("Bybit returned a non-zero retCode")
    futures = parse_bybit_klines(kline["result"]["list"])
    price_by_time = [(bar["time"], bar["close"]) for bar in futures]
    def nearest_price(ts: int) -> float:
        return min(price_by_time, key=lambda item: abs(item[0] - ts))[1]
    oi_rows = []
    for item in sorted(oi["result"]["list"], key=lambda x: int(x["timestamp"])):
        ts = int(item["timestamp"])
        oi_rows.append({"time": ts, "usd": (f(item["openInterest"], 0.0) or 0.0) * nearest_price(ts)})
    return {
        "exchange": "bybit", "futures": futures, "spot": [], "oi": oi_rows,
        "funding": [{"time": int(x["fundingRateTimestamp"]), "rate": f(x["fundingRate"])} for x in funding["result"]["list"]],
        "book": {"bids": [[f(x[0]), f(x[1])] for x in depth["result"]["b"]], "asks": [[f(x[0]), f(x[1])] for x in depth["result"]["a"]]},
        "interval_ms": interval_ms,
    }


def okx_bundle(symbol: str, interval: str, interval_ms: int, limit: int) -> dict[str, Any]:
    base = "https://www.okx.com"
    coin = symbol.removesuffix("USDT")
    inst_id = f"{coin}-USDT-SWAP"
    kline = get_json(base, "/api/v5/market/candles", {"instId": inst_id, "bar": "1H" if interval == "1h" else "4H", "limit": min(limit, 300)})
    oi = get_json(base, "/api/v5/public/open-interest", {"instType": "SWAP", "instId": inst_id})
    funding = get_json(base, "/api/v5/public/funding-rate-history", {"instId": inst_id, "limit": 20})
    depth = get_json(base, "/api/v5/market/books", {"instId": inst_id, "sz": 400})
    for payload in (kline, oi, funding, depth):
        if payload.get("code") != "0":
            raise RuntimeError(f"OKX error: {payload.get('msg', 'unknown')}")
    oi_item = oi["data"][0]
    oi_usd = f(oi_item.get("oiUsd"))
    if oi_usd is None:
        oi_usd = (f(oi_item.get("oiCcy"), 0.0) or 0.0) * (parse_okx_klines(kline["data"])[-1]["close"])
    book = depth["data"][0]
    return {
        "exchange": "okx", "futures": parse_okx_klines(kline["data"]), "spot": [],
        "oi": [{"time": int(oi_item.get("ts", time.time() * 1000)), "usd": oi_usd}],
        "funding": [{"time": int(x["fundingTime"]), "rate": f(x["fundingRate"])} for x in funding["data"]],
        "book": {"bids": [[f(x[0]), f(x[1])] for x in book["bids"]], "asks": [[f(x[0]), f(x[1])] for x in book["asks"]]},
        "interval_ms": interval_ms,
    }


def atr(candles: list[dict[str, float]], length: int = 14) -> float | None:
    if len(candles) < length + 1:
        return None
    ranges = []
    for previous, current in zip(candles[-length - 1:-1], candles[-length:]):
        ranges.append(max(current["high"] - current["low"], abs(current["high"] - previous["close"]), abs(current["low"] - previous["close"])))
    return statistics.fmean(ranges)


def swing_levels(candles: list[dict[str, float]], window: int = 2) -> tuple[list[float], list[float]]:
    highs, lows = [], []
    for idx in range(window, len(candles) - window):
        group = candles[idx - window:idx + window + 1]
        if candles[idx]["high"] == max(x["high"] for x in group):
            highs.append(candles[idx]["high"])
        if candles[idx]["low"] == min(x["low"] for x in group):
            lows.append(candles[idx]["low"])
    return highs, lows


def structure(candles: list[dict[str, float]], interval_ms: int) -> dict[str, Any]:
    bars = closed_candles(candles, interval_ms)
    if len(bars) < 20:
        return {"status": "insufficient_data"}
    current = candles[-1]
    last = bars[-1]
    lookback = bars[-20:]
    highs, lows = swing_levels(bars[-80:])
    recent_highs, recent_lows = highs[-3:], lows[-3:]
    if len(recent_highs) >= 2 and len(recent_lows) >= 2 and recent_highs[-1] > recent_highs[-2] and recent_lows[-1] > recent_lows[-2]:
        regime = "trend_up"
    elif len(recent_highs) >= 2 and len(recent_lows) >= 2 and recent_highs[-1] < recent_highs[-2] and recent_lows[-1] < recent_lows[-2]:
        regime = "trend_down"
    else:
        regime = "range_or_transition"
    volume_avg = statistics.fmean(x["quote_volume"] for x in bars[-21:-1]) if len(bars) >= 21 else None
    volume_ratio = last["quote_volume"] / volume_avg if volume_avg else None
    return {
        "regime": regime, "current_price": r(current["close"], 4), "last_closed_price": r(last["close"], 4),
        "last_closed_at": utc_iso(last["time"] + interval_ms), "current_candle_is_provisional": True,
        "change_4_bars_pct": r(pct_change(last["close"], bars[-5]["close"]), 3) if len(bars) >= 5 else None,
        "change_20_bars_pct": r(pct_change(last["close"], bars[-20]["close"]), 3),
        "range_20_high": r(max(x["high"] for x in lookback), 4), "range_20_low": r(min(x["low"] for x in lookback), 4),
        "recent_swing_highs": [r(x, 4) for x in recent_highs], "recent_swing_lows": [r(x, 4) for x in recent_lows],
        "atr_14": r(atr(bars), 4), "last_closed_volume_vs_20_avg": r(volume_ratio, 3),
    }


def flow_metrics(candles: list[dict[str, float]], interval_ms: int, bars_count: int = 4) -> dict[str, Any] | None:
    bars = closed_candles(candles, interval_ms)[-bars_count:]
    if not bars or "taker_buy_quote" not in bars[0]:
        return None
    buys = sum(x["taker_buy_quote"] for x in bars)
    sells = sum(x["taker_sell_quote"] for x in bars)
    return {
        "window_bars": len(bars), "taker_buy_usd": r(buys, 2), "taker_sell_usd": r(sells, 2),
        "taker_buy_sell_ratio": r(buys / sells if sells else None, 4), "cvd_usd": r(buys - sells, 2),
        "cvd_share_of_volume_pct": r((buys - sells) / (buys + sells) * 100 if buys + sells else None, 3),
    }


def book_metrics(book: dict[str, Any], mid: float) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for band in (0.0025, 0.005, 0.01):
        bid_usd = sum((price or 0) * (qty or 0) for price, qty in book["bids"] if price and mid * (1 - band) <= price <= mid)
        ask_usd = sum((price or 0) * (qty or 0) for price, qty in book["asks"] if price and mid <= price <= mid * (1 + band))
        result[f"within_{band * 100:g}pct"] = {
            "bid_usd": r(bid_usd, 2), "ask_usd": r(ask_usd, 2),
            "bid_ask_ratio": r(bid_usd / ask_usd if ask_usd else None, 4),
            "imbalance": r((bid_usd - ask_usd) / (bid_usd + ask_usd) if bid_usd + ask_usd else None, 4),
        }
    levels = []
    for side, rows in (("bid", book["bids"]), ("ask", book["asks"])):
        in_band = [(price, qty, (price or 0) * (qty or 0)) for price, qty in rows if price and abs(price / mid - 1) <= 0.01]
        notionals = [x[2] for x in in_band]
        threshold = statistics.quantiles(notionals, n=20)[-1] if len(notionals) >= 20 else (max(notionals) if notionals else 0)
        for price, _, notional in sorted(in_band, key=lambda x: x[2], reverse=True)[:3]:
            if notional >= threshold:
                levels.append({"side": side, "price": r(price, 4), "notional_usd": r(notional, 2), "snapshot_only": True})
    result["largest_levels_within_1pct"] = sorted(levels, key=lambda x: x["notional_usd"], reverse=True)[:5]
    return result


def candidates(primary_structure: dict[str, Any]) -> dict[str, list[float]]:
    price = primary_structure.get("current_price")
    atr_value = primary_structure.get("atr_14")
    highs = sorted(set(x for x in primary_structure.get("recent_swing_highs", []) if x and price and x > price))
    lows = sorted(set((x for x in primary_structure.get("recent_swing_lows", []) if x and price and x < price)), reverse=True)
    long_targets = highs[:2]
    short_targets = lows[:2]
    if price and atr_value:
        used_long = set(long_targets)
        used_short = set(short_targets)
        extension = 1
        while len(long_targets) < 3:
            candidate = round(price + atr_value * extension, 4)
            extension += 1
            if candidate not in used_long:
                long_targets.append(candidate)
                used_long.add(candidate)
        extension = 1
        while len(short_targets) < 3:
            candidate = round(price - atr_value * extension, 4)
            extension += 1
            if candidate not in used_short:
                short_targets.append(candidate)
                used_short.add(candidate)
    return {"long_targets": sorted(long_targets)[:3], "short_targets": sorted(short_targets, reverse=True)[:3]}


def synthesize(snapshot: dict[str, Any]) -> dict[str, Any]:
    structure_data = snapshot["market_structure"]
    price_change = structure_data.get("change_4_bars_pct") or 0.0
    oi_change = snapshot["derivatives"].get("aggregated_oi_change_4bars_pct")
    futures_share = (snapshot["order_flow"].get("binance_futures") or {}).get("cvd_share_of_volume_pct")
    spot_share = (snapshot["order_flow"].get("binance_spot") or {}).get("cvd_share_of_volume_pct")
    funding = snapshot["derivatives"].get("oi_weighted_funding_rate")
    score = 0
    reasons = []
    if structure_data.get("regime") == "trend_up": score += 2; reasons.append("closed-candle swing structure trends up")
    if structure_data.get("regime") == "trend_down": score -= 2; reasons.append("closed-candle swing structure trends down")
    if price_change > 0.5: score += 1
    if price_change < -0.5: score -= 1
    if futures_share is not None and futures_share > 2: score += 1; reasons.append("Binance futures taker CVD is positive")
    if futures_share is not None and futures_share < -2: score -= 1; reasons.append("Binance futures taker CVD is negative")
    if spot_share is not None and spot_share > 1: score += 1; reasons.append("Binance spot CVD confirms buying")
    if spot_share is not None and spot_share < -1: score -= 1; reasons.append("Binance spot CVD confirms selling")
    if price_change > 0 and futures_share and futures_share > 2 and (spot_share is None or spot_share <= 0):
        score -= 1; reasons.append("rise is derivatives-led without spot CVD confirmation")
    if price_change < 0 and futures_share and futures_share < -2 and (spot_share is None or spot_share >= 0):
        score += 1; reasons.append("selloff is derivatives-led while spot CVD is resilient")
    if oi_change is not None and abs(oi_change) > 2:
        reasons.append(f"aggregated OI changed {oi_change:+.2f}% over the sampled window")
    if funding is not None and abs(funding) > 0.0003:
        reasons.append("funding is elevated and adds crowding risk")
    available = len(snapshot["data_quality"]["successful_sources"])
    conflicts = bool(futures_share is not None and spot_share is not None and futures_share * spot_share < 0)
    if available < 2 or conflicts:
        stance = "NO_TRADE" if abs(score) < 4 else ("WAIT_FOR_LONG" if score > 0 else "WAIT_FOR_SHORT")
    elif score >= 4:
        stance = "LONG_BIAS"
    elif score <= -4:
        stance = "SHORT_BIAS"
    elif score >= 2:
        stance = "WAIT_FOR_LONG"
    elif score <= -2:
        stance = "WAIT_FOR_SHORT"
    else:
        stance = "NO_TRADE"
    confidence = min(85, 35 + available * 10 + min(abs(score), 4) * 5 - (15 if conflicts else 0))
    return {"model_stance": stance, "heuristic_score": score, "confidence_pct": confidence, "decisive_inputs": reasons, "requires_human_synthesis": True}


def build_snapshot(symbol: str, interval: str, limit: int) -> dict[str, Any]:
    interval_ms = 3_600_000 if interval == "1h" else 14_400_000
    calls: dict[str, Callable[[], dict[str, Any]]] = {
        "binance": lambda: binance_bundle(symbol, interval, interval_ms, limit),
        "bybit": lambda: bybit_bundle(symbol, interval, interval_ms, limit),
        "okx": lambda: okx_bundle(symbol, interval, interval_ms, limit),
    }
    bundles, errors = {}, {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        pending = {executor.submit(fn): name for name, fn in calls.items()}
        for future in concurrent.futures.as_completed(pending):
            name = pending[future]
            try:
                bundles[name] = future.result()
            except Exception as exc:  # keep partial data by design
                errors[name] = str(exc)
    if not bundles:
        raise RuntimeError(f"All public sources failed: {errors}")
    primary_name = next(name for name in ("binance", "bybit", "okx") if name in bundles)
    primary = bundles[primary_name]
    primary_structure = structure(primary["futures"], interval_ms)
    if primary.get("context"):
        primary_structure["higher_timeframe"] = {
            "timeframe": primary["context_interval"],
            **structure(primary["context"], primary["context_interval_ms"]),
        }
    source_prices, oi_by_source, funding_by_source, books = {}, {}, {}, {}
    for name, bundle in bundles.items():
        price = bundle["futures"][-1]["close"]
        source_prices[name] = r(price, 4)
        oi_rows = [x for x in bundle["oi"] if x.get("usd") is not None]
        current_oi = oi_rows[-1]["usd"] if oi_rows else None
        oi_anchor = oi_rows[-5]["usd"] if len(oi_rows) >= 5 else (oi_rows[0]["usd"] if len(oi_rows) >= 2 else None)
        oi_by_source[name] = {
            "current_usd": r(current_oi, 2), "change_4bars_pct": r(pct_change(current_oi, oi_anchor), 3),
            "history_points": len(oi_rows),
        }
        rates = [x for x in bundle["funding"] if x.get("rate") is not None]
        latest_rate = max(rates, key=lambda x: x["time"])["rate"] if rates else None
        funding_by_source[name] = {"latest_rate": r(latest_rate, 8), "observations": len(rates)}
        books[name] = book_metrics(bundle["book"], price)
    current_oi_values = [x["current_usd"] for x in oi_by_source.values() if x["current_usd"] is not None]
    historical_current = [x for x in oi_by_source.values() if x["change_4bars_pct"] is not None]
    aggregate_change = None
    if historical_current:
        aggregate_change = weighted_average([(x["change_4bars_pct"], x["current_usd"]) for x in historical_current])
    funding_items = []
    for name in bundles:
        rate = funding_by_source[name]["latest_rate"]
        oi_usd = oi_by_source[name]["current_usd"]
        if rate is not None and oi_usd is not None:
            funding_items.append((rate, oi_usd))
    binance = bundles.get("binance")
    futures_flow = flow_metrics(binance["futures"], interval_ms) if binance else None
    spot_flow = flow_metrics(binance["spot"], interval_ms) if binance else None
    spot_futures_ratio = None
    basis_pct = None
    if binance:
        futures_closed = closed_candles(binance["futures"], interval_ms)[-4:]
        spot_closed = closed_candles(binance["spot"], interval_ms)[-4:]
        fv = sum(x["quote_volume"] for x in futures_closed)
        sv = sum(x["quote_volume"] for x in spot_closed)
        spot_futures_ratio = fv / sv if sv else None
        basis_pct = pct_change(binance["futures"][-1]["close"], binance["spot"][-1]["close"])
    freshness = int(max(0, time.time() * 1000 - max(bundle["futures"][-1]["time"] for bundle in bundles.values())) / 1000)
    snapshot = {
        "request": {"symbol": symbol, "timeframe": interval, "mode": "live_public_api", "as_of_utc": utc_iso()},
        "data_quality": {
            "successful_sources": sorted(bundles), "failed_sources": sorted(errors), "errors": errors,
            "primary_price_source": primary_name, "freshness_seconds_from_current_candle_open": freshness,
            "coverage_note": "Venue data only; not CoinGlass or full-market aggregation.",
        },
        "market_structure": primary_structure,
        "derivatives": {
            "price_by_source": source_prices, "oi_by_source": oi_by_source,
            "aggregated_oi_usd": r(sum(current_oi_values), 2) if current_oi_values else None,
            "aggregated_oi_change_4bars_pct": r(aggregate_change, 3), "funding_by_source": funding_by_source,
            "oi_weighted_funding_rate": r(weighted_average(funding_items), 8),
            "oi_weighted_funding_percent": r((weighted_average(funding_items) or 0) * 100, 6) if funding_items else None,
            "binance_perpetual_spot_basis_pct": r(basis_pct, 5),
        },
        "order_flow": {"binance_futures": futures_flow, "binance_spot": spot_flow},
        "liquidity": {"book_snapshots": books, "candidate_levels": candidates(primary_structure), "liquidation_heatmap": None, "historical_liquidations": None},
        "spot_confirmation": {
            "binance_futures_spot_quote_volume_ratio_4bars": r(spot_futures_ratio, 4),
            "spot_cvd_confirms_futures": None if not futures_flow or not spot_flow else (futures_flow["cvd_usd"] * spot_flow["cvd_usd"] > 0),
            "scope": "Binance-derived; not global aggregation",
        },
        "macro_context": {"included": False, "reason": "V1 focuses on 1H/4H price action; add screenshot evidence explicitly when provided."},
    }
    snapshot["conclusion_inputs"] = synthesize(snapshot)
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", required=True, choices=("BTCUSDT", "ETHUSDT"))
    parser.add_argument("--timeframe", required=True, choices=("1h", "4h"))
    parser.add_argument("--limit", type=int, default=120)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    if not 30 <= args.limit <= 300:
        parser.error("--limit must be between 30 and 300")
    try:
        snapshot = build_snapshot(args.symbol, args.timeframe, args.limit)
    except Exception as exc:
        print(json.dumps({"error": str(exc), "as_of_utc": utc_iso()}, ensure_ascii=False), file=sys.stderr)
        return 1
    rendered = json.dumps(snapshot, ensure_ascii=False, indent=2 if args.pretty else None)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
