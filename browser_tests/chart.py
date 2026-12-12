"""Helpers for driving the chart the way a person would."""

from typing import Any

from playwright.sync_api import Locator, Page, expect

type Range = tuple[float, float]


class Chart:
    def __init__(self, page: Page) -> None:
        self.page = page

    def wait_until_drawn(self) -> None:
        expect(self.page.locator("#chart .modebar-btn").first).to_be_visible(timeout=15_000)
        self.settle()

    def settle(self) -> None:
        """Wait for Plotly and Dash to finish reacting to the last action."""
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(500)

    def show(self, view: str) -> None:
        self.page.get_by_text(view, exact=True).click()
        self.settle()

    def choose_days(self, start: str, end: str) -> None:
        for name, value in (("start", start), ("end", end)):
            field = self.page.locator(f".dash-datepicker-{name}-date")
            field.click()
            field.fill(value)
            field.press("Enter")
        self.page.keyboard.press("Escape")
        self.settle()

    def button(self, title: str) -> Locator:
        return self.page.locator(f'#chart .modebar-btn[data-title="{title}"]')

    def buttons(self) -> list[str]:
        titles: list[str] = self.page.locator("#chart .modebar-btn").evaluate_all(
            "buttons => buttons.map(button => button.dataset.title)"
        )
        return titles

    def click(self, title: str) -> None:
        self.button(title).click()
        self.settle()

    def drag(self, start: tuple[float, float], end: tuple[float, float]) -> None:
        """Drag across the price panel. Positions are fractions of its width and height."""
        box = self._price_panel()
        self._drag(
            (box["x"] + box["width"] * start[0], box["y"] + box["height"] * start[1]),
            (box["x"] + box["width"] * end[0], box["y"] + box["height"] * end[1]),
        )

    def drag_price_axis(self, start: float, end: float) -> None:
        """Drag over the price labels. Positions are fractions of the axis height from the top."""
        x, top, height = self._price_axis()
        self._drag((x, top + height * start), (x, top + height * end))

    def double_click_price_axis(self) -> None:
        x, top, height = self._price_axis()
        self.page.mouse.dblclick(x, top + height / 2)
        self.settle()

    def hover_centre(self) -> None:
        self.page.mouse.move(*self._centre())
        self.settle()

    def drag_centre(self, right: float, down: float) -> None:
        x, y = self._centre()
        self._drag((x, y), (x + right, y + down))

    def camera(self) -> list[float]:
        """Where the 3D view is seen from, rounded to ignore floating-point noise."""
        position: list[float] = self.layout(
            "['x', 'y', 'z'].map(axis => Number(layout.scene.camera.eye[axis].toFixed(3)))"
        )
        return position

    def days(self) -> Range:
        return self._range("xaxis")

    def prices(self) -> Range:
        return self._range("yaxis")

    def volumes(self) -> Range:
        return self._range("yaxis2")

    def layout(self, script: str) -> Any:
        """Evaluate a JavaScript expression in which ``layout`` is the drawn layout."""
        return self._plot(f"(chart => {{ const layout = chart._fullLayout; return {script}; }})")

    def selected(self) -> int | None:
        """The number of highlighted candles, or None if nothing is selected."""
        count: int | None = self._plot("(chart => chart._fullData[0].selectedpoints?.length)")
        return count

    def _plot(self, function: str) -> Any:
        return self.page.locator("#chart .js-plotly-plot").evaluate(function)

    def _range(self, axis: str) -> Range:
        low, high = self.layout(f"layout.{axis}.range.map(value => layout.{axis}.r2l(value))")
        return low, high

    def _centre(self) -> tuple[float, float]:
        box = self.page.locator("#chart").bounding_box()
        assert box is not None
        return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

    def _price_panel(self) -> Any:
        return self.page.locator("#chart .xy > .nsewdrag").bounding_box()

    def _price_axis(self) -> tuple[float, float, float]:
        box = self._price_panel()
        return box["x"] - 25, box["y"], box["height"]

    def _drag(self, start: tuple[float, float], end: tuple[float, float]) -> None:
        self.page.mouse.move(*start)
        self.page.mouse.down()
        self.page.mouse.move(*end, steps=10)
        self.page.mouse.up()
        self.settle()
