"""Look-ahead safeguards, weight constraints and transaction costs."""
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.data import build_market_data
from src.portfolio import Scenario, backtest, dollar_costs, equity_target, net_of_cost, run, validate


# ----------------------------------------------------------------------------- look-ahead
def test_reference_period_ends_before_sample():
    assert pd.Timestamp(C.VIX_REF_END) < pd.Timestamp(C.START)


def test_future_vix_cannot_change_earlier_weights(raw):
    prices, vix, tbill = raw
    base = run(build_market_data(prices, vix, tbill), Scenario())
    shocked = vix.copy()
    shocked.loc["2015-06-01":] *= 3                       # change only the future
    alt = run(build_market_data(prices, shocked, tbill), Scenario())
    cut = pd.Timestamp("2015-06-01")
    may = cut - pd.offsets.MonthBegin()
    # weights held up to and including June 2015 were set with signals observed by end of May 2015
    pd.testing.assert_series_equal(base.w_held[:cut], alt.w_held[:cut])
    # so every return up to May is unchanged, and June's GROSS return is unchanged too ...
    pd.testing.assert_frame_equal(base.returns[:may], alt.returns[:may])
    pd.testing.assert_frame_equal(base.gross[:cut], alt.gross[:cut])
    # ... only June's month-end trading cost (trade to the new June target) may differ
    assert not base.w_held[cut + pd.offsets.MonthBegin():].equals(alt.w_held[cut + pd.offsets.MonthBegin():])


def test_held_weight_is_previous_month_target(market):
    r = run(market, Scenario())
    np.testing.assert_allclose(r.w_held.iloc[1:].to_numpy(), r.w_target.iloc[:-1].to_numpy())
    first_target = equity_target(market.signal.loc["2007-01-01"], market.vix_ref)
    assert r.w_held.iloc[0] == pytest.approx(first_target)


def test_signal_is_close_before_last_trading_day(market):
    june = market.vix_daily.loc["2016-06"]
    assert market.signal.loc["2016-06-01"] == june.iloc[-2]
    assert market.signal_same_day.loc["2016-06-01"] == june.iloc[-1]


def test_new_target_not_used_for_same_month_return(market):
    """Changing the target of the last month only changes turnover/cost of that month, not its gross."""
    r = run(market, Scenario())
    w_new = r.w_target.copy()
    w_new.iloc[-1] = 0.55
    _, gross, _, _ = backtest(r.w_held, w_new, market.returns, 0.001)
    pd.testing.assert_series_equal(gross, r.gross[C.STRATEGY], check_names=False)


@pytest.mark.parametrize("s", [Scenario(), Scenario(w_min=0, w_max=1), Scenario(base=0.5, w_min=0.3, w_max=0.7)])
def test_weights_within_limits_and_sum_to_one(market, s):
    r = run(market, s)
    assert r.w_held.between(s.w_min - 1e-15, s.w_max + 1e-15).all()
    spy, iei = r.w_held, 1 - r.w_held
    np.testing.assert_allclose(spy + iei, 1.0)
    assert (iei >= 0).all() and (spy >= 0).all()


def test_rule_scalar_examples():
    assert equity_target(19.0, 19.0) == pytest.approx(0.40)
    assert equity_target(38.0, 19.0) == pytest.approx(0.20)          # 2 x normal -> half
    assert equity_target(80.0, 19.0) == pytest.approx(0.20)          # floor binds
    assert equity_target(9.0, 19.0) == pytest.approx(0.60)           # cap binds


# ----------------------------------------------------------------------------- costs
def test_zero_cost_gives_gross(market):
    r = run(market, Scenario(cost_bps=0))
    pd.testing.assert_series_equal(r.returns[C.STRATEGY], r.gross[C.STRATEGY], check_names=False)
    pd.testing.assert_series_equal(r.returns[C.BENCHMARK], r.gross[C.BENCHMARK], check_names=False)


