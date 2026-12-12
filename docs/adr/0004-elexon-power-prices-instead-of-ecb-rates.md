# Use Elexon electricity prices instead of ECB exchange rates

Supersedes [ADR 0001](0001-ecb-rates-instead-of-yahoo-vod.md). ECB rates have one value per day and
no volume, so they cannot support candlesticks or volume bars. Elexon's Market Index Data gives a
price and a traded volume for every half-hour of the British wholesale electricity market, under a
licence that allows redistribution. One real dataset now feeds the price line, the candlesticks, the
volume bars and the surface (date by time of day by price), so nothing on the page is synthetic.

## Licence

Checked on 12 December 2026. This is our reading, not legal advice.

The [BMRS open data licence](https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/copyright-licence-bmrs-data/)
grants "a worldwide, royalty-free, perpetual, non-exclusive licence", covers adapting the data, and
allows use "including commercially". It requires this statement, with a link to the licence where
possible:

> Contains BMRS data © Elexon Limited copyright and database right 2026

**Remaining uncertainty:** the licence excludes third-party rights that Elexon cannot license, and
the prices reach Elexon from a power exchange. We accept this because Elexon publishes them as open
data.

## Considered options

- **Stay with ECB rates:** clear licence, but line charts only.
- **[Binance's official archive](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf):**
  ready-made candles, but non-commercial only, with a narrow list of permitted uses and a ban on
  hosting the data.
- **"CC0" stock datasets on Kaggle:** rejected. At least one is built from Yahoo data, and an
  uploader cannot waive Yahoo's terms. ADR 0001 covers Yahoo itself.

## Consequences

- Candlesticks are our calculation from half-hourly average prices, not from individual trades. The
  page must say so.
- Prices can be negative, so logarithmic axes and percentage changes do not work reliably.
- Daily candles mostly show the swing within a day. The page needs a sentence explaining that.
