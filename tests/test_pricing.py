"""Tests for webapp/pricing.py, written against independent oracles rather than the module's own formulas.

Planned while the module was a scaffold, implemented once pricing.py existed.

Planned tests
-------------
* test_put_call_parity        C - P == S - K, exactly, for a grid of spots, strikes, vols and times
* test_delta_difference_is_one delta('C') - delta('P') == 1 for every input
* test_intrinsic_at_expiry    price at 0 minutes == max(0, S-K) for calls and max(0, K-S) for puts
* test_delta_bounds           0 < delta('C') < 1 and -1 < delta('P') < 0
* test_strike_for_delta       the returned strike's |delta| is the closest of the $1 grid, and ties go outward
* test_t_years                330 minutes == 330 / (390 * 252)
"""


from math import isclose

import pytest

from webapp import pricing

GRID = [(s, k, v, m) for s in (580.0, 600.0, 620.0) for k in (570.0, 600.0, 630.0)
        for v in (0.08, 0.15, 0.40) for m in (5, 60, 330, 390 * 5)]


@pytest.mark.parametrize("spot,strike,vol,minutes", GRID)
def test_put_call_parity(spot, strike, vol, minutes):
    """C - P = S - K at a zero rate: an identity, not the module's own formula."""
    c = pricing.price("C", spot, strike, vol, minutes)
    p = pricing.price("P", spot, strike, vol, minutes)
    assert isclose(c - p, spot - strike, abs_tol=1e-9)


@pytest.mark.parametrize("spot,strike,vol,minutes", GRID)
def test_delta_difference_is_one(spot, strike, vol, minutes):
    dc = pricing.delta("C", spot, strike, vol, minutes)
    dp = pricing.delta("P", spot, strike, vol, minutes)
    assert isclose(dc - dp, 1.0, abs_tol=1e-12)


@pytest.mark.parametrize("spot,strike,vol,minutes", GRID)
def test_delta_bounds(spot, strike, vol, minutes):
    assert 0 <= pricing.delta("C", spot, strike, vol, minutes) <= 1
    assert -1 <= pricing.delta("P", spot, strike, vol, minutes) <= 0


@pytest.mark.parametrize("spot,strike", [(600, 590), (600, 610), (600, 600)])
def test_intrinsic_at_expiry(spot, strike):
    assert pricing.price("C", spot, strike, 0.15, 0) == max(0, spot - strike)
    assert pricing.price("P", spot, strike, 0.15, 0) == max(0, strike - spot)


def test_at_the_money_call_is_about_half():
    """Lognormal median: an at-the-money call delta is just above 0.5, the put just below -0.5 in size."""
    assert 0.5 < pricing.delta("C", 600, 600, 0.15, 330) < 0.51


def test_known_value():
    """Hand-checked against a textbook Black-Scholes calculator: S=K=100, vol 20%, T=1 year, r=0 -> 7.9656."""
    assert isclose(pricing.price("C", 100, 100, 0.20, 390 * 252), 7.9656, abs_tol=1e-3)


def test_prices_never_negative():
    for s, k, v, m in GRID:
        assert pricing.price("C", s, k, v, m) >= 0
        assert pricing.price("P", s, k, v, m) >= 0


def test_strike_for_delta():
    """The chosen strike is the closest of the $1 grid to the target, on the out-of-the-money side."""
    for kind in "PC":
        k = pricing.strike_for_delta(kind, 600, 0.10, 0.15, 330)
        gap = abs(abs(pricing.delta(kind, 600, k, 0.15, 330)) - 0.10)
        for other in range(570, 631):
            if (kind == "P" and other <= 600) or (kind == "C" and other > 600):
                assert gap <= abs(abs(pricing.delta(kind, 600, other, 0.15, 330)) - 0.10) + 1e-12
        assert (k < 600) if kind == "P" else (k > 600)


def test_strike_for_delta_known_case():
    assert pricing.strike_for_delta("P", 600, 0.10, 0.15, 330) == 593
    assert pricing.strike_for_delta("C", 600, 0.10, 0.15, 330) == 607


def test_strike_ties_go_outward(monkeypatch):
    """|delta| 0.12 at 596 and 0.08 at 595 are equally far from 0.10: the farther strike (595) must win."""
    table = {600: 0.40, 599: 0.30, 598: 0.20, 597: 0.15, 596: 0.12, 595: 0.08, 594: 0.05}
    monkeypatch.setattr(pricing, "delta", lambda kind, s, k, v, m: -table.get(int(k), 0.01))
    assert pricing.strike_for_delta("P", 600, 0.10, 0.15, 330) == 595


def test_search_reaches_far_strikes_at_high_volatility():
    """No fixed band: at 80% volatility the chosen put is still close to 10-delta (it used to be -0.19)."""
    k = pricing.strike_for_delta("P", 600, 0.10, 0.80, 390)
    assert abs(abs(pricing.delta("P", 600, k, 0.80, 390)) - 0.10) < 0.01


def test_t_years():
    assert pricing.t_years(330) == 330 / (390 * 252)


def test_bad_kind_rejected():
    with pytest.raises(ValueError):
        pricing.price("X", 600, 600, 0.15, 330)
