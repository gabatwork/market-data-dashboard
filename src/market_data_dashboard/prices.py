"""Load and validate the half-hourly GB power price CSV."""

import os
from pathlib import Path

import pandas as pd

DEFAULT_DATA_PATH = Path("data/gb_power_prices.csv")

# CSV column -> name used in the app
COLUMNS = {
    "startTime": "start_time",
    "settlementDate": "settlement_date",
    "settlementPeriod": "settlement_period",
    "price": "price",
    "volume": "volume",
}


class PriceDataError(ValueError):
    """The price CSV is missing or cannot be trusted."""


def data_path() -> Path:
    """Return the CSV location, which DATA_PATH overrides."""
    return Path(os.environ.get("DATA_PATH") or DEFAULT_DATA_PATH)


def load_prices(path: Path) -> pd.DataFrame:
    """Return one row per half-hour, oldest first.

    ``price`` is GBP/MWh and ``volume`` is MWh. Elexon reports a half-hour without trades as
    price 0 and volume 0, so its price becomes missing. A zero price with volume is genuine.
    """
    try:
        raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    except FileNotFoundError as error:
        raise PriceDataError(f"{path}: file not found") from error
    except (OSError, UnicodeDecodeError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        raise PriceDataError(f"{path}: cannot read CSV: {error}") from error

    missing = [column for column in COLUMNS if column not in raw.columns]
    if missing:
        raise PriceDataError(f"{path}: missing columns: {', '.join(missing)}")
    if raw.empty:
        raise PriceDataError(f"{path}: no data rows")

    prices = pd.DataFrame(
        {
            "start_time": pd.to_datetime(
                raw["startTime"], format="%Y-%m-%dT%H:%M:%SZ", utc=True, errors="coerce"
            ),
            "settlement_date": pd.to_datetime(
                raw["settlementDate"], format="%Y-%m-%d", errors="coerce"
            ),
            "settlement_period": pd.to_numeric(raw["settlementPeriod"], errors="coerce"),
            "price": pd.to_numeric(raw["price"], errors="coerce"),
            "volume": pd.to_numeric(raw["volume"], errors="coerce"),
        }
    )

    for source, name in COLUMNS.items():
        bad = prices[name].isna() | prices[name].isin([float("inf"), float("-inf")])
        _reject(path, raw, bad, source, "invalid value")
    period = prices["settlement_period"]
    _reject(path, raw, ~period.isin(range(1, 51)), "settlementPeriod", "must be 1 to 50")
    _reject(path, raw, prices["volume"] < 0, "volume", "must not be negative")
    _reject(path, raw, prices["start_time"].duplicated(), "startTime", "duplicate time")

    prices["settlement_period"] = period.astype("int64")
    no_trades = (prices["price"] == 0) & (prices["volume"] == 0)
    prices["price"] = prices["price"].mask(no_trades)
    return prices.sort_values("start_time", ignore_index=True)


def _reject(path: Path, raw: pd.DataFrame, bad: pd.Series, column: str, reason: str) -> None:
    """Raise an error naming the first bad line, if there is one."""
    if bad.any():
        row = int(bad.to_numpy().argmax())
        value = raw[column].iloc[row]
        # Line 1 is the header.
        raise PriceDataError(f"{path}: line {row + 2}, {column}: {reason}: {value!r}")
