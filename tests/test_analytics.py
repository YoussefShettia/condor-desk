"""Tests for webapp/analytics.py: statistics over journal rows, including malformed input.

Planned while the module was a scaffold, implemented once analytics.py existed.

Planned tests
-------------
* test_us1_summary                 closed/wins/losses/win rate/total/avg win/avg loss over the fixture rows
* test_us1_max_drawdown           a known peak-to-trough sequence gives an exact, negative number
* test_us2_filter_by_action       only close rows; only skip rows
* test_us2_filter_by_date_range   inclusive start and end
* test_us2_bad_date_ignored       "yesterday" returns (rows unchanged, one warning), never an exception
* test_skipped_days_counted       skip rows counted, never counted as losses
* test_malformed_rows_skipped     blank pnl, "n/a" pnl, missing keys, unknown action
* test_csv_safe                   '=cmd' and '@sum' prefixed, 'RQ=' untouched, '' stays '', -3 stays -3
* test_empty_journal              zeros everywhere, no ZeroDivisionError
"""


import pytest

from webapp import analytics


def test_us1_summary(journal_rows):
    s = analytics.summary(journal_rows)
    assert (s["closed"], s["wins"], s["losses"]) == (2, 1, 1)
    assert s["win_rate"] == 0.5
    assert s["total_pnl"] == -242.0
    assert s["avg_win"] == 198.0 and s["avg_loss"] == -440.0
    assert s["best"] == 198.0 and s["worst"] == -440.0
    assert s["profit_factor"] == pytest.approx(198 / 440)


def test_us1_max_drawdown():
    """Equity 100k -> +500 -> -800 -> +100 -> -1,200: the peak is 100,500, the trough 98,600, so -1,900."""
    rows = [{"time": f"2026-11-0{i + 1}T15:00", "action": "close", "pnl": p}
            for i, p in enumerate([500, -800, 100, -1200])]
    assert analytics.summary(rows)["max_drawdown"] == -1900


def test_equity_curve_in_time_order():
    rows = [{"time": "2026-11-03T15:00", "action": "close", "pnl": -100},
            {"time": "2026-11-02T15:00", "action": "close", "pnl": 300}]
    assert analytics.summary(rows, start_equity=1000)["equity_curve"] == [1000, 1300, 1200]


def test_us2_filter_by_action(journal_rows):
    rows, warnings = analytics.filter_rows(journal_rows, action="close")
    assert [r["action"] for r in rows] == ["close", "close"] and warnings == []
    rows, _ = analytics.filter_rows(journal_rows, action="skip")
    assert len(rows) == 1


def test_us2_filter_by_date_range(journal_rows):
    rows, _ = analytics.filter_rows(journal_rows, start="2026-11-03", end="2026-11-04")
    assert {r["time"][:10] for r in rows} == {"2026-11-03", "2026-11-04"}
    rows, _ = analytics.filter_rows(journal_rows, start="2026-11-02", end="2026-11-02")
    assert len(rows) == 2


def test_us2_bad_date_ignored(journal_rows):
    rows, warnings = analytics.filter_rows(journal_rows, start="yesterday")
    assert rows == journal_rows
    assert len(warnings) == 1 and "Ignored the start date" in warnings[0]


def test_unknown_action_filter_ignored(journal_rows):
    rows, warnings = analytics.filter_rows(journal_rows, action="<b>")
    assert rows == journal_rows and warnings


def test_skipped_days_counted(journal_rows):
    s = analytics.summary(journal_rows)
    assert s["skipped_days"] == 1
    assert s["losses"] == 1


def test_malformed_rows_skipped():
    rows = [
        {"time": "2026-11-02T15:00", "action": "close", "pnl": ""},
        {"time": "2026-11-02T15:00", "action": "close", "pnl": "n/a"},
        {"time": "2026-11-02T15:00", "action": "close"},
        {"action": "mystery", "pnl": 50},
        {"time": "2026-11-03T15:00", "action": "CLOSE", "pnl": "120.5"},
        "not even a dict",
    ]
    s = analytics.summary(rows)
    assert s["closed"] == 1 and s["total_pnl"] == 120.5


@pytest.mark.parametrize("raw,expected", [
    ("=cmd", "'=cmd"), ("@sum", "'@sum"), ("+1-2", "'+1-2"), ("-x", "'-x"), ("\t=x", "'\t=x"), ("\r=x", "'\r=x"),
    ("RQ=", "RQ="), ("", ""), (None, ""), (-3, "-3"), ("-3", "-3"), ("12.5", "12.5"), ("stop loss", "stop loss"),
])
def test_csv_safe(raw, expected):
    assert analytics.csv_safe(raw) == expected


def test_empty_journal():
    s = analytics.summary([])
    assert s["closed"] == 0 and s["win_rate"] == 0 and s["max_drawdown"] == 0
    assert s["profit_factor"] is None and s["equity_curve"] == [100_000.0]


def test_to_float():
    assert analytics.to_float("1,234.5") == 1234.5
    assert analytics.to_float("nan") is None and analytics.to_float(True) is None
