import json
from datetime import date

import pandas as pd
import pytest
from dash import Dash
from plotly.utils import PlotlyJSONEncoder

from market_data_dashboard.app import LICENCE_URL, create_app, render
from market_data_dashboard.prices import load_prices
from tests.test_prices import COMMITTED

START, END = date(2026, 6, 1), date(2026, 6, 7)


@pytest.fixture(scope="module")
def prices() -> pd.DataFrame:
    return load_prices(COMMITTED)


@pytest.fixture(scope="module")
def app(prices: pd.DataFrame) -> Dash:
    return create_app(prices)


def test_page_is_served_with_the_required_attribution(app: Dash) -> None:
    client = app.server.test_client()

    assert client.get("/").status_code == 200
    layout = json.dumps(client.get("/_dash-layout").get_json())
    assert "Contains BMRS data" in layout
    assert LICENCE_URL in layout


def test_chart_toolbar_is_always_shown_and_cannot_upload(app: Dash) -> None:
    layout = json.dumps(app.server.test_client().get("/_dash-layout").get_json())

    assert '"displayModeBar": true' in layout
    assert '"showSendToCloud": false' in layout


def test_daily_view_has_one_candle_and_one_volume_bar_per_day(prices: pd.DataFrame) -> None:
    _, figure, note = render(prices, START, END, "daily")

    assert [trace.type for trace in figure.data] == ["candlestick", "bar"]
    assert [len(trace.x) for trace in figure.data] == [7, 7]
    assert "not individual trades" in json.dumps(note, cls=PlotlyJSONEncoder)


def test_single_day_does_not_use_a_date_axis(prices: pd.DataFrame) -> None:
    """Plotly draws a lone candle one millisecond wide, on a date axis scaled to match."""
    _, figure, _ = render(prices, START, START, "daily")

    assert figure.layout.xaxis.type == "category"
    assert list(figure.data[0].x) == ["Mon 01 Jun 2026"]


def test_half_hourly_view_has_one_point_per_half_hour(prices: pd.DataFrame) -> None:
    _, figure, _ = render(prices, START, END, "half-hourly")

    assert [trace.type for trace in figure.data] == ["scatter", "bar"]
    assert [len(trace.x) for trace in figure.data] == [7 * 48, 7 * 48]


def test_surface_has_every_day_and_time(prices: pd.DataFrame) -> None:
    _, figure, _ = render(prices, START, END, "surface")

    surface = figure.data[0]
    assert surface.type == "surface"
    assert (len(surface.x), len(surface.y)) == (7, 48)
    assert pd.DataFrame(surface.z).shape == (48, 7)


def test_surface_asks_for_more_than_one_day(prices: pd.DataFrame) -> None:
    _, figure, _ = render(prices, START, START, "surface")

    assert len(figure.data) == 0
    assert "at least two days" in figure.layout.annotations[0].text


def test_callback_redraws_for_the_chosen_dates(app: Dash) -> None:
    response = app.server.test_client().post(
        "/_dash-update-component",
        json={
            "output": "..summary.children...chart.figure...chart-note.children..",
            "outputs": [
                {"id": "summary", "property": "children"},
                {"id": "chart", "property": "figure"},
                {"id": "chart-note", "property": "children"},
            ],
            "inputs": [
                {"id": "dates", "property": "start_date", "value": "2026-06-01T00:00:00"},
                {"id": "dates", "property": "end_date", "value": "2026-06-02"},
                {"id": "view", "property": "value", "value": "daily"},
            ],
            "changedPropIds": ["dates.start_date"],
        },
    )

    assert response.status_code == 200
    assert len(response.get_json()["response"]["chart"]["figure"]["data"][0]["x"]) == 2


def test_negative_prices_put_the_sign_before_the_pound(prices: pd.DataFrame) -> None:
    tiles, _, _ = render(prices, date(2025, 12, 1), date(2026, 11, 30), "daily")

    assert '"-\\u00a358.54"' in json.dumps(tiles, cls=PlotlyJSONEncoder)
