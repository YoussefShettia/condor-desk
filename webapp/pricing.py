"""Black-Scholes pricing for the planner and simulator. Pure functions, standard library only.

No Flask, no network, no file I/O (CLAUDE.md rule 5), so every function here is unit-testable in milliseconds and
the same code could be reused by the bot's `report.py`.

Conventions
-----------
* Prices are per share, in dollars. A contract is 100 shares.
* ``minutes`` is time to expiry; turn it into trading years with ``t_years``.
* Volatility is annualised and expressed as a decimal (0.15, not 15).
* The risk-free rate is treated as 0 everywhere, which keeps put-call parity exact.
"""

from __future__ import annotations

from math import erf, log, sqrt

TRADING_MINUTES_PER_YEAR = 390 * 252


def norm_cdf(x: float) -> float:
    """Standard normal CDF, via ``math.erf`` so no SciPy is needed."""
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))


def t_years(minutes: float) -> float:
    """Minutes to expiry as a fraction of a trading year: ``minutes / (390 * 252)``."""
    return minutes / TRADING_MINUTES_PER_YEAR


def _d1_d2(spot: float, strike: float, vol: float, minutes: float) -> tuple[float, float]:
    t = t_years(minutes)
    sd = vol * sqrt(t)
    d1 = (log(spot / strike) + 0.5 * sd * sd) / sd
    return d1, d1 - sd


def _expired(minutes: float, vol: float) -> bool:
    """At or past expiry, or with no volatility, an option is worth its intrinsic value."""
    return minutes <= 0 or vol <= 0


def price(kind: str, spot: float, strike: float, vol: float, minutes: float) -> float:
    """Black-Scholes price of one call ('C') or put ('P') share at a zero rate.

    ``d1 = (ln(S/K) + vol²T/2) / (vol√T)``, ``d2 = d1 − vol√T``,
    ``C = S·N(d1) − K·N(d2)`` and ``P = K·N(−d2) − S·N(−d1)``.
    """
    kind = kind.upper()
    if kind not in ("C", "P"):
        raise ValueError(f"kind must be 'C' or 'P', not {kind!r}")
    if _expired(minutes, vol):
        return max(0.0, spot - strike) if kind == "C" else max(0.0, strike - spot)
    d1, d2 = _d1_d2(spot, strike, vol, minutes)
    if kind == "C":
        value = spot * norm_cdf(d1) - strike * norm_cdf(d2)
    else:
        value = strike * norm_cdf(-d2) - spot * norm_cdf(-d1)
    # Far out of the money the two terms cancel to about 1e-14 and float error can leave a tiny negative price.
    return max(0.0, value)


def delta(kind: str, spot: float, strike: float, vol: float, minutes: float) -> float:
    """Black-Scholes delta. Calls are positive, puts negative; ``delta('C') − delta('P') == 1``."""
    kind = kind.upper()
    if kind not in ("C", "P"):
        raise ValueError(f"kind must be 'C' or 'P', not {kind!r}")
    if _expired(minutes, vol):
        call = 1.0 if spot > strike else 0.0
    else:
        call = norm_cdf(_d1_d2(spot, strike, vol, minutes)[0])
    return call if kind == "C" else call - 1.0


def prob_above(spot: float, strike: float, vol: float, minutes: float) -> float:
    """Risk-neutral probability that SPY finishes above ``strike`` (lognormal, zero rate): N(d2)."""
    if _expired(minutes, vol):
        return 1.0 if spot > strike else 0.0
    return norm_cdf(_d1_d2(spot, strike, vol, minutes)[1])


def strike_for_delta(kind: str, spot: float, target_delta: float, vol: float, minutes: float,
                     max_steps: int = 2000) -> float:
    """Search $1 strikes for the one whose |delta| is closest to ``target_delta``.

    Only out-of-the-money strikes are searched (puts below the spot, calls above), walking outward from the spot
    until |delta| has fallen below the target, so the search reaches far enough at any volatility. (A fixed ±25
    band used to stop short: at 80% volatility the "10-delta" put came back with delta −0.19.) Put strikes never go
    below $1. Ties go to the strike further from the spot, so a tie never shrinks the condor.
    """
    kind = kind.upper()
    base = int(spot)
    step = -1 if kind == "P" else 1
    strike = float(base if kind == "P" else base + 1)
    best = None
    best_gap = None
    for _ in range(max_steps):
        if strike < 1:
            break
        size = abs(delta(kind, spot, strike, vol, minutes))
        gap = abs(size - target_delta)
        if best_gap is None or gap <= best_gap + 1e-12:
            best, best_gap = strike, gap
        if size < target_delta:  # |delta| only shrinks further out, so nothing beyond can be closer
            break
        strike += step
    return best if best is not None else 1.0
