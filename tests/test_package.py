from importlib.metadata import version

import market_data_dashboard


def test_package_is_installed() -> None:
    assert market_data_dashboard.__doc__
    assert version("market-data-dashboard")
