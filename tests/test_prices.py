from pathlib import Path

import pandas as pd
import pytest

from market_data_dashboard.prices import (
    DEFAULT_DATA_PATH,
    PriceDataError,
    data_path,
    load_prices,
)

HEADER = "startTime,settlementDate,settlementPeriod,price,volume"
GOOD = "2026-01-01T00:00:00Z,2026-01-01,1,50.5,100"
COMMITTED = Path(__file__).parent.parent / DEFAULT_DATA_PATH


def write(tmp_path: Path, *lines: str) -> Path:
    path = tmp_path / "prices.csv"
    path.write_text("\n".join(lines) + "\n")
    return path


def test_loads_typed_rows_oldest_first(tmp_path: Path) -> None:
    later = "2026-01-01T00:30:00Z,2026-01-01,2,-3.25,200"
    prices = load_prices(write(tmp_path, HEADER, later, GOOD))

    assert prices["price"].tolist() == [50.5, -3.25]
    assert prices["volume"].tolist() == [100, 200]
    assert prices["settlement_period"].tolist() == [1, 2]
    assert prices["start_time"].iloc[0] == pd.Timestamp("2026-01-01T00:00Z")


def test_half_hour_without_trades_has_no_price(tmp_path: Path) -> None:
    prices = load_prices(write(tmp_path, HEADER, "2026-01-01T00:00:00Z,2026-01-01,1,0.0,0.0"))

    assert prices["price"].isna().all()
    assert prices["volume"].tolist() == [0]


def test_zero_price_with_volume_is_kept(tmp_path: Path) -> None:
    prices = load_prices(write(tmp_path, HEADER, "2026-01-01T00:00:00Z,2026-01-01,1,0.0,10"))

    assert prices["price"].tolist() == [0]


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("nonsense,2026-01-01,2,1,1", "line 3, startTime: invalid value: 'nonsense'"),
        ("2026-01-01T00:30:00Z,01/01/2026,2,1,1", "line 3, settlementDate: invalid value"),
        ("2026-01-01T00:30:00Z,2026-01-01,2,abc,1", "line 3, price: invalid value: 'abc'"),
        ("2026-01-01T00:30:00Z,2026-01-01,2,,1", "line 3, price: invalid value: ''"),
        ("2026-01-01T00:30:00Z,2026-01-01,2,inf,1", "line 3, price: invalid value: 'inf'"),
        ("2026-01-01T00:30:00Z,2026-01-01,2,1,-1", "line 3, volume: must not be negative"),
        ("2026-01-01T00:30:00Z,2026-01-01,51,1,1", "settlementPeriod: must be 1 to 50"),
        ("2026-01-01T00:30:00Z,2026-01-01,1.5,1,1", "settlementPeriod: must be 1 to 50"),
        (GOOD, "line 3, startTime: duplicate time"),
    ],
)
def test_bad_row_is_rejected_with_its_location(tmp_path: Path, row: str, message: str) -> None:
    with pytest.raises(PriceDataError) as error:
        load_prices(write(tmp_path, HEADER, GOOD, row))
    assert message in str(error.value)


def test_missing_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(PriceDataError, match="file not found"):
        load_prices(tmp_path / "absent.csv")


def test_missing_column_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(PriceDataError, match="missing columns: volume"):
        load_prices(write(tmp_path, "startTime,settlementDate,settlementPeriod,price", "a,b,c,d"))


def test_empty_file_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "prices.csv"
    path.touch()
    with pytest.raises(PriceDataError, match="cannot read CSV"):
        load_prices(path)


def test_header_without_rows_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(PriceDataError, match="no data rows"):
        load_prices(write(tmp_path, HEADER))


def test_data_path_can_be_overridden(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATA_PATH", raising=False)
    assert data_path() == DEFAULT_DATA_PATH
    monkeypatch.setenv("DATA_PATH", "/elsewhere/prices.csv")
    assert data_path() == Path("/elsewhere/prices.csv")


def test_committed_data_is_complete() -> None:
    prices = load_prices(COMMITTED)

    half_hours = pd.date_range("2025-12-01", "2026-11-30 23:30", freq="30min", tz="UTC")
    assert prices["start_time"].tolist() == half_hours.tolist()
    assert prices["price"].isna().sum() == 12

    # Settlement days follow London time, so clock changes give 46 and 50 half-hours.
    london_day = prices["start_time"].dt.tz_convert("Europe/London").dt.strftime("%Y-%m-%d")
    assert london_day.tolist() == prices["settlement_date"].dt.strftime("%Y-%m-%d").tolist()
    per_day = prices.groupby("settlement_date").size()
    assert sorted(per_day[per_day != 48]) == [46, 50]
