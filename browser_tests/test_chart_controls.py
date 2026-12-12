"""The controls added in ``chart_controls.js``, and the toolbar buttons around them."""

import pytest
from playwright.sync_api import expect

from browser_tests.chart import Chart, Range

LINE = "Half-hourly line"
VIEWS = ["Daily candlesticks", LINE]


def size(limits: Range) -> float:
    return limits[1] - limits[0]


def centre(limits: Range) -> float:
    return sum(limits) / 2


def test_toolbar_is_visible_without_hovering_and_has_only_useful_buttons(chart: Chart) -> None:
    common = ["Zoom in", "Zoom out", "Reset axes"]

    expect(chart.button("Pan")).to_be_visible()
    assert (
        chart.page.locator("#chart .modebar-group").first.evaluate(
            "group => getComputedStyle(group).opacity"
        )
        == "1"
    )
    assert chart.buttons() == ["Download plot as a PNG", "Zoom", "Pan", "Box Select", *common]
    chart.show(LINE)
    assert chart.buttons() == ["Download plot as a PNG", "Zoom", "Pan", *common]


def test_download_saves_an_image(chart: Chart) -> None:
    with chart.page.expect_download() as download:
        chart.click("Download plot as a PNG")
    assert download.value.suggested_filename.endswith(".png")


def test_clicking_box_select_again_cancels_it_and_clears_the_selection(chart: Chart) -> None:
    chart.click("Box Select")
    chart.drag((0.3, 0.02), (0.6, 0.98))
    assert chart.selected()

    chart.click("Box Select")
    assert chart.layout("layout.dragmode") == "zoom"
    assert chart.layout("layout.selections.length") == 0
    assert chart.selected() is None


def test_dragging_zooms_every_time_after_a_cancelled_selection(chart: Chart) -> None:
    """Dash used to restore the cancelled selection on the next drag."""
    chart.click("Box Select")
    chart.drag((0.3, 0.02), (0.6, 0.98))
    chart.click("Box Select")

    for _ in range(3):
        before = size(chart.days())
        chart.drag((0.2, 0.2), (0.7, 0.8))
        assert size(chart.days()) < before
        assert chart.selected() is None


def test_clicking_pan_again_cancels_it_and_keeps_the_position(chart: Chart) -> None:
    before = chart.days()
    chart.click("Pan")
    chart.drag((0.3, 0.5), (0.6, 0.5))
    moved = chart.days()
    assert moved != before

    chart.click("Pan")
    assert chart.layout("layout.dragmode") == "zoom"
    assert chart.days() == moved


@pytest.mark.parametrize("view", VIEWS)
def test_zoom_out_works_only_when_zoomed_in_and_stops_at_the_full_view(
    chart: Chart, view: str
) -> None:
    chart.show(view)
    full = chart.days(), chart.prices()
    expect(chart.button("Zoom out")).to_be_disabled()

    chart.drag((0.02, 0.02), (0.8, 0.9))
    expect(chart.button("Zoom out")).to_be_enabled()
    chart.click("Zoom out")
    assert (chart.days(), chart.prices()) == full
    expect(chart.button("Zoom out")).to_be_disabled()


def test_zooming_keeps_the_base_of_the_volume_bars(chart: Chart) -> None:
    before = chart.volumes()
    chart.click("Zoom in")
    assert chart.volumes() == before


@pytest.mark.parametrize("view", VIEWS)
def test_dragging_the_price_axis_rescales_prices_only(chart: Chart, view: str) -> None:
    chart.show(view)
    days, prices, volumes = chart.days(), chart.prices(), chart.volumes()

    chart.drag_price_axis(0.7, 0.4)
    assert size(chart.prices()) < size(prices) * 0.7
    assert centre(chart.prices()) == pytest.approx(centre(prices))

    chart.double_click_price_axis()
    assert chart.prices() == prices

    chart.drag_price_axis(0.4, 0.7)
    assert size(chart.prices()) > size(prices) * 1.3
    assert (chart.days(), chart.volumes()) == (days, volumes)

    chart.click("Reset axes")
    assert chart.prices() == prices


def test_single_day_is_labelled_with_its_date(chart: Chart) -> None:
    """Plotly once labelled it with times a fraction of a second apart."""
    chart.choose_days("25 Oct 2026", "25 Oct 2026")
    expect(chart.page.locator("#chart .boxlayer path.box")).to_be_visible()
    expect(chart.page.locator("#chart .xaxislayer-above .xtick")).to_have_text(["Sun 25 Oct 2026"])


def test_page_fits_a_phone(chart: Chart) -> None:
    chart.page.set_viewport_size({"width": 390, "height": 900})
    chart.settle()
    assert chart.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
