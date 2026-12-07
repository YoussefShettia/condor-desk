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

Found by the independent review (iteration 3)
---------------------------------------------
Add one test per accepted finding here, named after it.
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
