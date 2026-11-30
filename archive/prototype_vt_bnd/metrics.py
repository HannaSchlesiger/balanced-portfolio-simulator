"""Reusable daily-return and portfolio-value statistics."""
import numpy as np
import pandas as pd

from config import RISK_FREE_RATE, TRADING_DAYS, ROLLING_WINDOW
from portfolio import daily_returns


def cumulative_returns(returns):
    """Compound simple returns as product(1 + r) − 1 through each date."""
    return (1 + returns).cumprod() - 1


def annualized_average_return(returns):
    """Scale the arithmetic mean of daily returns by trading days."""
    return returns.mean() * TRADING_DAYS


def cagr(values):
    """Annualize ending wealth over actual elapsed years (365.25 days)."""
    if len(values) < 2 or values.iloc[0] <= 0 or values.iloc[-1] <= 0:
        return np.nan
    days = (values.index[-1] - values.index[0]).days
    return (values.iloc[-1] / values.iloc[0]) ** (365.25 / days) - 1 if days > 0 else np.nan


def annualized_volatility(returns):
    """Scale sample daily standard deviation by sqrt(trading days)."""
    return returns.std() * np.sqrt(TRADING_DAYS)


def daily_risk_free(annual_rate):
    """Return the daily rate that compounds to the annual effective rate."""
    if not np.isfinite(annual_rate) or annual_rate <= -1:
        raise ValueError("Annual risk-free rate must be finite and greater than −100%.")
    return np.expm1(np.log1p(annual_rate) / TRADING_DAYS)


def _ratio(numerator, denominator):
    return numerator / denominator if np.isfinite(denominator) and denominator > 1e-12 else np.nan


def sharpe_ratio(returns, risk_free_rate=RISK_FREE_RATE):
    """Divide annualized mean daily excess return by annualized volatility."""
    excess = returns - daily_risk_free(risk_free_rate)
    return _ratio(annualized_average_return(excess), annualized_volatility(excess))


def drawdown(values):
    """Measure the signed fractional loss from each prior or current peak."""
    return values / values.cummax() - 1


def maximum_drawdown(values):
    """Return the deepest signed peak-to-trough loss."""
    return drawdown(values).min()


def beta(returns, benchmark):
    """Regress daily portfolio returns on aligned benchmark returns."""
    paired = pd.concat([returns, benchmark], axis=1, join="inner").dropna()
    asset, market = paired.iloc[:, 0], paired.iloc[:, 1]
    variance = market.var()
    return asset.cov(market) / variance if market.std() > 1e-12 else np.nan


def jensens_alpha(returns, benchmark, risk_free_rate=RISK_FREE_RATE):
    """Annualize the daily excess-return regression intercept arithmetically."""
    paired = pd.concat([returns, benchmark], axis=1, join="inner").dropna()
    excess = paired - daily_risk_free(risk_free_rate)
    asset, market = excess.iloc[:, 0], excess.iloc[:, 1]
    return (asset.mean() - beta(asset, market) * market.mean()) * TRADING_DAYS


def tracking_error(returns, benchmark):
    """Annualized sample volatility of aligned daily active returns."""
    return annualized_volatility(returns - benchmark)


def information_ratio(returns, benchmark):
    """Divide annualized average active return by tracking error."""
    return _ratio(annualized_average_return(returns - benchmark),
                  tracking_error(returns, benchmark))


def rolling_volatility(returns, window=ROLLING_WINDOW):
    """Calculate annualized sample volatility over complete rolling windows."""
    return returns.rolling(window).std() * np.sqrt(TRADING_DAYS)


def annual_returns(returns):
    """Compound returns grouped by the calendar year of each closing date."""
    return (1 + returns).groupby(returns.index.year).prod(min_count=1) - 1
