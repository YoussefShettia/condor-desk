"""Regression tests, one per defect found and fixed during the build or by the independent review.

Each test exists because a defect was reproduced and fixed. Keep the name tied to the finding so the audit trail in
docs/04-implementation-log.md and docs/06-ai-workflow.md §6.4-6.5 points somewhere real.

Found while implementing and testing (iteration 1-2)
----------------------------------------------------
* test_far_otm_price_never_negative        Black-Scholes cancellation gave -1.2e-14 for a far OTM put
* test_live_missing_client_is_banner       a client lookup outside the try turned a broken client into a 500
* test_settings_path_independent_of_cwd    the bot started from another directory would ignore saved settings
* test_spec_sizing_example_corrected       the spec's hand-checked sizing example was arithmetically wrong
* test_non_ascii_csrf_is_400               a non-ASCII token must be a clean 400, never a TypeError
* test_huge_number_in_settings_is_rejected an enormous integer is a validation error, not an OverflowError
* test_journal_pnl_strings_render          live CSV cells are strings; comparing them to 0 in a template crashes

Found by the independent review (iteration 3, Claude Sonnet; triage in docs/06-ai-workflow.md §6.4)
--------------------------------------------------------------------------------------------------
* test_r1_live_equity_curve_ends_at_account_equity
* test_r2_simulator_survives_extreme_volatility / test_r3_planner_survives_low_spot
* test_r4_strike_search_not_capped              (also tests/test_pricing.py::test_search_reaches_far_strikes_*)
* test_r7_move_gate_rechecked_on_every_attempt
* test_r8_rejected_settings_file_is_logged
* test_r9_config_defaults_satisfy_schema        (partly accepted: a test, not a runtime change)
* test_r10_unreachable_stop_is_flagged          (partly accepted: a planner warning, not a settings rule)
* test_r12_ipv6_loopback_host_allowed / test_r12_lan_host_still_rejected
"""

import os

import pytest

import strategy_settings
from webapp import data_source, planner, pricing


def test_far_otm_price_never_negative():
    for strike in range(400, 600):
        assert pricing.price("P", 600, strike, 0.15, 330) >= 0.0
    for strike in range(601, 800):
        assert pricing.price("C", 600, strike, 0.15, 330) >= 0.0


def test_live_missing_client_is_banner(tmp_path):
    source = data_source.AlpacaSource(str(tmp_path / "t.csv"), clients=(None, None))
    with pytest.raises(data_source.SourceError):
        source.account()
    with pytest.raises(data_source.SourceError):
        source.snapshot()


def test_settings_path_independent_of_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert os.path.isabs(strategy_settings.SETTINGS_PATH)
    assert strategy_settings.defaults()["RISK_PCT"] == 5.0  # config.py still found from another directory


def test_spec_sizing_example_corrected():
    """The scaffold said size(102_000, 5, 0.40, 5, 50) == 10. 5,100 / 460 = 11.09, so the right answer is 11."""
    assert planner.size(102_000, 5, 0.40, 5, 50) == 11


def test_non_ascii_csrf_is_400(client):
    client.get("/settings")
    response = client.post("/settings", data={"csrf": "tökén", "RISK_PCT": "4"})
    assert response.status_code == 400


def test_huge_number_in_settings_is_rejected(client):
    import re

    html = client.get("/settings").get_data(as_text=True)
    token = re.search(r'name="csrf" value="([^"]+)"', html).group(1)
    response = client.post("/settings", data={"csrf": token, "MAX_CONTRACTS": "9" * 400})
    assert response.status_code == 400
    assert "Must be a number." in response.get_data(as_text=True)


def test_journal_pnl_strings_render(tmp_path):
    from webapp import create_app

    journal = tmp_path / "trades.csv"
    journal.write_text("time,action,reason,contracts,strikes,price,spy,pnl,deltas,iv,order_ids\n"
                       "2026-11-02T15:10,close,stop loss,9,590/595P 606/611C,0.86,606.3,-440.0,,,\n"
                       "2026-11-03T15:10,close,odd row,9,,,,not-a-number,,,\n")
    app = create_app({"TESTING": True, "MODE": "demo", "JOURNAL_PATH": str(journal),
                      "SETTINGS_PATH": str(tmp_path / "s.json")})
    original = data_source.build
    data_source.build = lambda config: data_source.AlpacaSource(config["JOURNAL_PATH"], clients=(None, None))
    try:
        response = app.test_client().get("/journal")
    finally:
        data_source.build = original
    assert response.status_code == 200
    assert "-$440.00" in response.get_data(as_text=True)


# ---- independent review (iteration 3) ----

