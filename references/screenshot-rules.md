# Screenshot analysis rules

## Contents

- Extraction checklist
- Source treatment
- Combining screenshots with live data

## Extraction checklist

Inspect each image before analysis and extract only visible information:

- platform/source;
- symbol and market type (spot, perpetual, dated future);
- timeframe;
- visible timestamp and timezone;
- current/last visible price;
- chart scale, including log/linear when visible;
- swing structure and annotated levels;
- indicator names, units, and values;
- heatmap legend/intensity and conspicuous bands;
- cropped or obscured information.

Say `unknown` rather than guessing unreadable text. Do not infer exact prices from an unlabeled visual band.

## Source treatment

Label image evidence as `screenshot`. A CoinGlass heatmap can support potential liquidation-liquidity zones, but it does not prove that price must visit them. Distinguish:

- past liquidation bars: already occurred forced closing;
- heatmap bands: modeled potential liquidation concentrations;
- ordinary volume profile or order-book depth: not liquidation data.

Never transform TradingView support/resistance, volume profile, or generic colored bands into a CoinGlass liquidation claim.

## Combining screenshots with live data

1. Compare screenshot timestamp/price with the API snapshot.
2. If reasonably contemporaneous, use the screenshot as an additional module and name its source.
3. If materially stale or the price has moved through the shown level, separate historical screenshot interpretation from the current plan.
4. Let live price define current distance, triggers, and invalidation. Let the screenshot contribute only information unavailable through free APIs, such as a CoinGlass heatmap.
5. Reduce confidence if the image omits symbol, timeframe, legend, or timestamp.
