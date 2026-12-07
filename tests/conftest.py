"""Shared fixtures.

Every test that touches HTTP uses ``client``, which points the app at temporary files so the real journal and
settings are never read or written.

SCAFFOLD: the fixtures are in place; the test modules are skipped until the service modules are implemented.
"""

from __future__ import annotations

import pytest


@pytest.fixture()
def app(tmp_path):
    """An app in demo mode, with settings and journal paths inside ``tmp_path``."""
    from webapp import create_app

    return create_app(
        {
            "TESTING": True,
            "MODE": "demo",
            "SETTINGS_PATH": str(tmp_path / "strategy_settings.json"),
            "JOURNAL_PATH": str(tmp_path / "trades.csv"),
        }
    )


@pytest.fixture()
def client(app):
    """Flask test client for the app above."""
    return app.test_client()


@pytest.fixture()
def journal_rows():
    """A few journal rows covering open, close (win and loss) and skip, for analytics tests."""
    return [
        {"time": "2026-11-02T10:31", "action": "open", "reason": "entry window", "contracts": 9,
         "strikes": "590/595P 606/611C", "price": 0.42, "spy": 600.10, "pnl": None},
        {"time": "2026-11-02T15:10", "action": "close", "reason": "end of day", "contracts": 9,
         "strikes": "590/595P 606/611C", "price": 0.20, "spy": 601.40, "pnl": 198.0},
        {"time": "2026-11-03T10:05", "action": "skip", "reason": "SPY has moved +1.4%", "contracts": 0,
         "strikes": "", "price": None, "spy": 607.90, "pnl": None},
        {"time": "2026-11-04T15:10", "action": "close", "reason": "stop loss", "contracts": 10,
         "strikes": "588/593P 607/612C", "price": 0.86, "spy": 606.30, "pnl": -440.0},
    ]
