# The exchange rate data

**Source: ECB statistics.** Why this source, and its reuse terms:
[ADR 0001](adr/0001-ecb-rates-instead-of-yahoo-vod.md).

- Page: <https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html>
- Download: <https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip>, which contains
  `eurofxref-hist.csv`

## Meaning

Each value is how much of that currency **one euro** buys. `USD = 1.082` means €1 = $1.082, so a
rising line means a stronger euro and a weaker dollar.

The ECB publishes these rates "for information purposes only" and strongly discourages using them
for transactions. The page should say so.

## File format

Observed in the file downloaded on 12 December 2026:

- Wide layout: a `Date` column (`YYYY-MM-DD`), then one column per currency.
- **Newest row first**, from 2026-12-11 back to 1999-01-04, with 7,156 data rows.
- **Every line ends with a comma**, which creates an empty, unnamed last column. It is not a
  currency.
- **Missing values are the text `N/A`.** USD, GBP, JPY and CHF have none.
- Gaps have meaning. Some currencies joined the euro and stop (EEK, LTL, HRK), some start later
  (CNY, INR), and RUB stops when the ECB suspended it in March 2022. Leave these as gaps: filling
  them would invent prices.

## Rules

- Commit the file byte for byte as downloaded. Sort and clean it in memory.
- Label calculated figures, such as percentage change, as our own calculation.
- Refresh by replacing the whole file with a new download, then update the observations above.
