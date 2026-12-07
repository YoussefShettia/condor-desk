# Security

## Assets to protect

| Asset | Where | Why it matters |
|---|---|---|
| Alpaca API key and secret | `.env` (git-ignored, `chmod 600` on the server) | Anyone with them can trade the account. |
| Account data (equity, positions) | Alpaca, shown on the dashboard in live mode | Private financial information. |
| Strategy settings | `strategy_settings.json` | A malicious or mistaken value changes how much the bot risks. |
| Bot integrity | `bot.py` running on the VM | The only component allowed to send orders. |

## Threats and controls

| Threat | Control | Verified by |
|---|---|---|
| Keys committed to the public repo | `.env` in `.gitignore`; demo mode needs no keys; pre-push check `git grep -nE "PK[A-Z0-9]{16,}|ALPACA_SECRET_KEY=."` | Manual checklist below |
| Keys shown in the UI or logs | Data sources only expose account number, equity, buying power, positions; keys are never passed to templates | `test_app.py::test_no_secrets_in_pages` |
| Web app used to trade or close positions | No order code under `webapp/`; live source wraps only read endpoints | `tests/test_safety.py` scans the source for order calls |
| Someone on the network opens the dashboard | Server binds to `127.0.0.1` unless `CONDOR_DESK_HOST` is set explicitly; README warns against exposing it | `run_web.py` default |
| Cross-site request forgery changes settings | Per-session CSRF token required on every POST; `SameSite=Lax` session cookie | `test_app.py::test_settings_rejects_missing_csrf` |
| Settings used to inject code | Settings are JSON, never Python source; each key must be in the schema; values coerced to int/float and range-checked | `test_settings.py` |
| Dangerous but valid-looking risk values | Hard caps: `RISK_PCT` ≤ 10, `MAX_CONTRACTS` ≤ 100, `1.5 ≤ STOP_LOSS ≤ 5`, cross-field checks | `test_settings.py`, `test_review_fixes.py` |
| Corrupt settings file breaks or misconfigures the bot | `apply_overrides` catches every error and applies nothing if any value is invalid | `test_settings.py::test_invalid_file_applies_nothing` |
| XSS via journal text (the `reason` column) | Jinja autoescape; SVG builder escapes labels; CSP `default-src 'self'` with no inline script | `test_app.py::test_journal_escapes_html` |
| Clickjacking | `X-Frame-Options: DENY`, `frame-ancestors 'none'` | `test_app.py::test_security_headers` |
| DNS rebinding | `TRUSTED_HOSTS` allowlist (IPv4 and IPv6 loopback): requests with any other `Host` get 400 | `test_review_fixes.py::test_r12_*` |
| Account data cached by the browser | `Cache-Control: no-store` on every response | `test_review_fixes.py` |
| CSV formula injection when the journal is opened in a spreadsheet | `csv_safe()` prefixes any non-numeric cell starting with `= + - @ TAB CR` | `test_review_fixes.py` |
| Crafted settings file crashes pages (huge numbers) | `OverflowError` treated as invalid input | `test_review_fixes.py` |
| Resource exhaustion via simulator | `days` capped at 1000, all numeric inputs range-checked | `test_app.py::test_simulator_caps_days` |
| Session forgery | `SECRET_KEY` from `CONDOR_DESK_SECRET` or a random 32-byte value per process | `webapp/__init__.py` |

## Rules for contributors and AI agents

- Never paste the contents of `.env` into a chat with an AI tool. Use placeholders like `PK...`.
- Live mode uses paper keys only. `bot.make_clients()` refuses `ALPACA_PAPER != true`; the web app follows the
  same rule.
- New dependencies need a reason in the PR; keep the list to Flask and pytest where possible.

## Pre-push checklist

- [ ] `git status` shows no `.env`, `strategy_settings.json`, `journal/` or `bot.log`
- [ ] `git grep -nE "PK[A-Z0-9]{16,}|SECRET_KEY=[A-Za-z0-9]"` returns nothing
- [ ] `.venv/bin/python -m pytest -q` passes (includes the safety scan)

## Known limitations

- **Early-close days.** Settings are validated against a 390-minute session. On a 210-minute early close an
  aggressive custom entry window could overlap the exit time. The defaults are safe (entry 30–90, exit at 160).
- **Settings take effect at bot start.** The dashboard shows *saved* rules, not necessarily the ones a running
  bot loaded.
- **Settings do not sync to the VM.** Condor Desk runs on the owner's machine; the bot runs on the VM. A saved
  `strategy_settings.json` reaches the bot only when copied there (`scp strategy_settings.json vm:condor-desk/`)
  before a restart. Building an automatic sync was rejected in the independent review (finding 11): pushing files to
  a production server from a web form is a new attack surface. The bot logs a warning if a copied file is invalid.
- **Loopback only.** The Host allowlist accepts `127.0.0.1`, `localhost` and `[::1]` and nothing else; allowing LAN
  hosts was rejected in the review (finding 12) because the app has no login.
- **Per-process session key.** Without `CONDOR_DESK_SECRET` the key is random per process, which is fine for the
  single-process localhost server.
- **No login.** The app is designed for one person on `localhost`. Exposing it on a network would need
  authentication first.
- Flask's built-in server is for development. For anything beyond localhost use a production WSGI server.
