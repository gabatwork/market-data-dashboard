"""Download half-hourly GB power prices from Elexon into a CSV.

Run by hand to refresh the committed data. The app never calls this.

    uv run python scripts/fetch_prices.py --start 2025-12-01 --end 2026-11-30
"""

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from typing import Any

API = "https://data.elexon.co.uk/bmrs/api/v1/balancing/pricing/market-index"
PROVIDER = "APXMIDP"  # The other provider, N2EXMIDP, returned only zeros when sampled.
COLUMNS = ["startTime", "settlementDate", "settlementPeriod", "price", "volume"]
PERIODS_PER_DAY = {46, 48, 50}  # 46 and 50 are the clock-change days.


def fetch(start: date, end: date) -> list[dict[str, Any]]:
    """Return every half-hour for the settlement dates from start to end, inclusive."""
    query = urllib.parse.urlencode(
        {
            "from": start.isoformat(),
            "to": end.isoformat(),
            # Supplying periods makes the API filter by settlement date rather than UTC time.
            "settlementPeriodFrom": 1,
            "settlementPeriodTo": 50,
            "dataProviders": PROVIDER,
            "format": "json",
        }
    )
    with urllib.request.urlopen(f"{API}?{query}", timeout=60) as response:  # noqa: S310
        rows: list[dict[str, Any]] = json.load(response)["data"]
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/gb_power_prices.csv"))
    args = parser.parse_args()

    rows: dict[str, dict[str, Any]] = {}
    day = args.start
    while day <= args.end:
        last = min(day + timedelta(days=5), args.end)  # The API limits the range per request.
        rows.update({row["startTime"]: row for row in fetch(day, last)})
        day = last + timedelta(days=1)
        time.sleep(0.3)

    counts: dict[str, int] = {}
    for row in rows.values():
        counts[row["settlementDate"]] = counts.get(row["settlementDate"], 0) + 1
    days = (args.end - args.start).days + 1
    if len(counts) != days or not set(counts.values()) <= PERIODS_PER_DAY:
        raise SystemExit(f"Incomplete download: {len(counts)} of {days} days. Nothing written.")

    with args.output.open("w", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows[key] for key in sorted(rows))
    print(f"Wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
