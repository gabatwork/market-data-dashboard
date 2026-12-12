"""Run the app locally with Dash's development server: ``python -m market_data_dashboard``."""

from market_data_dashboard.app import create_app
from market_data_dashboard.prices import data_path, load_prices

if __name__ == "__main__":
    create_app(load_prices(data_path())).run(host="127.0.0.1", port=8050)