def test_zero_turnover_zero_cost():
    g = pd.Series([0.01, -0.02])
    pd.testing.assert_series_equal(net_of_cost(g, pd.Series([0.0, 0.0]), 0.001), g)


def test_cost_counts_purchase_and_sale():
    # 50/50 portfolio, SPY +10%, IEI 0%: gross 5%, drift 0.55/1.05, back to 50%
    returns = pd.DataFrame({"SPY": [0.10], "IEI": [0.0]})
    w = pd.Series([0.5])
    net, gross, turnover, drift = backtest(w, w, returns, 0.001)
    assert drift.iloc[0] == pytest.approx(0.55 / 1.05)
    assert turnover.iloc[0] == pytest.approx(2 * (0.55 / 1.05 - 0.5))   # sold SPY + bought IEI
    assert net.iloc[0] == pytest.approx(0.05 - 0.001 * turnover.iloc[0] * 1.05)
    # in dollars: $100 -> $105; trade 2 x $2.50 = $5; cost 10 bp of $5 = $0.005
    assert (gross.iloc[0] - net.iloc[0]) * 100 == pytest.approx(0.005)


def test_benchmark_pays_rebalancing_costs(market):
    r = run(market, Scenario())
    assert (r.turnover[C.BENCHMARK] > 0).all()
    assert (r.returns[C.BENCHMARK] < r.gross[C.BENCHMARK]).all()


def test_no_extra_fee_deducted(market):
    """Fund fees are inside adjusted prices: with zero trading cost, the 100% SPY portfolio = SPY."""
    r = run(market, Scenario(base=1.0, w_min=1.0, w_max=1.0, cost_bps=0))
    np.testing.assert_allclose(r.returns[C.STRATEGY], market.returns["SPY"], atol=1e-15)


def test_dollar_costs_match_return_drag(market):
    r = run(market, Scenario(cost_bps=25))
    costs = dollar_costs(r, 1.0)
    start_value = r.wealth.shift(1).loc[r.returns.index]
    drag = (r.gross - r.returns[[C.STRATEGY, C.BENCHMARK]]) * start_value[[C.STRATEGY, C.BENCHMARK]]
    np.testing.assert_allclose(costs, drag, atol=1e-14)


# ----------------------------------------------------------------------------- scenarios
def test_benchmark_never_redefined(market):
    a = run(market, Scenario())
    b = run(market, Scenario(base=0.5, w_min=0.3, w_max=0.7), matched_static=True)
    pd.testing.assert_series_equal(a.returns[C.BENCHMARK], b.returns[C.BENCHMARK])
    assert "Matched static 50%/50%" in b.returns


def test_subperiod_keeps_first_month_and_matches_full_run(market):
    full = run(market, Scenario())
    sub = run(market, Scenario(start="2012-03", end="2014-08"))
    assert sub.returns.index[0] == pd.Timestamp("2012-03-01")
    pd.testing.assert_frame_equal(sub.returns, full.returns.loc["2012-03":"2014-08"])
    assert sub.wealth.iloc[0].eq(1).all() and sub.wealth.index[0] == pd.Timestamp("2012-02-01")


def test_delayed_signal_uses_older_vix(market):
    r = run(market, Scenario(signal="one_month_delay"))
    off = run(market, Scenario())
    np.testing.assert_allclose(r.w_held.iloc[1:].to_numpy(), off.w_held.iloc[:-1].to_numpy())


@pytest.mark.parametrize("kw, msg", [
    (dict(w_min=0.5), "minimum"), (dict(w_max=0.3), "minimum"), (dict(cost_bps=150), "basis points"),
    (dict(start="2010-01", end="2009-01"), "after"), (dict(start="2010-01", end="2010-06"), "12"),
    (dict(start="2005-01"), "inside"),
])
def test_validation(market, kw, msg):
    problems = validate(replace(Scenario(), **kw), market.returns.index)
    assert any(msg in p for p in problems), problems


def test_official_scenario_is_valid(market):
    assert validate(Scenario(), market.returns.index) == []
    assert Scenario().is_official() and not Scenario(cost_bps=5).is_official()
