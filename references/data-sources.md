# Free data sources and normalized fields

## Contents

- Source priority
- Metric coverage
- Normalization rules
- Known limitations

## Source priority

Use only public read-only endpoints. No API key is required for the endpoints used by V1.

1. Binance: primary OHLCV and aggressor-side kline fields; spot/futures CVD; futures OI history; funding; basis; futures depth.
2. Bybit: independent linear-perpetual OHLCV, OI history, funding, and depth.
3. OKX: independent swap OHLCV, current OI, funding, and depth.

Endpoint definitions can change. Treat a failed or schema-incompatible response as missing data, record it in `data_quality.errors`, and continue without inventing a replacement.

## Metric coverage

| Metric | Source | Type | Important caveat |
|---|---|---|---|
| Price/OHLCV | Binance, Bybit, OKX | observed | Analysis structure uses Binance if present, then Bybit, then OKX |
| Spot volume | Binance | observed | Not total global spot volume |
| Futures OI | Binance, Bybit, OKX | observed/normalized | Aggregate only USD-compatible notionals |
| Funding | Binance, Bybit, OKX | observed/derived | Weight by current OI; settlement intervals may differ |
| Futures CVD | Binance futures klines | derived | `2 * taker_buy_quote - quote_volume` |
| Spot CVD | Binance spot klines | derived | Same formula; exchange-specific, not global |
| Taker ratio | Binance kline fields | derived | Buy quote volume divided by sell quote volume |
| Basis | Binance perpetual and spot close | derived | Perpetual premium proxy, not dated-futures annualized basis |
| Book imbalance | Exchange snapshots | derived | Ephemeral and spoofable |
| Large walls | Exchange snapshots | derived | One snapshot cannot prove persistence |
| Liquidation history | none in one-shot V1 | missing/screenshot | Never reconstruct a CoinGlass heatmap from price levels |
| ETF flows | none in V1 | missing/screenshot | Use only when supplied by a reliable source or screenshot |
| Coinbase premium | none in V1 | missing | Do not mislabel a simple venue price difference as the official index |

## Normalization rules

- Convert volumes and OI to approximate USDT/USD notionals before cross-exchange aggregation.
- Align OI histories by relative lookback, not by assuming every venue timestamps bars identically.
- Preserve source-level values alongside aggregates.
- Calculate percent changes only when both endpoints are positive and compatible.
- Report funding as decimal and percent. Do not annualize it unless the settlement interval is known.
- Use UTC timestamps in machine output. Convert to the user's timezone only in the narrative, retaining the UTC reference.

## Known limitations

- Free public APIs can be regionally unavailable, rate-limited, delayed, or changed without notice.
- Recent REST snapshots are not a durable real-time history. Persistent CVD, liquidations, and wall behavior require continuous collection.
- Binance taker-side candle fields provide useful confirmation but do not represent the entire market.
- Cross-exchange volume comparisons are approximate because contract units, venue composition, and reporting conventions differ.
- Order-book quantities can be canceled and should never determine direction alone.
