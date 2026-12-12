---
status: superseded by ADR-0004
---

# Use ECB exchange rates, not Vodafone prices from Yahoo

The app needs a real daily price series, committed as a CSV to a public repository. Vodafone
(VOD.L) from Yahoo Finance was the obvious candidate, but Yahoo does not allow its data to be
redistributed. We use the ECB's euro foreign exchange reference rates, which are real prices and
may be reused if the source is quoted and the data is left unmodified.

## Source terms

Checked on 12 December 2026. This is our reading, not legal advice.

- [Yahoo Finance](https://help.yahoo.com/kb/SLN2310.html): "You must not redistribute information
  displayed on or provided by Yahoo Finance."
- [ECB statistics policy](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html):
  statistics "may be reused free of charge on the condition that the source is quoted (e.g.
  “Source: ECB statistics.”) and that the statistics (including metadata) are not modified."
- [ECB website terms](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html):
  if information is modified, for example by "calculation of growth rates", "this must be stated
  explicitly."

## Considered options

- **VOD.L from Yahoo, including through `yfinance`:** rejected. The library changes how the data
  is fetched, not the terms that apply to it.
- **Fetching prices at runtime:** rejected. The app must read a CSV at startup, and a network
  dependency would make startup and tests unreliable.
- **Brent crude from FRED:** not pursued. Its page carries both a "Public Domain" tag and a
  copyright banner, and we did not resolve the conflict.
- **A synthetic Vodafone-like series:** rejected for the main chart, because real data is more
  convincing. The optional volatility surface is synthetic, and labelled so, because we expected
  free options data to be hard to find.

## Consequences

- The committed CSV stays exactly as downloaded. Cleaning happens in memory.
- The page credits the ECB and labels any calculated figure as our own calculation.
- There is one rate per currency per working day, so no open/high/low or volume. Candlestick
  charts are not possible.
