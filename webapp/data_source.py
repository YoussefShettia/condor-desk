"""Read-only data sources: demo (simulated) and live (Alpaca paper account).

Both expose the same small interface so routes don't care which is in use::

    source = build(app.config)
    source.journal()      -> list[dict] rows from the bot's journal format
    source.account()      -> dict: equity, buying_power, number
    source.position()     -> dict | None: today's open position
    source.clock()        -> dict: is_open, minutes_to_close
    source.snapshot()     -> dict: SPY price, prev close, iv

Rules
-----
* Demo is the default: no keys, no network, deterministic output.
* Live is **read-only**. Nothing here may import order classes or call submit/cancel/replace/close (CLAUDE.md
  rule 1; ``tests/test_safety.py`` scans this file).
* Every live failure becomes ``SourceError`` so the page shows a banner instead of a 500 (NFR-4).
* ``alpaca-py`` is imported lazily inside the live class, so demo mode works without it installed.
"""

from __future__ import annotations


class SourceError(RuntimeError):
    """A data source could not answer. Pages render this as a banner, never as a stack trace."""


class DemoSource:
    """Deterministic simulated journal and account. Works with no keys and no network."""

    def journal(self) -> list[dict]:
        raise NotImplementedError

    def account(self) -> dict:
        raise NotImplementedError

    def position(self) -> dict | None:
        raise NotImplementedError

    def clock(self) -> dict:
        raise NotImplementedError

    def snapshot(self) -> dict:
        raise NotImplementedError


class AlpacaSource:
    """Read-only view of the Alpaca paper account.

    Only read endpoints: account, positions, clock and a SPY snapshot. Constructed from ``ALPACA_API_KEY`` and
    ``ALPACA_SECRET_KEY`` in ``.env``; refuses anything that is not a paper account.
    """

    def __init__(self, journal_path: str) -> None:
        self.journal_path = journal_path
        # TODO: lazily import alpaca-py here, build read-only clients, verify ALPACA_PAPER=true.

    def journal(self) -> list[dict]:
        raise NotImplementedError

    def account(self) -> dict:
        raise NotImplementedError

    def position(self) -> dict | None:
        raise NotImplementedError

    def clock(self) -> dict:
        raise NotImplementedError

    def snapshot(self) -> dict:
        raise NotImplementedError


def build(config: dict):
    """Return the source for ``config['MODE']`` ('demo' or 'live'). Default to demo."""
    raise NotImplementedError
