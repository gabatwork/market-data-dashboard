"""The app for a production server. Importing this module loads the prices.

gunicorn --config python:market_data_dashboard.gunicorn_config market_data_dashboard.wsgi:server
"""

from market_data_dashboard.app import create_app
from market_data_dashboard.prices import PriceDataError, data_path, load_prices

try:
    server = create_app(load_prices(data_path())).server
except PriceDataError as error:
    # One clear line in the log, instead of a traceback.
    raise SystemExit(f"Cannot start: {error}") from error
