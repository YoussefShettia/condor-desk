"""Tests for webapp/planner.py: the module that must agree with the bot.

Planned while the module was a scaffold, implemented once planner.py existed.

Planned tests
-------------
* test_fr7_sizes_from_worst_accepted_credit   size(102_000, 5, 0.30, 5, 50) == 10; a 0.40 credit would give 11
* test_fr7_respects_max_contracts             a huge equity still caps at MAX_CONTRACTS
* test_fr7_zero_when_budget_too_small         equity too small returns 0, never a negative or fractional size
* test_fr9_breakeven_win_rate                 (TP 0.5, SL 2.0) == 2/3; formula, not a hard-coded table
* test_us4_legs_in_order                      buy put < sell put < sell call < buy call, each delta on the right side
* test_us4_credit_matches_legs                credit == sum of short prices - sum of long prices
* test_fr8_skips_on_move_gate                 prev_close 588 with spot 600 gives "moved +2.04%"
* test_fr8_skips_below_min_credit             low vol/time produces a skip reason
* test_us5_payoff_endpoints                   at spot +/- far the P&L is exactly width - credit
* test_plan_still_returned_when_skipped       the skip reason and the plan are both present
"""


from math import isclose

import pytest

import strategy_settings
from webapp import planner


@pytest.fixture()
def s():
    return strategy_settings.defaults()


def test_fr7_sizes_from_worst_accepted_credit():
    """Worked by hand: 5% of $102,000 is $5,100.
    Worst credit 0.30 -> risk per contract (5 - 0.30) x 100 = $470 -> 5,100 / 470 = 10.85 -> 10.
    Sizing from the best credit 0.40 instead -> $460 -> 11.09 -> 11, which is the mutation this pins.
    (The scaffold's docstring claimed size(102_000, 5, 0.40, 5, 50) == 10; that arithmetic is wrong, it is 11.)
    """
    assert planner.size(102_000, 5, 0.30, 5, 50) == 10
    assert planner.size(102_000, 5, 0.40, 5, 50) == 11


def test_fr7_plan_uses_worst_credit_not_mid(s):
    """Equity chosen so the mid credit would allow 11 contracts and the worst credit only 10."""
    plan = planner.plan_condor(600, 598.5, 0.15, 330, 101_500, s)
    assert plan.worst_credit < plan.credit
    by_worst = int(101_500 * 0.05 // ((5 - plan.worst_credit) * 100))
    by_mid = int(101_500 * 0.05 // ((5 - plan.credit) * 100))
    assert (by_worst, by_mid) == (10, 11)
    assert plan.contracts == 10


def test_fr7_respects_max_contracts():
    assert planner.size(50_000_000, 5, 0.40, 5, 50) == 50


def test_fr7_zero_when_budget_too_small():
    assert planner.size(5_000, 5, 0.40, 5, 50) == 0
    assert planner.size(0, 5, 0.40, 5, 50) == 0
    assert planner.size(100_000, 5, 5.0, 5, 50) == 0


def test_fr9_breakeven_win_rate():
    assert isclose(planner.breakeven_win_rate(0.5, 2.0), 2 / 3)
    # TP 0.4 keeps 60% of the credit; SL 3 loses 2x: 2 / (0.6 + 2)
    assert isclose(planner.breakeven_win_rate(0.4, 3.0), 2 / 2.6)


def test_us4_legs_in_order(s):
    plan = planner.plan_condor(600, 598.5, 0.15, 330, 100_000, s)
    strikes = [leg.strike for leg in plan.legs]
    assert strikes == sorted(strikes)
    assert [(l.action, l.kind) for l in plan.legs] == [("buy", "P"), ("sell", "P"), ("sell", "C"), ("buy", "C")]
    assert all(l.delta < 0 for l in plan.legs if l.kind == "P")
    assert all(l.delta > 0 for l in plan.legs if l.kind == "C")
    assert strikes[1] - strikes[0] == s["WING_WIDTH"] == strikes[3] - strikes[2]


def test_us4_default_plan_matches_spec(s):
    """docs/05-testing.md M4: 588/593P 607/612C, 10 contracts, max loss under 5% of equity."""
    plan = planner.plan_condor(600, 598.5, 0.15, 330, 100_000, s)
    assert plan.would_trade
    assert [l.strike for l in plan.legs] == [588, 593, 607, 612]
    assert plan.contracts == 10
    assert plan.risk_dollars <= 5_000


def test_us4_credit_matches_legs(s):
    plan = planner.plan_condor(600, 598.5, 0.15, 330, 100_000, s)
    expected = sum(l.price for l in plan.legs if l.action == "sell") - sum(l.price for l in plan.legs if l.action == "buy")
    assert isclose(plan.credit, expected)


def test_fr8_skips_on_move_gate(s):
    plan = planner.plan_condor(600, 588, 0.15, 330, 100_000, s)
    assert not plan.would_trade
    assert "moved +2.04%" in plan.skip_reason


def test_fr8_skips_below_min_credit(s):
    """At 2% volatility the 10-delta strikes crowd the spot and the condor pays about $0.05.

    (A first version of this test used 5% volatility and failed: strikes chosen by delta move closer as volatility
    falls, so the credit stays near $0.22. The test's assumption was wrong, not the planner.)
    """
    plan = planner.plan_condor(600, 598.5, 0.02, 330, 100_000, s)
    assert not plan.would_trade
    assert "below the $0.20 minimum" in plan.skip_reason
    assert plan.contracts == 0


def test_fr8_skips_when_account_too_small(s):
    plan = planner.plan_condor(600, 598.5, 0.15, 330, 5_000, s)
    assert not plan.would_trade
    assert "Account too small" in plan.skip_reason


def test_skips_outside_entry_window(s):
    plan = planner.plan_condor(600, 598.5, 0.15, 120, 100_000, s)
    assert not plan.would_trade
    assert "entry window" in plan.skip_reason


def test_us5_payoff_endpoints(s):
    plan = planner.plan_condor(600, 598.5, 0.15, 330, 100_000, s)
    loss = (plan.width - plan.credit) * 100
    assert isclose(planner.payoff_at_expiry(plan.legs, plan.credit, 400), -loss, abs_tol=1e-9)
    assert isclose(planner.payoff_at_expiry(plan.legs, plan.credit, 800), -loss, abs_tol=1e-9)
    assert isclose(planner.payoff_at_expiry(plan.legs, plan.credit, 600), plan.credit * 100, abs_tol=1e-9)
    for be in plan.breakevens:
        assert isclose(planner.payoff_at_expiry(plan.legs, plan.credit, be), 0.0, abs_tol=1e-9)


def test_plan_still_returned_when_skipped(s):
    plan = planner.plan_condor(600, 588, 0.15, 330, 100_000, s)
    assert plan.skip_reason and len(plan.legs) == 4 and plan.credit > 0


def test_ladder_never_below_min_credit():
    assert planner.ladder(0.21, 0.20) == [0.21, 0.20, 0.20]
    assert planner.ladder(0.50, 0.20) == [0.50, 0.48, 0.46]


def test_prob_inside_is_a_probability(s):
    plan = planner.plan_condor(600, 598.5, 0.15, 330, 100_000, s)
    assert 0.7 < plan.prob_inside < 0.9