def test_r1_live_equity_curve_ends_at_account_equity(tmp_path):
    """Reviewer's example: equity $101,500, last_equity $101,200, journal P&L +$1,500. Curve must end at $101,500."""
    import re
    from types import SimpleNamespace

    from webapp import create_app

    journal = tmp_path / "trades.csv"
    journal.write_text("time,action,reason,contracts,strikes,price,spy,pnl,deltas,iv,order_ids\n"
                       "2026-11-02T15:10,close,take profit,9,,,,1500,,,\n")

    class Trading:
        def get_account(self):
            return SimpleNamespace(equity="101500", buying_power="1", account_number="PA1", last_equity="101200")

        def get_all_positions(self):
            return []

        def get_clock(self):
            return SimpleNamespace(is_open=False)

    app = create_app({"TESTING": True, "MODE": "live", "JOURNAL_PATH": str(journal),
                      "SETTINGS_PATH": str(tmp_path / "s.json")})
    original = data_source.build
    data_source.build = lambda config: data_source.AlpacaSource(config["JOURNAL_PATH"], clients=(Trading(), None))
    try:
        html = app.test_client().get("/").get_data(as_text=True)
    finally:
        data_source.build = original
    labels = re.findall(r'class="axis" text-anchor="end">\$([\d.]+)k<', html)
    assert max(float(x) for x in labels) == 101.5  # top of the curve is today's equity, not $102.7k


def test_r2_simulator_survives_extreme_volatility(client):
    from webapp import simulator

    result = simulator.simulate(1000, 1, 1.0, 1.0, 100_000, strategy_settings.defaults(), step_minutes=10)
    assert result["days"] == 1000
    assert client.get("/simulator?days=300&vol=100&realized_ratio=3&seed=1").status_code == 200


def test_r3_planner_survives_low_spot(client):
    defaults = strategy_settings.defaults()
    at_10 = planner.plan_condor(10, 10, 0.15, 330, 100_000, defaults)  # long put at $4: valid, but no credit
    assert not at_10.would_trade and "below the $0.20 minimum" in at_10.skip_reason
    at_3 = planner.plan_condor(3, 3, 0.15, 330, 100_000, defaults)  # long put would be below $1
    assert not at_3.would_trade and "too low" in at_3.skip_reason and at_3.legs == []
    for spot in (1, 3, 10, 25, 30):
        assert client.get(f"/planner?spot={spot}&prev_close={spot}").status_code == 200


def test_r4_strike_search_not_capped():
    for vol in (0.8, 1.0, 2.0):
        k = pricing.strike_for_delta("P", 600, 0.10, vol, 390)
        assert abs(abs(pricing.delta("P", 600, k, vol, 390)) - 0.10) < 0.01


def test_r7_move_gate_rechecked_on_every_attempt(monkeypatch):
    """Force every entry attempt to report a 5% move: the day must be a skip, never a trade."""
    from webapp import simulator

    real = planner.plan_condor

    def moved(*args, **kwargs):
        plan = real(*args, **kwargs)
        plan.move_pct = 5.0
        return plan

    monkeypatch.setattr(simulator.planner, "plan_condor", moved)
    result = simulator.simulate(20, 3, 0.15, 1.0, 100_000, strategy_settings.defaults(), step_minutes=5)
    assert result["trades"] == 0


def test_r8_rejected_settings_file_is_logged(tmp_path, caplog):
    path = tmp_path / "strategy_settings.json"
    path.write_text('{"RISK_PCT": 1.0, "BOGUS": 3}')
    with caplog.at_level("WARNING"):
        assert strategy_settings.load(str(path)) == {}
    assert "BOGUS: Unknown setting." in caplog.text and "Using the defaults" in caplog.text
    caplog.clear()
    with caplog.at_level("WARNING"):
        strategy_settings.load(str(tmp_path / "missing.json"))
    assert caplog.text == ""  # no file is normal, not a warning


def test_r9_config_defaults_satisfy_schema():
    """The defaults in config.py must pass the same ranges and cross-field rules as the web form.

    Partly accepted: the reviewer asked for a runtime check in apply_overrides. Rejected that part because it
    would change how the live bot starts (CLAUDE.md rule 2); this test catches a bad default in CI instead.
    """
    defaults = strategy_settings.defaults()
    assert strategy_settings.validate({k: str(v) for k, v in defaults.items()}, base=defaults)[1] == {}


def test_r10_unreachable_stop_is_flagged():
    settings = dict(strategy_settings.defaults(), WING_WIDTH=1, SHORT_DELTA=0.30, STOP_LOSS=2.0)
    plan = planner.plan_condor(600, 600, 0.15, 330, 100_000, settings)
    assert any("can never trigger" in w for w in plan.warnings)
    assert planner.plan_condor(600, 598.5, 0.15, 330, 100_000, strategy_settings.defaults()).warnings == []


def test_r12_ipv6_loopback_host_allowed(client):
    assert client.get("/", headers={"Host": "[::1]:5000"}).status_code == 200


def test_r12_lan_host_still_rejected(client):
    """Rejected part of finding 12: no login exists, so non-loopback hosts stay refused by design."""
    assert client.get("/", headers={"Host": "192.168.1.20:5000"}).status_code == 400
