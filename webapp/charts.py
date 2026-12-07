"""Charts as SVG strings, built on the server.

Why not a chart library: no third-party script means a strict CSP holds and demo mode works offline, and the
output is a string a test can assert on (architecture.md, decision D3).

Safety: every string this module embeds in the SVG must go through ``escape()``. Templates mark the result
``|safe``, which is only safe because of that.
"""

from __future__ import annotations

from html import escape

PAD_L, PAD_R, PAD_T, PAD_B = 64, 12, 12, 28


def _fmt(value: float) -> str:
    """Short axis label: $1.2k, -$350, 0."""
    sign = "-" if value < 0 else ""
    v = abs(value)
    if v >= 1_000_000:
        return f"{sign}${v / 1_000_000:.1f}M"
    if v >= 1_000:
        return f"{sign}${v / 1_000:.1f}k"
    return f"{sign}${v:.0f}"


def _ticks(lo: float, hi: float, n: int = 4) -> list[float]:
    if hi == lo:
        return [lo]
    return [lo + (hi - lo) * i / n for i in range(n + 1)]


def _frame(width: int, height: int, label: str) -> list[str]:
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" class="chart" role="img" '
            f'aria-label="{escape(label)}" preserveAspectRatio="xMidYMid meet">',
            f'<title>{escape(label)}</title>']


def _empty(width: int, height: int, label: str, message: str) -> str:
    parts = _frame(width, height, label)
    parts.append(f'<text x="{width / 2}" y="{height / 2}" class="axis" text-anchor="middle">{escape(message)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _scale(lo: float, hi: float, a: float, b: float):
    span = (hi - lo) or 1.0
    return lambda v: a + (v - lo) / span * (b - a)


def _grid(parts, y, ys, width, fmt=_fmt):
    for t in ys:
        yy = y(t)
        parts.append(f'<line x1="{PAD_L}" x2="{width - PAD_R}" y1="{yy:.1f}" y2="{yy:.1f}" class="grid"/>')
        parts.append(f'<text x="{PAD_L - 6}" y="{yy + 4:.1f}" class="axis" text-anchor="end">{escape(fmt(t))}</text>')


def line_chart(points: list[float], width: int = 640, height: int = 200, zero_line: bool = False,
               label: str = "Line chart", x_unit: str = "days") -> str:
    """A line chart in SVG. Emphasise the zero line when ``zero_line`` is set (P&L charts).

    Returns an ``<svg>`` element with a ``viewBox`` so it scales, a light grid, and axis labels in the gutter.
    """
    pts = [float(p) for p in points if p is not None]
    if len(pts) < 2:
        return _empty(width, height, label, "Not enough data yet")
    lo, hi = min(pts), max(pts)
    if zero_line:
        lo, hi = min(lo, 0.0), max(hi, 0.0)
    if hi == lo:
        hi, lo = hi + 1, lo - 1
    x = _scale(0, len(pts) - 1, PAD_L, width - PAD_R)
    y = _scale(lo, hi, height - PAD_B, PAD_T)
    parts = _frame(width, height, label)
    _grid(parts, y, _ticks(lo, hi), width)
    if zero_line and lo <= 0 <= hi:
        parts.append(f'<line x1="{PAD_L}" x2="{width - PAD_R}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="zero"/>')
    path = " ".join(f"{'M' if i == 0 else 'L'}{x(i):.1f},{y(v):.1f}" for i, v in enumerate(pts))
    parts.append(f'<path d="{path}" class="series"/>')
    parts.append(f'<text x="{PAD_L}" y="{height - 6}" class="axis">start</text>')
    parts.append(f'<text x="{width - PAD_R}" y="{height - 6}" class="axis" text-anchor="end">'
                 f'{len(pts) - 1} {escape(x_unit)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def payoff_chart(payoff: list[tuple[float, float]], breakevens: tuple[float, float], spot: float,
                 width: int = 640, height: int = 240) -> str:
    """Payoff at expiry, with the breakevens and the current spot marked.

    ``payoff`` is a list of ``(spy_price, pnl_per_contract)`` points.
    """
    label = "Payoff at expiry per contract"
    if len(payoff) < 2:
        return _empty(width, height, label, "No plan to draw")
    xs = [p[0] for p in payoff]
    ys = [p[1] for p in payoff]
    lo, hi = min(min(ys), 0.0), max(max(ys), 0.0)
    if hi == lo:
        hi += 1
    x = _scale(min(xs), max(xs), PAD_L, width - PAD_R)
    y = _scale(lo, hi, height - PAD_B, PAD_T)
    parts = _frame(width, height, label)
    _grid(parts, y, _ticks(lo, hi), width)
    parts.append(f'<line x1="{PAD_L}" x2="{width - PAD_R}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="zero"/>')
    path = " ".join(f"{'M' if i == 0 else 'L'}{x(a):.1f},{y(b):.1f}" for i, (a, b) in enumerate(payoff))
    parts.append(f'<path d="{path}" class="series"/>')
    for be in breakevens:
        if min(xs) <= be <= max(xs):
            parts.append(f'<line x1="{x(be):.1f}" x2="{x(be):.1f}" y1="{PAD_T}" y2="{height - PAD_B}" class="marker"/>')
            parts.append(f'<text x="{x(be):.1f}" y="{height - 6}" class="axis" text-anchor="middle">'
                         f'{escape(f"{be:.2f}")}</text>')
    if min(xs) <= spot <= max(xs):
        parts.append(f'<line x1="{x(spot):.1f}" x2="{x(spot):.1f}" y1="{PAD_T}" y2="{height - PAD_B}" class="spot"/>')
        parts.append(f'<text x="{x(spot) + 4:.1f}" y="{PAD_T + 12}" class="axis">{escape(f"SPY {spot:.2f}")}</text>')
    parts.append("</svg>")
    return "".join(parts)


def histogram(values: list[float], bins: int = 21, width: int = 640, height: int = 180) -> str:
    """A P&L histogram for the simulator results. Losing bins and winning bins get different classes."""
    label = "Distribution of trade P&L"
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return _empty(width, height, label, "No trades to show")
    lo, hi = min(vals), max(vals)
    if hi == lo:
        hi = lo + 1
    step = (hi - lo) / bins
    counts = [0] * bins
    for v in vals:
        counts[min(bins - 1, int((v - lo) / step))] += 1
    top = max(counts)
    x = _scale(lo, hi, PAD_L, width - PAD_R)
    y = _scale(0, top, height - PAD_B, PAD_T)
    parts = _frame(width, height, label)
    _grid(parts, y, _ticks(0, top, 2), width, fmt=lambda t: f"{t:.0f}")
    for i, c in enumerate(counts):
        if not c:
            continue
        left = lo + i * step
        cls = "bar down" if left + step / 2 < 0 else "bar up"
        x0, x1 = x(left) + 1, x(left + step) - 1
        parts.append(f'<rect x="{x0:.1f}" y="{y(c):.1f}" width="{max(1.0, x1 - x0):.1f}" '
                     f'height="{(height - PAD_B) - y(c):.1f}" class="{cls}"><title>{escape(_fmt(left))} to '
                     f'{escape(_fmt(left + step))}: {c}</title></rect>')
    parts.append(f'<text x="{PAD_L}" y="{height - 6}" class="axis">{escape(_fmt(lo))}</text>')
    parts.append(f'<text x="{width - PAD_R}" y="{height - 6}" class="axis" text-anchor="end">{escape(_fmt(hi))}</text>')
    parts.append("</svg>")
    return "".join(parts)


