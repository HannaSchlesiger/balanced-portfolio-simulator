"""Provisional assumptions shared by the dashboard and notebook."""
from datetime import date

EQUITY_TICKER = "VT"
EQUITY_NAME = "Vanguard Total World Stock ETF"
BOND_TICKER = "BND"
BOND_NAME = "Vanguard Total Bond Market ETF"
TICKERS = (EQUITY_TICKER, BOND_TICKER)
CURRENCY = "USD"
DATA_SOURCE = "Yahoo Finance via yfinance"
DEFAULT_START = date(2015, 1, 1)
DEFAULT_END = date(2025, 12, 31)
DEFAULT_EQUITY_PERCENT = 60
DEFAULT_INVESTMENT = 10_000.0
DEFAULT_REBALANCING = "Annually"
DEFAULT_COST_BPS = 0.0
RISK_FREE_RATE = 0.02
TRADING_DAYS = 252
ROLLING_WINDOW = TRADING_DAYS
MIN_PRICE_ROWS = 21
MAX_COST_BPS = 10_000
