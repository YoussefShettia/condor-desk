"""Tests for webapp/simulator.py, mostly accounting identities that must hold whatever the model does.

Planned while the module was a scaffold, implemented once simulator.py existed.

Planned tests
-------------
* test_same_seed_same_result        two runs with seed 7 are identical
* test_different_seed_differs       seed 8 gives different numbers (not just a different object)
* test_every_day_is_accounted_for   trades + skips + no_entry == days
* test_equity_is_start_plus_pnl     final equity == start equity + sum of trade P&L
* test_risk_cap_respected           no single trade loses more than RISK_PCT of the equity it was sized from
* test_days_capped                  asking for 10_000 days is capped at 1000
* test_realized_breakeven_reported  realized rate == |avg loss| / (avg win + |avg loss|)
* test_exits_trigger_at_the_configured_levels   a pinned case where a 3x-loosened stop would give a different answer
"""


import pytest

import strategy_settings
from webapp import planner, simulator


@pytest.fixture(scope="module")
def s():
    return strategy_settings.defaults()


@pytest.fixture(scope="module")
def run(s):
    return simulator.simulate(150, 7, 0.15, 1.0, 100_000, s)


def test_same_seed_same_result(s, run):
    again = simulator.simulate(150, 7, 0.15, 1.0, 100_000, s)
    assert again["equity_curve"] == run["equity_curve"]
    assert again["trade_pnls"] == run["trade_pnls"]


def test_different_seed_differs(s, run):
    other = simulator.simulate(150, 8, 0.15, 1.0, 100_000, s)
    assert other["equity_curve"] != run["equity_curve"]


def test_every_day_is_accounted_for(run):
    assert run["trades"] + run["skips"] + run["no_entry"] == run["days"] == 150
    assert len(run["equity_curve"]) == 151


def test_equity_is_start_plus_pnl(run):
    assert run["final_equity"] == pytest.approx(100_000 + sum(run["trade_pnls"]))
    assert run["equity_curve"][-1] == pytest.approx(run["final_equity"])


def test_risk_cap_respected(s, run):
    for rec in run["log"]:
        if rec["action"] == "trade":
            assert -rec["pnl"] <= rec["equity_before"] * s["RISK_PCT"] / 100 + 1e-6
            assert -rec["pnl"] <= rec["max_risk"] + 1e-6


def test_days_capped(s):
    assert simulator.simulate(10_000, 1, 0.15, 1.0, 100_000, s, step_minutes=30)["days"] == simulator.MAX_DAYS


def test_realized_breakeven_reported(run):
    expected = abs(run["avg_loss"]) / (run["avg_win"] + abs(run["avg_loss"]))
    assert run["realized_breakeven"] == pytest.approx(expected)


def test_exits_trigger_at_the_configured_levels(s, run):
    """Each exit is at the level that triggered it: TP closes cost <= TP x credit, SL closes cost >= SL x credit.

    A 3x-loosened stop or a 1.5x-loosened take-profit breaks one of these inequalities.
    """
    saw = set()
    for rec in run["log"]:
        if rec["action"] != "trade":
            continue
        saw.add(rec["reason"])
        if rec["reason"] == "take profit":
            assert rec["exit_cost"] <= s["TAKE_PROFIT"] * rec["credit"] + 1e-9
        elif rec["reason"] == "stop loss":
            assert rec["exit_cost"] >= s["STOP_LOSS"] * rec["credit"] - 1e-9
            # and the stop had not triggered one step earlier at a far lower level: losses overshoot, but not 3x
            assert rec["exit_cost"] < 3 * s["STOP_LOSS"] * rec["credit"]
    assert {"take profit", "stop loss"} <= saw


def test_win_rate_and_trades_consistent(run):
    assert run["wins"] + run["losses"] == run["trades"]
    assert run["win_rate"] == pytest.approx(run["wins"] / run["trades"])


def test_entry_never_below_min_credit(s, run):
    for rec in run["log"]:
        if rec["action"] == "trade":
            assert rec["credit"] >= s["MIN_CREDIT"] - 1e-9


def test_lower_realized_vol_helps_the_seller(s):
    """Sanity check on the model's direction: calmer markets than priced should beat wilder ones."""
    calm = simulator.simulate(200, 3, 0.15, 0.7, 100_000, s)
    wild = simulator.simulate(200, 3, 0.15, 1.4, 100_000, s)
    assert calm["total_pnl"] > wild["total_pnl"]


def test_histogram_counts_every_trade(run):
    assert sum(run["pnl_histogram"]["counts"]) == run["trades"]


def test_low_volatility_days_never_enter(s):
    """At 2% implied volatility the condor pays about $0.05, below the $0.20 minimum, so no day may trade.

    Added after mutation testing: with the min-credit check removed, test_entry_never_below_min_credit still passed
    because the fill price is floored at the minimum, which hid the violation, and at 15% volatility the credit is
    never below the minimum anyway.
    """
    result = simulator.simulate(40, 5, 0.02, 1.0, 100_000, s, step_minutes=5)
    assert result["trades"] == 0
    assert result["no_entry"] + result["skips"] == 40 and result["no_entry"] > 0
