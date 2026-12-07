"""HTTP tests for every page, run entirely in demo mode (which is also the US-10 test).

Planned while the routes rendered placeholders; implemented once the routes called real services.

Planned tests
-------------
* test_us10_every_page_works_without_keys   /, /journal, /planner, /simulator, /settings all 200 in demo mode
* test_unknown_route_404                     /nope gives the error page, not a traceback
* test_security_headers                      CSP, X-Frame-Options, nosniff, Referrer-Policy, Cache-Control
* test_dashboard_kpis                        the numbers from analytics.summary appear on the page
* test_journal_filters                       action and date filters change the rows shown
* test_journal_bad_date_message              "Ignored the start date" is shown, page still 200
* test_us3_csv_export                        text/csv, attachment, filter carried into the filename/headers
* test_journal_escapes_html_and_csv_formulas a reason containing <script> and =cmd is neutralised
* test_us4_planner_renders_plan              four legs, credit, contracts, max loss
* test_us8_settings_rejects_invalid          per-field message shown, file not written
* test_us8_settings_saves_valid              confirmation says how many settings differ
* test_settings_rejects_missing_csrf         POST with no token is 400 and changes nothing
* test_us11_reset                            POST /settings/reset deletes the file; GET is not allowed
* test_simulator_caps_days                   days=10000 is capped, page still renders
* test_no_secrets_in_pages                   a fake ALPACA_SECRET_KEY never appears in any response body
* test_untrusted_host_rejected                Host: evil.example gives a 400 plain-text response
"""

import json
import os
import re

import pytest

PAGES = ["/", "/journal", "/planner", "/simulator", "/settings"]


def _csrf(client):
    html = client.get("/settings").get_data(as_text=True)
    return re.search(r'name="csrf" value="([^"]+)"', html).group(1)


def _settings_form(**changes):
    import strategy_settings

    form = {k: str(v) for k, v in strategy_settings.defaults().items()}
    form.update({k: str(v) for k, v in changes.items()})
    return form


@pytest.mark.parametrize("page", PAGES)
def test_us10_every_page_works_without_keys(client, page, monkeypatch):
    for key in ("ALPACA_API_KEY", "ALPACA_SECRET_KEY"):
        monkeypatch.delenv(key, raising=False)
    response = client.get(page)
    assert response.status_code == 200
    assert "DEMO MODE" in response.get_data(as_text=True)


