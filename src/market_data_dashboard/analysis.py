"""Calculations on the half-hourly prices returned by ``load_prices``."""

from dataclasses import dataclass
from datetime import date

import pandas as pd


@dataclass(frozen=True)
class PricePoint:
    """The price in one half-hour."""

    price: float
    start_time: pd.Timestamp


@dataclass(frozen=True)
class Summary:
    """Headline figures for a set of half-hours with at least one trade."""

    average_price: float
    highest: PricePoint
    lowest: PricePoint
    total_volume: float
    negative_half_hours: int


def select_days(prices: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    """Return the half-hours in the settlement days from start to end, inclusive."""
    return prices[prices["settlement_date"].between(pd.Timestamp(start), pd.Timestamp(end))]


def daily_candles(prices: pd.DataFrame) -> pd.DataFrame:
    """Return open, high, low, close and volume for each settlement day.

    Half-hours without trades have no price, so they are skipped. A day without any trades has
    missing prices and zero volume.
    """
    return prices.groupby("settlement_date").agg(
        open=("price", "first"),
        high=("price", "max"),
        low=("price", "min"),
        close=("price", "last"),
        volume=("volume", "sum"),
    )


def price_grid(prices: pd.DataFrame) -> pd.DataFrame:
    """Return prices with one row per settlement day and one column per London time of day.

    Columns are hours from 0 to 23.5, so the same time lines up across clock changes. When clocks
    go forward, 01:00 and 01:30 do not exist and are missing. When clocks go back they happen
    twice, and the two prices are averaged. Half-hours without trades are missing.
    """
    london = prices["start_time"].dt.tz_convert("Europe/London")
    hour = (london.dt.hour + london.dt.minute / 60).rename("hour")
    grid = prices.groupby(["settlement_date", hour])["price"].mean().unstack("hour")
    return grid.reindex(columns=[half_hour / 2 for half_hour in range(48)])


def summarise(prices: pd.DataFrame) -> Summary | None:
    """Return the headline figures, or None if nothing traded."""
    traded = prices[prices["price"].notna() & (prices["volume"] > 0)]
    if traded.empty:
        return None
    total_volume = float(traded["volume"].sum())
    return Summary(
        average_price=float((traded["price"] * traded["volume"]).sum()) / total_volume,
        highest=_point(traded, int(traded["price"].to_numpy().argmax())),
        lowest=_point(traded, int(traded["price"].to_numpy().argmin())),
        total_volume=total_volume,
        negative_half_hours=int((traded["price"] < 0).sum()),
    )


def _point(prices: pd.DataFrame, row: int) -> PricePoint:
    return PricePoint(float(prices["price"].iloc[row]), prices["start_time"].iloc[row])
