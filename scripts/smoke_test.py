"""Check that a deployed app works, from the outside: ``python3 smoke_test.py http://host:port``.

Uses only the standard library, so it runs anywhere. It checks what each response says, because Dash
answers unknown paths with status 200 and the normal page.
"""

import json
import sys
import time
import urllib.request
from typing import Any

ATTEMPTS = 15


def fetch(url: str, body: dict[str, Any] | None = None) -> str:
    request = urllib.request.Request(  # noqa: S310
        url,
        data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310
        text: str = response.read().decode()
    return text


def check_health(url: str) -> None:
    assert json.loads(fetch(f"{url}/healthz")) == {"status": "ok"}


def check_data_is_loaded(url: str) -> None:
    ready = json.loads(fetch(f"{url}/readyz"))
    assert ready["status"] == "ready"
    assert ready["rows"] > 0


def check_page(url: str) -> None:
    assert "<title>GB electricity prices</title>" in fetch(url)
    assert "Contains BMRS data" in json.dumps(json.loads(fetch(f"{url}/_dash-layout")))


def check_chart(url: str) -> None:
    """Ask for a week of candles, as the page does."""
    outputs = [("summary", "children"), ("chart", "figure"), ("chart-note", "children")]
    inputs = [
        ("dates", "start_date", "2026-06-01"),
        ("dates", "end_date", "2026-06-07"),
        ("view", "value", "daily"),
    ]
    reply = fetch(
        f"{url}/_dash-update-component",
        {
            "output": ".." + "...".join(f"{name}.{prop}" for name, prop in outputs) + "..",
            "outputs": [{"id": name, "property": prop} for name, prop in outputs],
            "inputs": [{"id": name, "property": prop, "value": v} for name, prop, v in inputs],
            "changedPropIds": ["view.value"],
        },
    )
    candles = json.loads(reply)["response"]["chart"]["figure"]["data"][0]
    assert candles["type"] == "candlestick"
    assert len(candles["x"]) == 7


def main() -> None:
    url = sys.argv[1].rstrip("/")
    for check in (check_health, check_data_is_loaded, check_page, check_chart):
        for attempt in range(1, ATTEMPTS + 1):
            try:
                check(url)
                break
            except (AssertionError, KeyError, OSError, ValueError) as error:
                # A new Service can take a moment to start routing.
                if attempt == ATTEMPTS:
                    raise SystemExit(f"FAILED {check.__name__}: {error!r}") from error
                time.sleep(1)
        print(f"passed {check.__name__}")


if __name__ == "__main__":
    main()