def test_unknown_route_404(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert "That page does not exist." in response.get_data(as_text=True)
    assert "Traceback" not in response.get_data(as_text=True)


def test_security_headers(client):
    h = client.get("/").headers
    assert "default-src 'self'" in h["Content-Security-Policy"]
    assert "script-src 'self'" in h["Content-Security-Policy"]
    assert h["X-Frame-Options"] == "DENY"
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["Referrer-Policy"] == "no-referrer"
    assert h["Cache-Control"] == "no-store"


def test_no_inline_scripts_or_styles(client):
    for page in PAGES + ["/simulator?days=30"]:
        html = client.get(page).get_data(as_text=True)
        assert "<script" not in html and "style=" not in html


def test_dashboard_kpis(client):
    from webapp import analytics, data_source

    source = data_source.DemoSource()
    s = analytics.summary(source.journal())
    html = client.get("/").get_data(as_text=True)
    assert f"{s['win_rate'] * 100:.1f}%" in html
    assert "66.7%" in html  # on-paper break-even with default exits
    assert f"{s['closed']}" in html
    assert "<svg" in html


def test_journal_filters(client):
    all_rows = client.get("/journal").get_data(as_text=True)
    closes = client.get("/journal?action=close").get_data(as_text=True)
    assert closes.count("tag-close") > 0 and "tag-skip" not in closes and "tag-open" not in closes
    assert all_rows.count("<tr>") > closes.count("<tr>")
    november = client.get("/journal?start=2026-11-02&end=2026-11-06").get_data(as_text=True)
    dates = set(re.findall(r"<td>(\d{4}-\d{2}-\d{2})T", november))
    assert dates and all("2026-11-02" <= d <= "2026-11-06" for d in dates)


def test_journal_bad_date_message(client):
    response = client.get("/journal?start=yesterday")
    assert response.status_code == 200
    assert "Ignored the start date" in response.get_data(as_text=True)


def test_us3_csv_export(client):
    import bot

    response = client.get("/journal.csv?action=close&start=2026-11-01")
    assert response.mimetype == "text/csv"
    assert response.headers["Content-Disposition"] == 'attachment; filename="condor-journal-close-2026-11-01.csv"'
    lines = response.get_data(as_text=True).strip().splitlines()
    assert lines[0].split(",") == list(bot.JOURNAL_FIELDS)
    assert all(",close," in line for line in lines[1:])


def test_journal_escapes_html_and_csv_formulas(tmp_path):
    from webapp import create_app

    journal = tmp_path / "trades.csv"
    journal.write_text("time,action,reason,contracts,strikes,price,spy,pnl,deltas,iv,order_ids\n"
                       '2026-11-02T15:10,close,<script>alert(1)</script>,9,=cmd|x,0.20,601.4,-12.5,,,\n')
    app = create_app({"TESTING": True, "MODE": "live", "JOURNAL_PATH": str(journal),
                      "SETTINGS_PATH": str(tmp_path / "s.json")})
    client = app.test_client()

    # Live mode with no keys: the dashboard degrades to a banner (NFR-4), the journal still reads the CSV.
    from webapp import data_source

    class OfflineSource(data_source.AlpacaSource):
        def __init__(self, path):
            super().__init__(path, clients=(None, None))

    import webapp

    original = data_source.build
    data_source.build = lambda config: OfflineSource(config["JOURNAL_PATH"])
    try:
        html = client.get("/journal").get_data(as_text=True)
        assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html
        csv_text = client.get("/journal.csv").get_data(as_text=True)
        assert "'=cmd|x" in csv_text and ",-12.5," in csv_text
        dash = client.get("/")
        assert dash.status_code == 200 and "Could not load account data" in dash.get_data(as_text=True)
    finally:
        data_source.build = original
    assert webapp


def test_live_mode_without_keys_shows_banner(tmp_path, monkeypatch):
    from webapp import create_app

    for key in ("ALPACA_API_KEY", "ALPACA_SECRET_KEY", "ALPACA_PAPER"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)
    app = create_app({"TESTING": True, "MODE": "live", "JOURNAL_PATH": str(tmp_path / "t.csv"),
                      "SETTINGS_PATH": str(tmp_path / "s.json")})
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert "ALPACA_PAPER=true" in response.get_data(as_text=True)


def test_us4_planner_renders_plan(client):
    html = client.get("/planner?spot=600&prev_close=598.5&vol=15&minutes=330&equity=100000").get_data(as_text=True)
    assert "The bot would open this condor" in html
    for strike in ("588", "593", "607", "612"):
        assert f">{strike}<" in html
    assert "Contracts" in html and "<dd>10</dd>" in html
    assert "Max loss" in html and "<svg" in html


def test_us4_planner_shows_skip_reason(client):
    html = client.get("/planner?spot=600&prev_close=588").get_data(as_text=True)
    assert "The bot would sit out" in html and "moved +2.04%" in html


def test_planner_bad_input_falls_back(client):
    response = client.get("/planner?spot=abc&minutes=99999&vol=1e999")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "SPY price: not a number" in html and "Minutes to close: must be between" in html


def test_planner_uses_saved_settings(client, app):
    import strategy_settings

    strategy_settings.save({"WING_WIDTH": 3}, app.config["SETTINGS_PATH"])
    html = client.get("/planner?spot=600&prev_close=598.5").get_data(as_text=True)
    assert ">590<" in html and ">593<" in html  # 3-dollar wings now


def test_us8_settings_rejects_invalid(client, app):
    response = client.post("/settings", data={**_settings_form(RISK_PCT=25, TAKE_PROFIT=0.05),
                                              "csrf": _csrf(client)})
    html = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "Nothing was saved" in html and "Must be between 0.5 and 10." in html
    assert not os.path.exists(app.config["SETTINGS_PATH"])


def test_us8_settings_saves_valid(client, app):
    response = client.post("/settings", data={**_settings_form(RISK_PCT=4, TAKE_PROFIT=0.4), "csrf": _csrf(client)})
    assert response.status_code == 200
    assert "Saved. 2 setting(s) differ" in response.get_data(as_text=True)
    with open(app.config["SETTINGS_PATH"]) as fh:
        assert json.load(fh) == {"RISK_PCT": 4.0, "TAKE_PROFIT": 0.4}


def test_settings_page_marks_changed_fields(client, app):
    import strategy_settings

    strategy_settings.save({"RISK_PCT": 4.0}, app.config["SETTINGS_PATH"])
    html = client.get("/settings").get_data(as_text=True)
    assert html.count("tag-changed") == 1


def test_settings_rejects_missing_csrf(client, app):
    response = client.post("/settings", data=_settings_form(RISK_PCT=4))
    assert response.status_code == 400
    assert not os.path.exists(app.config["SETTINGS_PATH"])


def test_settings_rejects_wrong_csrf(client, app):
    _csrf(client)
    response = client.post("/settings", data={**_settings_form(RISK_PCT=4), "csrf": "wrong"})
    assert response.status_code == 400


def test_us11_reset(client, app):
    import strategy_settings

    strategy_settings.save({"RISK_PCT": 4.0}, app.config["SETTINGS_PATH"])
    assert client.get("/settings/reset").status_code == 405
    assert client.post("/settings/reset").status_code == 400  # no token
    assert os.path.exists(app.config["SETTINGS_PATH"])
    response = client.post("/settings/reset", data={"csrf": _csrf(client)})
    assert "Reset." in response.get_data(as_text=True)
    assert not os.path.exists(app.config["SETTINGS_PATH"])


def test_simulator_runs_and_labels_model_output(client):
    html = client.get("/simulator?days=60&seed=7").get_data(as_text=True)
    assert "MODEL OUTPUT" in html and "Win rate" in html and "Worst days (model)" in html
    assert html.count("<svg") == 2


def test_simulator_caps_days(client):
    response = client.get("/simulator?days=10000&seed=1")
    assert response.status_code == 200
    assert "Trading days: must be between 1 and 1000, used 1000." in response.get_data(as_text=True)


def test_no_secrets_in_pages(client, monkeypatch):
    monkeypatch.setenv("ALPACA_SECRET_KEY", "SUPERSECRET123")
    monkeypatch.setenv("ALPACA_API_KEY", "PKSHOULDNOTSHOW")
    for page in PAGES + ["/journal.csv", "/simulator?days=20"]:
        body = client.get(page).get_data(as_text=True)
        assert "SUPERSECRET123" not in body and "PKSHOULDNOTSHOW" not in body


def test_untrusted_host_rejected(client):
    response = client.get("/", headers={"Host": "evil.example"})
    assert response.status_code == 400
    assert response.mimetype == "text/plain"


def test_report_cli(journal_rows, capsys, tmp_path):
    import report

    text = report.build_report(journal_rows)
    assert "Closed trades : 2" in text and "Win rate      : 50.0%" in text
    assert "Holding SPY" in text
    assert report.build_report([]) == "No journal rows yet."
    report.main([str(tmp_path / "missing.csv")])
    assert "No journal rows yet." in capsys.readouterr().out
