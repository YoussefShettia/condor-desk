"""Tests for webapp/data_source.py: demo determinism and the read-only promise of live mode.

Planned while the module was a scaffold, implemented once data_source.py existed.

Planned tests
-------------
* test_demo_is_deterministic            two DemoSource instances give identical journal and account
* test_demo_needs_no_keys               builds with an empty environment and no alpaca-py installed
* test_build_defaults_to_demo           an unknown or missing MODE falls back to demo, never live
* test_live_source_only_reads           fake Alpaca client: only get_* calls are made; no submit/cancel/replace
* test_live_positions_sorted_by_strike  puts before calls, by strike (not alphabetical by the letter C/P)
* test_live_error_becomes_source_error  a client that raises gives SourceError, which pages render as a banner
* test_live_refuses_non_paper_keys      ALPACA_PAPER=false raises instead of connecting
"""


import builtins
import os
from types import SimpleNamespace

import pytest

import bot
from webapp import data_source


def test_journal_fields_match_bot():
    assert data_source.JOURNAL_FIELDS == bot.JOURNAL_FIELDS


def test_demo_is_deterministic():
    a, b = data_source.DemoSource(), data_source.DemoSource()
    assert a.journal() == b.journal() and a.account() == b.account()
    assert len(a.journal()) > 100


def test_demo_rows_have_journal_columns():
    for row in data_source.DemoSource().journal():
        assert set(row) == set(data_source.JOURNAL_FIELDS)


def test_demo_needs_no_keys(monkeypatch):
    for key in ("ALPACA_API_KEY", "ALPACA_SECRET_KEY", "ALPACA_PAPER"):
        monkeypatch.delenv(key, raising=False)
    real_import = builtins.__import__

    def no_alpaca(name, *args, **kwargs):
        if name.startswith("alpaca"):
            raise ImportError("alpaca-py not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_alpaca)
    source = data_source.build({"MODE": "demo"})
    assert source.account()["equity"] > 0


@pytest.mark.parametrize("mode", [None, "", "DEMO", "production", "live-ish"])
def test_build_defaults_to_demo(mode):
    assert isinstance(data_source.build({"MODE": mode} if mode is not None else {}), data_source.DemoSource)


class FakeTrading:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def __getattr__(self, name):
        def method(*args, **kwargs):
            self.calls.append(name)
            if self.fail:
                raise ConnectionError("network down")
            if name == "get_account":
                return SimpleNamespace(equity="101234.5", buying_power="200000", account_number="PA123",
                                       last_equity="100000")
            if name == "get_all_positions":
                return [SimpleNamespace(symbol=s, qty=q, unrealized_pl="10") for s, q in [
                    ("SPY261204C00612000", "9"), ("SPY261204P00593000", "-9"),
                    ("SPY261204C00607000", "-9"), ("SPY261204P00588000", "9"), ("AAPL", "1")]]
            if name == "get_clock":
                return SimpleNamespace(is_open=True)
            raise AssertionError(f"unexpected call {name}")
        return method


class FakeData:
    def get_stock_snapshot(self, _request):
        return {"SPY": SimpleNamespace(latest_trade=SimpleNamespace(price=600.25),
                                       previous_daily_bar=SimpleNamespace(close=598.0))}


def live(tmp_path, fail=False):
    return data_source.AlpacaSource(str(tmp_path / "trades.csv"), clients=(FakeTrading(fail), FakeData()))


def test_live_source_only_reads(tmp_path):
    source = live(tmp_path)
    source.account(), source.position(), source.clock(), source.snapshot(), source.journal()
    assert all(name.startswith("get_") for name in source.trading.calls)
    assert source.account()["equity"] == 101234.5
    assert source.snapshot() == {"price": 600.25, "prev_close": 598.0, "iv": 0.15}


def test_live_positions_sorted_by_strike(tmp_path):
    legs = live(tmp_path).position()["legs"]
    assert [(l["kind"], l["strike"]) for l in legs] == [("P", 588), ("P", 593), ("C", 607), ("C", 612)]


def test_live_error_becomes_source_error(tmp_path):
    with pytest.raises(data_source.SourceError):
        live(tmp_path, fail=True).account()


def test_live_refuses_non_paper_keys(monkeypatch, tmp_path):
    monkeypatch.setenv("ALPACA_PAPER", "false")
    monkeypatch.setenv("ALPACA_API_KEY", "PKFAKE")
    monkeypatch.setenv("ALPACA_SECRET_KEY", "fake")
    monkeypatch.chdir(tmp_path)  # so no real .env is loaded
    with pytest.raises(data_source.SourceError, match="ALPACA_PAPER=true"):
        data_source.AlpacaSource(str(tmp_path / "trades.csv"))


def test_live_missing_journal_is_empty(tmp_path):
    assert live(tmp_path).journal() == []


def test_live_journal_reads_csv(tmp_path):
    path = tmp_path / "trades.csv"
    path.write_text("time,action,reason,contracts,strikes,price,spy,pnl,deltas,iv,order_ids\n"
                    "2026-11-02T15:10,close,take profit,9,590/595P 606/611C,0.20,601.4,198.0,,,\n")
    rows = data_source.AlpacaSource(str(path), clients=(FakeTrading(), FakeData())).journal()
    assert rows[0]["pnl"] == "198.0"


def test_market_clock():
    from datetime import datetime

    assert data_source.market_clock(datetime(2026, 12, 4, 10, 30))["minutes_since_open"] == 60
    assert data_source.market_clock(datetime(2026, 12, 5, 10, 30))["is_open"] is False  # Saturday
