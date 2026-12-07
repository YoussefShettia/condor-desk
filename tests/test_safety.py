"""The rule that keeps this project from losing money, enforced by a source scan.

CLAUDE.md rule 1: the web app must never place, replace or cancel orders. Documentation alone would erode over
time; this test is what makes the rule hold in every later AI session.

SCAFFOLD: the scan itself can be written now — it only reads files and does not depend on the service modules.
Unskip by deleting ``pytestmark`` and implementing ``_scan``.

Planned tests
-------------
* test_webapp_has_no_order_calls   no ``submit_order``, ``cancel_order``, ``replace_order``, ``close_position``
                                   and no ``alpaca.trading.requests`` order-class import anywhere under webapp/
"""

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: implement the source scan")


def _scan(package_path) -> list[str]:
    """Return 'file:line: text' for every forbidden order-related token under ``package_path``.

    TODO: walk *.py files, strip comments and docstrings, and match the forbidden names above.
    """
    raise NotImplementedError
