"""Run the app under gunicorn, as production does."""

import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.test_prices import COMMITTED

COMMAND = [
    sys.executable,
    "-m",
    "gunicorn",
    "--config",
    "python:market_data_dashboard.gunicorn_config",
    "market_data_dashboard.wsgi:server",
]


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
    return port


def get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=5) as response:  # noqa: S310
        body: bytes = response.read()
    return body.decode()


@pytest.fixture(scope="module")
def server() -> Iterator[tuple[str, subprocess.Popen[str]]]:
    url = f"http://127.0.0.1:{free_port()}"
    process = subprocess.Popen(  # noqa: S603
        [*COMMAND, "--bind", url.removeprefix("http://")],
        # Debug mode exposes internals, so production must ignore a stray setting.
        env={**os.environ, "DATA_PATH": str(COMMITTED), "DASH_DEBUG": "true"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    deadline = time.monotonic() + 30
    while True:
        try:
            get(f"{url}/readyz")
            break
        except urllib.error.URLError:
            if process.poll() is not None or time.monotonic() > deadline:
                process.kill()
                pytest.fail(f"server did not start:\n{process.communicate()[0]}")
            time.sleep(0.1)
    yield url, process
    process.kill()
    process.wait()


def test_health_endpoints(server: tuple[str, subprocess.Popen[str]]) -> None:
    url, _ = server
    assert json.loads(get(f"{url}/healthz")) == {"status": "ok"}
    assert json.loads(get(f"{url}/readyz")) == {"status": "ready", "rows": 17520}


def test_page_is_served_without_debug_tools(server: tuple[str, subprocess.Popen[str]]) -> None:
    url, _ = server
    page = get(url)
    assert "GB electricity prices" in page
    assert '"ui":false' in page.replace(" ", "")
    assert "hot_reload" not in page


def test_server_stops_cleanly_and_logs_visitors_but_not_health_checks(
    server: tuple[str, subprocess.Popen[str]],
) -> None:
    """Kubernetes sends SIGTERM before replacing a pod. Runs last: it stops the shared server."""
    url, process = server
    get(f"{url}/healthz")
    get(f"{url}/?visitor")
    process.send_signal(signal.SIGTERM)
    log, _ = process.communicate(timeout=10)

    assert process.returncode == 0
    assert "GET /?visitor" in log
    assert "/healthz" not in log
    assert "/readyz" not in log


def test_bad_data_stops_startup_with_a_clear_message(tmp_path: Path) -> None:
    bad = tmp_path / "prices.csv"
    bad.write_text("startTime,price\n")
    result = subprocess.run(  # noqa: S603
        [*COMMAND, "--bind", f"127.0.0.1:{free_port()}"],
        env={**os.environ, "DATA_PATH": str(bad)},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode != 0
    assert f"Cannot start: {bad}: missing columns" in result.stderr
    assert "Traceback" not in result.stderr
