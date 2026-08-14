# Confluence analysis rules

## Contents

- Analysis order
- Market regimes
- Combination rules
- Conflict and confidence rules

## Analysis order

Analyze in this order:

1. Higher-timeframe and primary-timeframe structure.
2. Price change combined with OI change.
3. Futures order flow combined with spot confirmation.
4. Funding, basis, and leverage crowding.
5. Nearby liquidity and only then order-book evidence.
6. Entry trigger, invalidation, and targets.

Do not average contradictory evidence into false certainty. Explain the key conflict and wait when confirmation is absent.

## Market regimes

Classify the current condition as one or more of:

- trend up: higher swing highs and higher swing lows, or price holding above a rising structure.
- trend down: lower swing highs and lower swing lows.
- range: overlapping swings without directional acceptance.
- breakout attempt: price tests or closes beyond a confirmed boundary; require volume/spot confirmation.
- deleveraging: price moves while OI contracts materially.
- leveraged expansion: price and OI expand together.
- crowded: funding is extreme relative to its available recent observations, especially with elevated OI.
- conflicted: spot and futures flow, timeframes, or venues materially disagree.

## Combination rules

### Price and OI

| Price | OI | Base interpretation | Confirmation required |
|---|---|---|---|
| up | up | new leveraged positioning supports rise | positive taker flow and preferably spot CVD |
| up | down | short covering/deleveraging rally | weak spot confirmation increases fade risk |
| down | up | new leveraged positioning supports decline | negative taker flow and spot selling |
| down | down | long closing/liquidation | watch for exhaustion rather than automatically shorting |

OI alone cannot reveal who opened. Phrase these as interpretations conditional on CVD/taker evidence.

### Futures and spot CVD

- Price up + both CVD positive: healthier advance.
- Price up + futures strong + spot flat/negative: derivative-led advance; breakout quality is lower.
- Price down + futures sharply negative + spot resilient: derivative-led selloff; squeeze/rebound risk rises near support.
- CVD negative + price holds: possible sell absorption; require structure confirmation before long.
- CVD positive + price fails to rise: possible buy absorption; require structure confirmation before short.

### Funding and basis

- Positive/rising funding + rising OI + rising price: increasing long crowding; do not treat as automatically bearish.
- Negative funding + high/rising OI + price stabilization: potential short squeeze fuel.
- Expanding perpetual premium with weak spot CVD: lower-quality leveraged move.

### Volume and breakout quality

Prefer a breakout when closed-candle volume expands, spot CVD confirms, and price accepts beyond the level. A wick alone, an unfinished candle, or futures-only volume is insufficient.

### Order book

Use depth imbalance and detected walls as secondary context only. A single large bid is not a long signal. Prefer evidence that a wall persists, trades, or absorbs flow; V1 one-shot snapshots cannot establish persistence.

## Conflict and confidence rules

Start from data coverage, then evidence alignment:

- High confidence requires fresh data, at least two derivatives venues, clear structure, and agreement between price/OI/order flow/spot.
- Medium confidence allows one important conflict or one missing secondary metric.
- Low confidence applies to single-venue data, stale screenshots, missing order flow, unresolved timeframe conflict, or levels too close to produce reasonable reward-to-risk.

Reduce confidence when:

- venue prices or OI changes diverge materially;
- spot and futures CVD disagree;
- 1H points against a strong 4H structure;
- the candle used as proof is unfinished;
- the screenshot is stale or lacks timestamp/timeframe;
- a conclusion depends on order-book walls or inferred liquidation levels.

Use `NO_TRADE` when evidence is balanced, data quality is degraded, price sits mid-range, or no setup offers a defensible invalidation and target. Use `WAIT_FOR_LONG/SHORT` when direction is plausible but the required price trigger has not occurred.
