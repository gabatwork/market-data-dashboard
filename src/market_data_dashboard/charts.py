"""Plotly figures. Price and volume share a time axis but never a value axis."""

import pandas as pd
import plotly.graph_objects as go

# Blue and red stay distinct for colour-blind readers, unlike the usual green and red.
UP = "#257de0"
DOWN = "#ec4647"
VOLUME = "#9c9c9c"
INK = "#666666"
GRID = "#e7e7e7"
BASELINE = "#c2c2c2"
FONT = {"family": 'system-ui, -apple-system, "Segoe UI", sans-serif', "color": INK}
SURFACE = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]  # Low to high price
DAY_MS = 24 * 60 * 60 * 1000
DAY_FORMAT = "%a %d %b %Y"


def candlestick_figure(candles: pd.DataFrame) -> go.Figure:
    """Daily candlesticks above daily volume."""
    # On a date axis, Plotly sizes candles by the gap between days. A lone day has no gap, so it
    # would be a millisecond wide, on an axis to match. It gets a plain labelled axis instead.
    lone_day = len(candles) == 1
    days = pd.DatetimeIndex(candles.index)
    x = days.strftime(DAY_FORMAT) if lone_day else days
    price = go.Candlestick(
        x=x,
        open=candles["open"],
        high=candles["high"],
        low=candles["low"],
        close=candles["close"],
        increasing={"line": {"color": UP, "width": 1}, "fillcolor": UP},
        decreasing={"line": {"color": DOWN, "width": 1}, "fillcolor": DOWN},
        name="Price",
        hovertemplate=(
            "Open %{open:,.2f} £/MWh<br>High %{high:,.2f} £/MWh<br>"
            "Low %{low:,.2f} £/MWh<br>Close %{close:,.2f} £/MWh<extra></extra>"
        ),
    )
    volume = go.Bar(x=x, y=candles["volume"])
    figure = _price_over_volume(price, volume, hover_date=DAY_FORMAT, x_title="Trading day")
    if lone_day:
        figure.update_xaxes(type="category")
    elif len(candles) <= 14:
        figure.update_xaxes(dtick=DAY_MS)  # Otherwise Plotly labels hours within a day.
    return figure


def half_hourly_figure(prices: pd.DataFrame) -> go.Figure:
    """Half-hourly price line above half-hourly volume. Half-hours without trades are gaps."""
    price = go.Scatter(
        x=prices["start_time"],
        y=prices["price"],
        mode="lines",
        line={"color": UP, "width": 1.5},
        connectgaps=False,
        name="Price",
        hovertemplate="%{y:,.2f} £/MWh<extra>Price</extra>",
    )
    volume = go.Bar(x=prices["start_time"], y=prices["volume"])
    figure = _price_over_volume(price, volume, hover_date=f"{DAY_FORMAT}, %H:%M UTC", x_title="UTC")
    # Selecting highlights points, and a line has none.
    figure.update_layout(modebar_remove=["select2d"])
    return figure


def surface_figure(grid: pd.DataFrame) -> go.Figure:
    """Price as a surface over day and time of day. Missing prices are holes."""
    figure = go.Figure()
    figure.update_layout(
        height=600, paper_bgcolor="#ffffff", font=FONT, margin=dict.fromkeys("lrtb", 0)
    )
    if len(grid) < 2:
        figure.update_layout(
            xaxis_visible=False,
            yaxis_visible=False,
            plot_bgcolor="#ffffff",
            dragmode=False,
            modebar_remove=["toImage", "zoom", "pan", "select", "zoomIn", "zoomOut", "resetScale"],
            annotations=[
                {"text": "Choose at least two days to see a surface.", "showarrow": False}
            ],
        )
        return figure

    # Plotly only formats times that belong to a date. This one is never shown.
    times = pd.Timestamp("2000-01-01") + pd.to_timedelta(grid.columns, unit="h")
    figure.add_trace(
        go.Surface(
            x=grid.index,
            y=times,
            z=grid.T,
            colorscale=SURFACE,
            colorbar={"title": {"text": "£/MWh"}, "thickness": 12, "len": 0.6},
            connectgaps=False,
            hovertemplate=(
                f"%{{x|{DAY_FORMAT}}}, %{{y|%H:%M}} London<br>%{{z:,.2f}} £/MWh<extra></extra>"
            ),
        )
    )
    axis = {"gridcolor": GRID, "showbackground": False, "zerolinecolor": BASELINE}
    figure.update_layout(
        scene={
            "xaxis": axis | {"title": {"text": "Trading day"}, "tickformat": "%-d %b"},
            "yaxis": axis
            | {
                "title": {"text": "Time of day (London)"},
                "tickformat": "%H:%M",
                "dtick": DAY_MS / 4,
            },
            "zaxis": axis | {"title": {"text": "Price (£/MWh)"}},
            "aspectmode": "manual",
            "aspectratio": {"x": 1.6, "y": 1, "z": 0.7},
            "camera": {
                "eye": {"x": -1.25, "y": -1.55, "z": 0.7},
                "center": {"x": 0, "y": 0, "z": -0.25},
            },
        },
        # "Last save" returns to the camera above, so it is the one to keep. "Default" goes to
        # Plotly's own. Orbit only adds tilting sideways to the default rotation.
        modebar_remove=["orbitRotation", "resetCameraDefault3d"],
    )
    return figure


def _price_over_volume(
    price: go.Candlestick | go.Scatter, volume: go.Bar, hover_date: str, x_title: str
) -> go.Figure:
    volume.update(
        name="Volume",
        marker={"color": VOLUME, "line": {"width": 0}},
        hovertemplate="%{y:,.0f} MWh<extra>Volume</extra>",
    )
    # Both traces use one x axis, so a single tooltip covers price and volume.
    price.update(yaxis="y")
    volume.update(yaxis="y2")
    figure = go.Figure([price, volume])
    figure.update_layout(
        height=600,
        margin={"l": 70, "r": 16, "t": 48, "b": 48},
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=FONT,
        showlegend=False,
        hovermode="x unified",
        hoversubplots="axis",
        bargap=0.25,
        xaxis={
            "anchor": "y2",
            "title": {"text": x_title},
            "showgrid": False,
            "linecolor": BASELINE,
            "hoverformat": hover_date,
            "rangeslider": {"visible": False},
            "tickformatstops": [
                {"dtickrange": [None, DAY_MS - 1], "value": "%H:%M\n%-d %b"},
                {"dtickrange": [DAY_MS, None], "value": "%-d %b\n%Y"},
            ],
        },
        yaxis={"domain": [0.3, 1], "title": {"text": "Price (£/MWh)"}},
        yaxis2={
            "domain": [0, 0.24],
            "title": {"text": "Volume (MWh)"},
            "tickformat": "~s",
            "fixedrange": True,  # Zooming would cut off the base of the bars.
        },
    )
    figure.update_yaxes(gridcolor=GRID, zerolinecolor=BASELINE, zerolinewidth=1)
    return figure
