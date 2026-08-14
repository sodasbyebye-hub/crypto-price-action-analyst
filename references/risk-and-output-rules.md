# Trade-plan and output rules

## Contents

- Allowed stances
- Level construction
- Required response
- Prohibited claims

## Allowed stances

- `LONG_BIAS`: bullish evidence is aligned and a defined bullish trigger has occurred.
- `SHORT_BIAS`: bearish evidence is aligned and a defined bearish trigger has occurred.
- `WAIT_FOR_LONG`: bullish thesis exists but needs acceptance/reclaim/retest confirmation.
- `WAIT_FOR_SHORT`: bearish thesis exists but needs rejection/breakdown/retest confirmation.
- `NO_TRADE`: insufficient edge, degraded data, mid-range price, or poor reward-to-risk.

Bias is not an instruction to place a market order.

## Level construction

Prioritize levels in this order:

1. confirmed swing high/low and range boundary;
2. equal highs/lows or prior day/session extremes when available;
3. opposing structure and high-volume acceptance zones;
4. screenshot-sourced liquidation bands;
5. ATR extensions when no stronger structural target exists.

For longs, invalidation belongs below the structure whose hold defines the thesis. For shorts, it belongs above it. Add a small volatility buffer only when justified by ATR; do not choose a fixed arbitrary percentage.

Provide TP1/TP2/TP3 only when distinct, meaningful levels exist. Label an ATR-only or screenshot heatmap target. Calculate reward-to-risk from an explicit planned entry and invalidation; do not calculate it from the current price when the setup requires a later trigger.

Prefer TP1 near or beyond 1R. If the nearest credible target is below 1R, say the setup is unattractive and use a wait/no-trade stance.

## Required response

Include:

1. symbol, timeframe, API timestamp, stance, and confidence;
2. one market-state paragraph combining the decisive evidence;
3. bullish evidence and bearish evidence, compactly;
4. exact conditional trigger, invalidation, and available targets;
5. what cancels the plan;
6. missing/stale data and source limitations;
7. a brief statement that this is research support, not guaranteed or personalized financial advice.

Avoid a long indicator-by-indicator dump. Prefer: “Price fell while aggregated OI rose and Binance futures CVD was negative, but spot CVD held flat; this suggests derivative-led selling without broad spot confirmation.”

## Prohibited claims

- guaranteed profit, certainty, or “price will reach” a target;
- a recommendation based on the user's undisclosed finances or risk tolerance;
- claiming full-market or CoinGlass data when only venue data was used;
- presenting an unfinished candle as a confirmed close;
- calling support/resistance a liquidation level without liquidation data;
- interpreting a single order-book wall as reliable direction;
- executing, preparing, or implying an exchange order.
