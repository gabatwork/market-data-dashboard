"""The 3D price surface."""

import re

from playwright.sync_api import expect

from browser_tests.chart import Chart

SURFACE = "Price surface"


def test_hovering_shows_the_day_time_and_price(chart: Chart) -> None:
    chart.show(SURFACE)
    chart.hover_centre()
    expect(chart.page.locator("#chart .hovertext")).to_have_text(
        re.compile(r"\w{3} \d\d \w{3} 2026, \d\d:\d\d London.*£/MWh")
    )


def test_dragging_rotates_and_reset_returns_to_the_start(chart: Chart) -> None:
    chart.show(SURFACE)
    start = chart.camera()

    chart.drag_centre(150, 40)
    chart.drag_centre(-60, 30)
    assert chart.camera() != start

    chart.click("Reset camera to last save")
    assert chart.camera() == start


def test_toolbar_has_only_useful_buttons(chart: Chart) -> None:
    chart.show(SURFACE)
    assert chart.buttons() == [
        "Download plot as a PNG",
        "Zoom",
        "Pan",
        "Turntable rotation",
        "Reset camera to last save",
    ]


def test_one_day_asks_for_more_instead_of_drawing(chart: Chart) -> None:
    chart.show(SURFACE)
    chart.choose_days("27 Jul 2026", "27 Jul 2026")
    expect(chart.page.get_by_text("Choose at least two days")).to_be_visible()
    assert chart.buttons() == []


def test_price_axis_drag_still_works_after_the_surface(chart: Chart) -> None:
    chart.show(SURFACE)
    chart.show("Daily candlesticks")
    low, high = chart.prices()
    chart.drag_price_axis(0.7, 0.4)
    new_low, new_high = chart.prices()
    assert new_high - new_low < (high - low) * 0.7
