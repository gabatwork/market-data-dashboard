"""The Dash page."""

from datetime import date, timedelta
from typing import Literal

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html
from flask import Flask

from market_data_dashboard.analysis import (
    PricePoint,
    daily_candles,
    price_grid,
    select_days,
    summarise,
)
from market_data_dashboard.charts import candlestick_figure, half_hourly_figure, surface_figure

type View = Literal["daily", "half-hourly", "surface"]

DEFAULT_DAYS = 90
LICENCE_URL = (
    "https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/"
    "copyright-licence-bmrs-data/"
)
PRICE_AXIS_HINT = (
    "Drag the price axis up to stretch prices or down to shrink them, and double-click it to reset."
)
TOOLBAR: dcc.Graph.Config = {
    "displayModeBar": True,
    "displaylogo": False,
    # Plotly 7 adds a button that uploads the chart to Plotly Cloud unless this is off.
    "showSendToCloud": False,
    "modeBarButtonsToRemove": [
        "autoScale2d",  # Does the same as "Reset axes" here.
        "lasso2d",  # Candles run in date order, so box select covers every useful selection.
    ],
}


def create_app(prices: pd.DataFrame) -> Dash:
    """Build the app around prices that are already loaded. They are only ever read."""
    app = Dash(__name__, title="GB electricity prices")
    first: date = prices["settlement_date"].min().date()
    last: date = prices["settlement_date"].max().date()
    app.layout = _layout(first, last)
    _add_health_endpoints(app.server, prices)

    @app.callback(
        Output("summary", "children"),
        Output("chart", "figure"),
        Output("chart-note", "children"),
        Input("dates", "start_date"),
        Input("dates", "end_date"),
        Input("view", "value"),
    )
    def update(
        start: str, end: str, view: View
    ) -> tuple[list[html.Div], go.Figure, list[html.Span]]:
        # The picker can send a date with or without a time.
        return render(prices, date.fromisoformat(start[:10]), date.fromisoformat(end[:10]), view)

    return app


def _add_health_endpoints(server: Flask, prices: pd.DataFrame) -> None:
    """Add the endpoints Kubernetes polls. Neither does any work, so polling stays cheap."""

    @server.get("/healthz")
    def healthz() -> dict[str, str]:
        """The process is alive. If this stops answering, restart it."""
        return {"status": "ok"}

    @server.get("/readyz")
    def readyz() -> dict[str, str | int]:
        """The prices are loaded, so this copy can receive visitors.

        The server only starts listening once they are, so there is no "not ready" answer: until
        then the connection is refused, which Kubernetes also treats as not ready.
        """
        return {"status": "ready", "rows": len(prices)}


def render(
    prices: pd.DataFrame, start: date, end: date, view: View
) -> tuple[list[html.Div], go.Figure, list[html.Span]]:
    """Return the summary tiles, chart and chart note for the chosen days."""
    selected = select_days(prices, start, end)
    if view == "half-hourly":
        return _tiles(selected), half_hourly_figure(selected), _half_hourly_note()
    if view == "surface":
        return _tiles(selected), surface_figure(price_grid(selected)), _surface_note()
    return _tiles(selected), candlestick_figure(daily_candles(selected)), _daily_note()


def _layout(first: date, last: date) -> html.Main:
    return html.Main(
        [
            html.H1("GB electricity prices"),
            html.P(
                "Short-term wholesale price and traded volume in Great Britain, for each half-hour "
                f"from {_day(first)} to {_day(last)}.",
                className="intro",
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Dates", htmlFor="dates"),
                            dcc.DatePickerRange(
                                id="dates",
                                start_date=max(
                                    first, last - timedelta(days=DEFAULT_DAYS - 1)
                                ).isoformat(),
                                end_date=last.isoformat(),
                                min_date_allowed=first.isoformat(),
                                max_date_allowed=last.isoformat(),
                                minimum_nights=0,
                                updatemode="bothdates",
                                display_format="D MMM YYYY",
                                first_day_of_week=1,
                                clearable=False,
                            ),
                        ]
                    ),
                    html.Div(
                        [
                            html.Label("Chart", htmlFor="view"),
                            dcc.RadioItems(
                                id="view",
                                options=[
                                    {"label": "Daily candlesticks", "value": "daily"},
                                    {"label": "Half-hourly line", "value": "half-hourly"},
                                    {"label": "Price surface", "value": "surface"},
                                ],
                                value="daily",
                                inline=True,
                            ),
                        ]
                    ),
                ],
                className="filters",
            ),
            html.Div(id="summary", className="tiles"),
            html.Section(
                [
                    dcc.Graph(id="chart", config=TOOLBAR),
                    html.P(id="chart-note", className="note"),
                ],
                className="card",
            ),
            html.Footer(
                [
                    html.A(
                        "Contains BMRS data © Elexon Limited copyright and database right 2026",
                        href=LICENCE_URL,
                    ),
                    ". Averages, totals and candlesticks are our own calculations.",
                ]
            ),
        ]
    )


def _tiles(selected: pd.DataFrame) -> list[html.Div]:
    summary = summarise(selected)
    if summary is None:
        return [_tile("Prices", "No trades", "in the chosen dates")]
    return [
        _tile("Average price", _price(summary.average_price), "per MWh, weighted by volume"),
        _tile("Highest price", _price(summary.highest.price), _when(summary.highest)),
        _tile("Lowest price", _price(summary.lowest.price), _when(summary.lowest)),
        _tile("Volume traded", _energy(summary.total_volume), "in total"),
        _tile("Below £0", f"{summary.negative_half_hours:,}", "half-hours with a negative price"),
    ]


def _tile(label: str, value: str, detail: str) -> html.Div:
    return html.Div(
        [
            html.Div(label, className="tile-label"),
            html.Div(value, className="tile-value"),
            html.Div(detail, className="tile-detail"),
        ],
        className="tile",
    )


def _daily_note() -> list[html.Span]:
    return [
        html.Span("Closed higher than it opened", className="key up"),
        html.Span("Closed lower", className="key down"),
        html.Span(
            "Each candle shows one day's first, highest, lowest and last half-hourly price. These "
            "are average prices for each half-hour, not individual trades, so the candle mostly "
            "shows how much prices swung within the day. " + PRICE_AXIS_HINT
        ),
    ]


def _half_hourly_note() -> list[html.Span]:
    return [
        html.Span(
            "Prices fall below £0 when supply exceeds demand. Gaps are half-hours when nothing "
            "was traded. Trading days follow London time, so in summer they start at 23:00 UTC. "
            + PRICE_AXIS_HINT
        )
    ]


def _surface_note() -> list[html.Span]:
    return [
        html.Span(
            "Each point is one half-hour's price, so ridges show the times of day that are "
            "regularly expensive. Holes are half-hours when nothing was traded, or the hour "
            "skipped when clocks go forward. The hour repeated when clocks go back is averaged. "
            "Drag to rotate and scroll to zoom."
        )
    ]


def _price(value: float) -> str:
    return f"{'-' if value < 0 else ''}£{abs(value):,.2f}"


def _energy(megawatt_hours: float) -> str:
    if megawatt_hours >= 1e6:
        return f"{megawatt_hours / 1e6:,.2f} TWh"
    return f"{megawatt_hours / 1e3:,.1f} GWh"


def _when(point: PricePoint) -> str:
    london = point.start_time.tz_convert("Europe/London")
    return f"{_day(london.date())}, {london:%H:%M} London"


def _day(value: date) -> str:
    return f"{value.day} {value:%b %Y}"
