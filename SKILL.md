---
name: crypto-price-action-analyst
description: Analyze live BTC or ETH 1H/4H price action using free public Binance, Bybit, and OKX market data, or combine live data with user-provided TradingView/CoinGlass screenshots. Use for current crypto market structure, derivatives positioning, spot confirmation, order flow, liquidity, directional bias, conditional long/short plans, invalidation levels, and target suggestions. Never use for automated order execution.
---

# Crypto Price Action Analyst

Analyze BTC/ETH with observable free data, derived metrics, and explicit uncertainty. Produce a conditional trade plan rather than an unconditional prediction.

## Workflow

1. Confirm the symbol and primary timeframe from the request or screenshot. Support `BTCUSDT` and `ETHUSDT`; use `1h` or `4h`. If one is omitted, infer it only when the screenshot clearly shows it; otherwise ask one concise question.
2. For a current-market request, run:

   ```powershell
   python scripts/analyze_market.py --symbol BTCUSDT --timeframe 1h --pretty
   ```

   Set the working directory to this skill folder, or use the absolute script path. Use `--output <path>` only when the user asks to preserve the snapshot.
3. Inspect `data_quality` before interpreting the result. Never silently replace unavailable metrics. If fewer than two exchanges respond, describe the view as single-exchange or degraded.
4. Read [analysis-rules.md](references/analysis-rules.md) before forming the conclusion. Read [data-sources.md](references/data-sources.md) when a source fails, fields need interpretation, or the user asks about coverage. Read [screenshot-rules.md](references/screenshot-rules.md) whenever images are provided. Read [risk-and-output-rules.md](references/risk-and-output-rules.md) before presenting levels or trade suggestions.
5. Compare seven modules: `market_structure`, `derivatives`, `order_flow`, `liquidity`, `spot_confirmation`, `macro_context`, and `conclusion_inputs`. Do not narrate every field.
6. Synthesize one of: `LONG_BIAS`, `SHORT_BIAS`, `WAIT_FOR_LONG`, `WAIT_FOR_SHORT`, or `NO_TRADE`. Override the script's mechanical `model_stance` when price structure, data quality, screenshot timing, or conflicting evidence warrants it; state why.
7. Give trigger, invalidation, TP1/TP2/TP3, approximate reward-to-risk when an entry can be defined, and conditions that cancel the setup. If no defensible trigger/invalidation pair exists, output `NO_TRADE` or a wait state without fabricated prices.

## Evidence labels

Preserve these distinctions in the answer:

- `observed`: returned directly by a named exchange API or visibly present in a screenshot.
- `derived`: calculated from observed data, such as CVD, OI-weighted funding, basis, ATR, or order-book imbalance.
- `inferred`: a market interpretation, not a measured fact.
- `screenshot`: extracted from a user image; include the image's apparent timestamp and timeframe when visible.

Never call derived price liquidity levels a CoinGlass liquidation heatmap. Never claim that OI identifies which side opened without confirming order flow.

## Data behavior

- Treat the current unfinished candle as provisional. The script bases structure on closed candles and reports the snapshot time in UTC.
- Treat Binance kline taker-buy fields as the V1 source for historical spot/futures CVD. Report this as Binance-derived CVD, not full-market CVD.
- Aggregate OI across the exchanges that returned compatible data and use USD notionals. Report coverage by exchange.
- Compute funding with USD OI weights where possible. Funding intervals can vary; do not compare raw rates as if every contract always settles on the same schedule.
- Use order-book imbalance and large walls only as low-weight, short-lived evidence because orders can be canceled.
- A one-shot run cannot reconstruct missed liquidation events or persistent walls. Only discuss historical liquidations when the user supplies a screenshot or a separately maintained cache.

## Failure handling

- If one exchange is unavailable, continue with the remaining sources and lower confidence.
- If Binance is unavailable, label historical CVD and spot/futures volume confirmation missing; do not synthesize them from candles lacking aggressor-side fields.
- If live APIs are inaccessible but a current screenshot exists, perform screenshot-only analysis and say that it was not live-verified.
- If the screenshot and API snapshot differ materially in time or price, analyze them separately and privilege current API data for the current plan.
- Never request exchange credentials. This skill uses public read-only endpoints and never places trades.

## Output requirements

Lead with symbol, timeframe, data timestamp, stance, and calibrated confidence. Then provide a compact combined narrative, trade plan, invalidation/cancellation conditions, and data limitations. Attribute important facts to their source and distinguish fact from inference. State that the result is research support rather than guaranteed or personalized financial advice.
