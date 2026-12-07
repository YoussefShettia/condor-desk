"""The rule that keeps this project from losing money, enforced by a source scan.

CLAUDE.md rule 1: the web app must never place, replace or cancel orders. Documentation alone would erode over
time; this test is what makes the rule hold in every later AI session.

Tests
-----
* test_webapp_has_no_order_calls   no ``submit_order``, ``cancel_order``, ``replace_order``, ``close_position``
                                   and no ``alpaca.trading.requests`` order-class import anywhere under webapp/
* test_scan_catches_a_planted_call the scanner itself is tested: a planted call is found, a mention in a
                                   comment or docstring is not
"""

import io
import os
import re
import tokenize

WEBAPP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp")

FORBIDDEN = re.compile(
    r"submit_order|cancel_order|cancel_orders|replace_order|close_position|close_all_positions"
    r"|alpaca\.trading\.requests|MarketOrderRequest|LimitOrderRequest|StopOrderRequest"
)


def _code_only(source: str) -> list[tuple[int, str]]:
    """(line number, code) with comments and docstrings/strings removed, using the tokenizer, not regexes."""
    kept: dict[int, list[str]] = {}
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type in (tokenize.COMMENT, tokenize.STRING):
            continue
        if tok.type == tokenize.NAME or tok.type == tokenize.OP:
            kept.setdefault(tok.start[0], []).append(tok.string)
    return [(line, "".join(parts)) for line, parts in sorted(kept.items())]


def _scan(package_path) -> list[str]:
    """Return 'file:line: text' for every forbidden order-related token under ``package_path``."""
    hits = []
    for root, _dirs, files in os.walk(package_path):
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(root, name)
            with open(path, encoding="utf-8") as fh:
                for line, code in _code_only(fh.read()):
                    if FORBIDDEN.search(code):
                        hits.append(f"{os.path.relpath(path, package_path)}:{line}: {code}")
    return hits


def test_webapp_has_no_order_calls():
    assert _scan(WEBAPP) == []


def test_scan_catches_a_planted_call(tmp_path):
    (tmp_path / "ok.py").write_text('"""Never call submit_order here."""\n# cancel_order is banned\nx = 1\n')
    assert _scan(tmp_path) == []
    (tmp_path / "bad.py").write_text("def f(client):\n    client.submit_order(order)\n")
    (tmp_path / "bad2.py").write_text("from alpaca.trading.requests import MarketOrderRequest\n")
    hits = _scan(tmp_path)
    assert len(hits) == 2 and any("bad.py:2" in h for h in hits)
