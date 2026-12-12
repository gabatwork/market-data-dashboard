"""Run the real app in the background and open it in a real browser."""

import threading
from collections.abc import Iterator

import pytest
from playwright.sync_api import Page, Route
from werkzeug.serving import make_server

from browser_tests.chart import Chart
from market_data_dashboard.app import create_app
from market_data_dashboard.prices import load_prices
from tests.test_prices import COMMITTED


@pytest.fixture(scope="session")
def app_url(base_url: str | None) -> Iterator[str]:
    """Use the app at ``--base-url`` if given, such as a container. Otherwise start one."""
    if base_url:
        yield base_url.rstrip("/") + "/"
        return
    server = make_server("127.0.0.1", 0, create_app(load_prices(COMMITTED)).server, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture
def chart(page: Page, app_url: str) -> Iterator[Chart]:
    """The page's chart. Any browser error or contact with another site fails the test."""
    problems: list[str] = []

    def block(route: Route) -> None:
        problems.append(f"contacted {route.request.url}")
        route.abort()

    page.route(lambda url: not url.startswith((app_url, "data:", "blob:")), block)
    page.on("pageerror", lambda error: problems.append(f"page error: {error}"))
    page.on(
        "console",
        lambda message: problems.append(message.text) if message.type == "error" else None,
    )
    page.set_viewport_size({"width": 1280, "height": 1000})
    page.goto(app_url)
    chart = Chart(page)
    chart.wait_until_drawn()
    yield chart
    assert problems == []
