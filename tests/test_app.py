"""HTTP tests for every page, run entirely in demo mode (which is also the US-10 test).

SCAFFOLD: planned tests listed; unskip by deleting ``pytestmark`` once the routes call real services.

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

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: routes render placeholders; services are not implemented yet")
