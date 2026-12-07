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

import csv
import os
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache

JOURNAL_FIELDS = ("time", "action", "reason", "contracts", "strikes", "price", "spy", "pnl", "deltas", "iv",
                  "order_ids")
DEMO_SEED = 7
DEMO_DAYS = 120
DEMO_END = date(2026, 12, 4)
DEMO_START_EQUITY = 100_000.0


class SourceError(RuntimeError):
    """A data source could not answer. Pages render this as a banner, never as a stack trace."""


def _eastern_now() -> datetime:
    """Current New York time. Falls back to a fixed UTC-5 if the tz database is missing (common on Windows)."""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("America/New_York"))
    except Exception:  # noqa: BLE001
        return datetime.now(timezone(timedelta(hours=-5)))


def market_clock(now: datetime) -> dict:
    """Regular-session clock for ``now`` (no holiday calendar): 9:30–16:00 ET on weekdays."""
    opens = now.replace(hour=9, minute=30, second=0, microsecond=0)
    closes = now.replace(hour=16, minute=0, second=0, microsecond=0)
    is_open = now.weekday() < 5 and opens <= now < closes
    return {
        "is_open": is_open,
        "minutes_to_close": int((closes - now).total_seconds() // 60) if is_open else 0,
        "minutes_since_open": int((now - opens).total_seconds() // 60) if is_open else 0,
        "now": now.strftime("%Y-%m-%d %H:%M"),
    }


def _business_days(end: date, count: int) -> list[date]:
    days: list[date] = []
    d = end
    while len(days) < count:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    return list(reversed(days))


@lru_cache(maxsize=1)
def _demo_rows() -> tuple:
    """Deterministic journal built from the simulator, so demo trades follow the same rules as the bot."""
    import strategy_settings

    from . import simulator

    result = simulator.simulate(DEMO_DAYS, DEMO_SEED, 0.15, 1.0, DEMO_START_EQUITY, strategy_settings.defaults())
    rows = []
    for day, rec in zip(_business_days(DEMO_END, DEMO_DAYS), result["log"]):
        stamp = day.isoformat()
        if rec["action"] == "trade":
            opened = 570 + rec.get("minute_open", 30)  # 9:30 = 570 minutes after midnight
            closed = 570 + rec.get("minute_close", 340)
            rows.append({"time": f"{stamp}T{opened // 60:02d}:{opened % 60:02d}", "action": "open",
                         "reason": "entry window", "contracts": rec["contracts"], "strikes": rec["strikes"],
                         "price": round(rec["credit"], 2), "spy": round(rec["spy_entry"], 2), "pnl": None,
                         "deltas": "", "iv": 0.15, "order_ids": ""})
            rows.append({"time": f"{stamp}T{closed // 60:02d}:{closed % 60:02d}", "action": "close",
                         "reason": rec["reason"], "contracts": rec["contracts"], "strikes": rec["strikes"],
                         "price": round(rec["exit_cost"], 2), "spy": round(rec["spy_exit"], 2),
                         "pnl": round(rec["pnl"], 2), "deltas": "", "iv": 0.15, "order_ids": ""})
        elif rec["action"] == "skip":
            rows.append({"time": f"{stamp}T10:00", "action": "skip", "reason": rec["reason"], "contracts": 0,
                         "strikes": "", "price": None, "spy": round(rec["spy_entry"], 2) if rec["spy_entry"] else None,
                         "pnl": None, "deltas": "", "iv": 0.15, "order_ids": ""})
    return tuple(rows)


class DemoSource:
    """Deterministic simulated journal and account. Works with no keys and no network."""

    mode = "demo"

    def journal(self) -> list[dict]:
        return [dict(r) for r in _demo_rows()]

    def account(self) -> dict:
        total = sum(r["pnl"] for r in _demo_rows() if r["action"] == "close" and r["pnl"] is not None)
        equity = DEMO_START_EQUITY + total
        return {"equity": equity, "buying_power": equity * 2, "number": "DEMO-0000", "start_equity": DEMO_START_EQUITY}

    def position(self) -> dict | None:
        return None

    def clock(self) -> dict:
        return market_clock(_eastern_now())

    def snapshot(self) -> dict:
        return {"price": 600.00, "prev_close": 598.50, "iv": 0.15}


def read_journal(path: str) -> list[dict]:
    """Rows from the bot's CSV journal; a missing file is an empty journal, not an error."""
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return [dict(row) for row in csv.DictReader(fh)]
    except FileNotFoundError:
        return []
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        raise SourceError(f"Could not read the journal: {exc.__class__.__name__}") from exc


def _occ_parts(symbol: str) -> tuple[str, float]:
    """('P', 590.0) from an OCC option symbol like SPY261204P00590000."""
    kind = symbol[-9]
    return kind, int(symbol[-8:]) / 1000


class AlpacaSource:
    """Read-only view of the Alpaca paper account.

    Only read endpoints: account, positions, clock and a SPY snapshot. Constructed from ``ALPACA_API_KEY`` and
    ``ALPACA_SECRET_KEY`` in ``.env``; refuses anything that is not a paper account. Tests pass ``clients`` to
    use fakes instead of the network.
    """

    mode = "live"

    def __init__(self, journal_path: str, clients: tuple | None = None) -> None:
        self.journal_path = journal_path
        if clients is not None:
            self.trading, self.data = clients
            return
        try:
            from dotenv import load_dotenv

            load_dotenv()
        except ImportError:
            pass
        if os.environ.get("ALPACA_PAPER", "").strip().lower() != "true":
            raise SourceError("Live mode needs ALPACA_PAPER=true in .env. Condor Desk only reads paper accounts.")
        key = os.environ.get("ALPACA_API_KEY")
        secret = os.environ.get("ALPACA_SECRET_KEY")
        if not key or not secret:
            raise SourceError("Live mode needs ALPACA_API_KEY and ALPACA_SECRET_KEY in .env.")
        try:
            from alpaca.data.historical import StockHistoricalDataClient
            from alpaca.trading.client import TradingClient
        except ImportError as exc:
            raise SourceError("Live mode needs alpaca-py: pip install -r requirements.txt") from exc
        self.trading = TradingClient(key, secret, paper=True)
        self.data = StockHistoricalDataClient(key, secret)

    def _call(self, what: str, client_name: str, method: str, *args):
        """Call a read method; any failure, including a missing client or method, becomes SourceError."""
        try:
            return getattr(getattr(self, client_name), method)(*args)
        except SourceError:
            raise
        except Exception as exc:  # noqa: BLE001 - any client failure becomes a banner
            raise SourceError(f"Alpaca did not answer the {what} request ({exc.__class__.__name__}).") from exc

    def journal(self) -> list[dict]:
        return read_journal(self.journal_path)

    def account(self) -> dict:
        acct = self._call("account", "trading", "get_account")
        equity = float(acct.equity)
        return {"equity": equity, "buying_power": float(acct.buying_power), "number": str(acct.account_number),
                "start_equity": float(getattr(acct, "last_equity", equity) or equity)}

    def position(self) -> dict | None:
        positions = self._call("positions", "trading", "get_all_positions")
        legs = []
        for p in positions:
            symbol = str(p.symbol)
            if not symbol.startswith("SPY") or len(symbol) < 15:
                continue
            kind, strike = _occ_parts(symbol)
            legs.append({"symbol": symbol, "kind": kind, "strike": strike, "qty": int(float(p.qty)),
                         "unrealized_pl": float(p.unrealized_pl or 0)})
        if not legs:
            return None
        legs.sort(key=lambda l: (0 if l["kind"] == "P" else 1, l["strike"]))
        return {"legs": legs, "unrealized_pl": sum(l["unrealized_pl"] for l in legs),
                "contracts": max(abs(l["qty"]) for l in legs)}

    def clock(self) -> dict:
        c = self._call("clock", "trading", "get_clock")
        info = market_clock(_eastern_now())
        info["is_open"] = bool(c.is_open)
        return info

    def snapshot(self) -> dict:
        try:
            from alpaca.data.requests import StockSnapshotRequest

            request = StockSnapshotRequest(symbol_or_symbols="SPY")
        except ImportError:
            request = "SPY"
        snaps = self._call("SPY snapshot", "data", "get_stock_snapshot", request)
        snap = snaps["SPY"] if isinstance(snaps, dict) else snaps
        return {"price": float(snap.latest_trade.price), "prev_close": float(snap.previous_daily_bar.close),
                "iv": 0.15}


def build(config) -> DemoSource | AlpacaSource:
    """Return the source for ``config['MODE']`` ('demo' or 'live'). Anything but 'live' is demo."""
    if str(config.get("MODE", "demo")).strip().lower() == "live":
        return AlpacaSource(config.get("JOURNAL_PATH", os.path.join("journal", "trades.csv")))
    return DemoSource()
