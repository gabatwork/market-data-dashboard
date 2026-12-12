from collections.abc import Sequence
from datetime import date

import pandas as pd
import pytest

from market_data_dashboard.analysis import daily_candles, price_grid, select_days, summarise

NO_TRADE = float("nan")


def day(settlement_date: str, values: Sequence[tuple[float, float]]) -> pd.DataFrame:
    """Build one settlement day from (price, volume) pairs, starting at midnight London time."""
    midnight = pd.Timestamp(settlement_date, tz="Europe/London").tz_convert("UTC")
    return pd.DataFrame(
        {
            "start_time": pd.date_range(midnight, periods=len(values), freq="30min"),
            "settlement_date": pd.Timestamp(settlement_date),
            "settlement_period": range(1, len(values) + 1),
            "price": [price for price, _ in values],
            "volume": [volume for _, volume in values],
        }
    )


def test_candle_uses_first_highest_lowest_and_last_price() -> None:
    candle = daily_candles(day("2026-01-01", [(50, 10), (80, 20), (-5, 30), (60, 40)])).iloc[0]

    assert candle.to_dict() == {"open": 50, "high": 80, "low": -5, "close": 60, "volume": 100}


def test_candle_ignores_half_hours_without_trades() -> None:
    values = [(NO_TRADE, 0), (50, 10), (40, 10), (NO_TRADE, 0)]
    candle = daily_candles(day("2026-01-01", values)).iloc[0]

    assert candle.to_dict() == {"open": 50, "high": 50, "low": 40, "close": 40, "volume": 20}


def test_day_without_trades_has_no_candle_prices() -> None:
    candle = daily_candles(day("2026-01-01", [(NO_TRADE, 0)] * 48)).iloc[0]

    assert candle[["open", "high", "low", "close"]].isna().all()
    assert candle["volume"] == 0


@pytest.mark.parametrize(
    ("settlement_date", "half_hours"),
    [("2026-03-29", 46), ("2026-06-01", 48), ("2026-10-25", 50)],
)
def test_summer_and_clock_change_days_make_one_candle(
    settlement_date: str, half_hours: int
) -> None:
    prices = day(settlement_date, [(float(n), 1) for n in range(half_hours)])
    candles = daily_candles(prices)

    assert candles.index.tolist() == [pd.Timestamp(settlement_date)]
    assert candles.iloc[0]["close"] == half_hours - 1
    assert candles.iloc[0]["volume"] == half_hours


HOURS = [half_hour / 2 for half_hour in range(48)]


def test_price_grid_has_a_row_per_day_and_a_column_per_time_of_day() -> None:
    days = ["2026-06-01", "2026-06-02"]
    prices = pd.concat([day(name, [(float(n), 1) for n in range(48)]) for name in days])
    grid = price_grid(prices)

    assert grid.index.tolist() == [pd.Timestamp(name) for name in days]
    assert [float(hour) for hour in grid.columns] == HOURS
    assert grid.iloc[1][17.5] == 35


def test_price_grid_leaves_the_skipped_hour_missing_when_clocks_go_forward() -> None:
    row = price_grid(day("2026-03-29", [(float(n), 1) for n in range(46)])).iloc[0]

    assert row[row.isna()].index.tolist() == [1, 1.5]
    assert row[0.5] == 1
    assert row[2] == 2
    assert row[23.5] == 45


def test_price_grid_averages_the_repeated_hour_when_clocks_go_back() -> None:
    row = price_grid(day("2026-10-25", [(float(n), 1) for n in range(50)])).iloc[0]

    assert row.notna().all()
    assert row[1] == (2 + 4) / 2
    assert row[1.5] == (3 + 5) / 2
    assert row[2] == 6
    assert row[23.5] == 49


def test_price_grid_keeps_half_hours_and_days_without_trades_missing() -> None:
    untraded = day("2026-06-01", [(NO_TRADE, 0)] * 48)
    partly = day("2026-06-02", [(NO_TRADE, 0)] + [(7, 1)] * 47)
    grid = price_grid(pd.concat([untraded, partly]))

    assert len(grid) == 2
    assert grid.iloc[0].isna().all()
    assert grid.iloc[1].isna().tolist() == [True] + [False] * 47


def test_select_days_includes_both_ends() -> None:
    days = ["2026-06-01", "2026-06-02", "2026-06-03", "2026-06-04"]
    prices = pd.concat([day(name, [(1, 1)] * 48) for name in days])
    selected = select_days(prices, date(2026, 6, 2), date(2026, 6, 3))

    assert len(selected) == 96
    assert selected["settlement_date"].unique().tolist() == [pd.Timestamp(d) for d in days[1:3]]


def test_summary_weights_the_average_by_volume() -> None:
    summary = summarise(day("2026-01-01", [(100, 1), (-20, 3), (NO_TRADE, 0)]))

    assert summary is not None
    assert summary.average_price == pytest.approx((100 * 1 - 20 * 3) / 4)
    assert summary.highest.price == 100
    assert summary.highest.start_time == pd.Timestamp("2026-01-01T00:00Z")
    assert summary.lowest.price == -20
    assert summary.lowest.start_time == pd.Timestamp("2026-01-01T00:30Z")
    assert summary.total_volume == 4
    assert summary.negative_half_hours == 1


def test_no_summary_when_nothing_traded() -> None:
    assert summarise(day("2026-01-01", [(NO_TRADE, 0)] * 48)) is None
