"""Black-Scholes pricing for the planner and simulator. Pure functions, standard library only.

No Flask, no network, no file I/O (CLAUDE.md rule 5), so every function here is unit-testable in milliseconds and
the same code could be reused by the bot's `report.py`.

SCAFFOLD: signatures and contracts only.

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


def price(kind: str, spot: float, strike: float, vol: float, minutes: float) -> float:
    """Black-Scholes price of one call ('C') or put ('P') share at a zero rate.

    TODO: implement ``d1 = (ln(S/K) + vol²T/2) / (vol√T)``, ``d2 = d1 − vol√T``, then
    ``C = S·N(d1) − K·N(d2)`` and ``P = K·N(−d2) − S·N(−d1)``.
    """
    raise NotImplementedError


def delta(kind: str, spot: float, strike: float, vol: float, minutes: float) -> float:
    """Black-Scholes delta. Calls are positive, puts negative.

    TODO: implement. ``delta('C') − delta('P') == 1`` must hold for every input; a test checks it.
    """
    raise NotImplementedError


def strike_for_delta(kind: str, spot: float, target_delta: float, vol: float, minutes: float) -> float:
    """Search $1 strikes for the one whose |delta| is closest to ``target_delta``.

    TODO: implement. Search a band around the spot (say ±25 strikes), keep the closest, and break ties toward the
    strike further from the spot so a tie never shrinks the condor.
    """
    raise NotImplementedError
