# The electricity price data

**Contains BMRS data © Elexon Limited copyright and database right 2026**, used under the
[BMRS open data licence](https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/copyright-licence-bmrs-data/).
Show this statement and link on the page and in the README. Why this source:
[ADR 0004](adr/0004-elexon-power-prices-instead-of-ecb-rates.md).

## Meaning

`data/gb_power_prices.csv` holds Elexon's Market Index Data: the short-term wholesale price of
electricity in Great Britain. Each row is one half-hour, called a **settlement period**.

| Column | Meaning |
|---|---|
| `startTime` | Start of the half-hour, in UTC |
| `settlementDate` | Trading day, in **London time** |
| `settlementPeriod` | Position of the half-hour in that day, from 1 |
| `price` | Price in £/MWh |
| `volume` | Energy traded, in MWh |

## Things that catch people out

- **Price 0 with volume 0 means nobody traded.** It is not a price of £0. The loader makes the price
  missing; leave it missing, because a filled value would be invented. There are 12 of these.
- **Negative prices are real.** They happen when supply exceeds demand. A zero price with volume is
  real too.
- **Days do not always have 48 periods.** Clock changes give 46 (29 March 2026) and 50
  (25 October 2026).
- **Line up times of day by London time, not `settlementPeriod`.** Period 10 is 04:30 on most days,
  but 05:30 or 03:30 on clock-change days. The surface leaves the skipped hour empty and averages the
  repeated one.
- **Group days by `settlementDate`.** During British Summer Time, grouping by the UTC date puts two
  half-hours in the wrong day.
- **Only one provider is included.** Elexon lists two, but `N2EXMIDP` returned only zeros when
  sampled, so the download uses `APXMIDP`.

## Refreshing

```
uv run python scripts/fetch_prices.py --start 2025-12-01 --end 2026-11-30
```

The committed file covers those dates: 17,520 rows. The script writes nothing if any day is
incomplete. After changing the range, update `test_committed_data_is_complete` and the figures on
this page. The app itself only reads the CSV, from `DATA_PATH` if that is set.
