"""App engine vs the reference implementation of the group's backtest.

1. Offline: the reference functions (tests/reference_transcript.py) and the app engine run on
   IDENTICAL synthetic inputs and must agree to floating-point precision (atol 1e-12).
2. Live (marked `network`, skipped if Yahoo/FRED are unreachable): the app on today's data vs
   (a) the reported reference results at their precision, and (b) a full-precision reference run
   saved on 2026-11-30 (tests/fixtures). Tolerance for (b) is 1e-5, because Yahoo's adjusted prices
   differ by ~1e-6 between downloads; weights and the VIX reference are exact.
"""
import json
import os

import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import metrics as M
from src import reference as NR
from src import robustness as R
from src import simulation as SIM
from src.portfolio import Scenario, run
from tests import reference_transcript as NB

ATOL = 1e-12


@pytest.fixture(scope="module")
def both(raw, market):
    nb = NB.reference_pipeline(*raw, START=C.START, END=C.END)
    app = run(market, Scenario())
    return nb, app


def test_reference_vix_and_sample(both):
    nb, app = both
    assert app.vix_ref == pytest.approx(nb["vix_ref"], abs=ATOL)
    assert len(app.returns) == len(nb["returns"]) == 237
    assert app.returns.index[0] == pd.Timestamp("2007-02-01")
    assert app.returns.index[-1] == pd.Timestamp("2026-10-01")


@pytest.mark.parametrize("app_attr, nb_key", [("w_held", "w_spy"), ("w_target", "w_target")])
def test_weights(both, app_attr, nb_key):
    nb, app = both
    np.testing.assert_allclose(getattr(app, app_attr), nb[nb_key], atol=ATOL)


def test_monthly_returns_and_turnover(both):
    nb, app = both
    np.testing.assert_allclose(app.returns[C.STRATEGY], nb["strategy"], atol=ATOL)
    np.testing.assert_allclose(app.returns[C.BENCHMARK], nb["benchmark"], atol=ATOL)
    np.testing.assert_allclose(app.gross[C.STRATEGY], nb["strategy_gross"], atol=ATOL)
    np.testing.assert_allclose(app.turnover[C.STRATEGY], nb["turnover_s"], atol=ATOL)
    np.testing.assert_allclose(app.turnover[C.BENCHMARK], nb["turnover_b"], atol=ATOL)
    np.testing.assert_allclose(app.wealth[C.STRATEGY].iloc[1:], (1 + nb["strategy"]).cumprod(), atol=ATOL)


def test_performance_table(both):
    nb, app = both
    t = M.performance_table(app.returns, app.rf)
    for col in nb["table"].columns:
        for row, v in nb["table"][col].items():
            if pd.isna(v):
                assert pd.isna(t.loc[row, col]) or col != C.STRATEGY
            else:
                assert t.loc[row, col] == pytest.approx(v, abs=ATOL), (row, col)


def test_breakeven_fixed_mix_and_robustness(both, market):
    nb, app = both
    be = R.breakeven_cost(app)
    expected = None if nb["breakeven"] is None else round(nb["breakeven"] * 1e4)
    got = None if be is None else (0 if be[0] == "already_below" else be[0])
    assert got == expected
    w_avg, table, net = R.fixed_mix(market, app)
    assert w_avg == pytest.approx(nb["w_avg"], abs=ATOL)
    np.testing.assert_allclose(net, nb["fixed_mix"], atol=ATOL)
    timing, _ = R.timing_and_bounds(market, Scenario())
    for name, perf in nb["robust"].items():
        for k, v in perf.items():
            assert timing.loc[name, k] == pytest.approx(v, abs=ATOL), (name, k)


def test_monte_carlo_matches_reference_loop(both):
    nb, app = both
    n_sim = 300                                   # full 10,000 is checked in the live test
    ps, pb, dds, ddb = NB.reference_monte_carlo(nb["strategy"], nb["benchmark"], n_sim, 120, 12, 2270)
    sim, _ = SIM.paired_bootstrap(app.returns[[C.STRATEGY, C.BENCHMARK]], n_sim=n_sim)
    np.testing.assert_allclose(sim[C.STRATEGY]["paths"], ps, atol=ATOL)
    np.testing.assert_allclose(sim[C.BENCHMARK]["paths"], pb, atol=ATOL)
    np.testing.assert_allclose(sim[C.STRATEGY]["max_dd"], dds, atol=ATOL)
    np.testing.assert_allclose(sim[C.BENCHMARK]["max_dd"], ddb, atol=ATOL)


# ----------------------------------------------------------------------------- live data
@pytest.fixture(scope="module")
def live():
    from src.data import DataError, load_market_data
    try:
        return load_market_data()
    except DataError as exc:
        pytest.skip(f"live data unavailable: {exc}")


@pytest.mark.network
def test_live_matches_reported_results(live):
    r = run(live, Scenario())
    t = M.performance_table(r.returns, r.rf)
    be = R.breakeven_cost(r)
    sim, _ = SIM.paired_bootstrap(r.returns[[C.STRATEGY, C.BENCHMARK]])
    summary, ahead = SIM.summary(sim)
    rows = NR.compare(NR.app_values(r, t, be, summary, ahead))
    mismatches = [row for row in rows if not row[3]]
    assert not mismatches, mismatches


@pytest.mark.network
def test_live_matches_full_precision_reference_run(live):
    path = os.path.join(os.path.dirname(__file__), "fixtures", "reference_run_2026-11-30.json")
    ref = json.load(open(path, encoding="utf-8"))
    r = run(live, Scenario())
    assert r.vix_ref == pytest.approx(ref["vix_ref"], abs=1e-12)
    np.testing.assert_allclose(r.w_held, list(ref["monthly"]["w_held"].values()), atol=1e-12)
    np.testing.assert_allclose(r.returns[C.STRATEGY], list(ref["monthly"]["strategy"].values()), atol=1e-5)
    np.testing.assert_allclose(r.returns[C.BENCHMARK], list(ref["monthly"]["benchmark"].values()), atol=1e-5)
    t = M.performance_table(r.returns, r.rf)
    for col, rows in ref["table"].items():
        for row, v in rows.items():
            if v is not None:
                assert t.loc[row, col] == pytest.approx(v, abs=1e-4), (row, col)
