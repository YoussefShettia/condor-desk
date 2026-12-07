"""Charts as SVG strings, built on the server.

Why not a chart library: no third-party script means a strict CSP holds and demo mode works offline, and the
output is a string a test can assert on (architecture.md, decision D3).

SCAFFOLD: signatures and contract.

Safety: every string this module embeds in the SVG must go through ``escape()``. Templates mark the result
``|safe``, which is only safe because of that.
"""

from __future__ import annotations

from html import escape


def line_chart(points: list[float], width: int = 640, height: int = 200, zero_line: bool = False) -> str:
    """A line chart in SVG. Emphasise the zero line when ``zero_line`` is set (P&L charts).

    Returns an ``<svg>`` element with a ``viewBox`` so it scales, a light grid, and axis labels in the gutter.

    TODO: implement.
    """
    raise NotImplementedError


def payoff_chart(payoff: list[tuple[float, float]], breakevens: tuple[float, float], spot: float) -> str:
    """Payoff at expiry, with the breakevens and the current spot marked.

    ``payoff`` is a list of ``(spy_price, pnl_per_contract)`` points.

    TODO: implement.
    """
    raise NotImplementedError


def histogram(values: list[float], bins: int = 21, width: int = 640, height: int = 180) -> str:
    """A P&L histogram for the simulator results.

    TODO: implement.
    """
    raise NotImplementedError
