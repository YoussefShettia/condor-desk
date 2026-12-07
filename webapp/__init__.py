"""Condor Desk: the web app that observes, explains, simulates and configures the trading bot.

The app factory lives here, with the routes and the security plumbing. Routes are thin: parse the request, call a
service, render. No finance maths in this file, and no order code anywhere in the package (see CLAUDE.md rule 1).

"""

from __future__ import annotations

import csv
import hmac
import io
import os
import secrets

from flask import Flask, Response, abort, render_template, request, session
from markupsafe import Markup

import strategy_settings

from . import analytics, charts, data_source, planner, simulator

# Hosts allowed in the Host header. Anything else is a DNS-rebinding attempt and gets a 400.
TRUSTED_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]"}


def create_app(test_config: dict | None = None) -> Flask:
    """Build the app.

    ``test_config`` accepts ``SETTINGS_PATH``, ``JOURNAL_PATH`` and ``MODE`` so tests point at temporary files and
    never touch the real journal or settings.
    """
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("CONDOR_DESK_SECRET") or secrets.token_bytes(32),
        SETTINGS_PATH=strategy_settings.SETTINGS_PATH,
        JOURNAL_PATH=os.path.join(strategy_settings.HERE, "journal", "trades.csv"),
        MODE=os.environ.get("CONDOR_DESK_MODE", "demo"),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
    )
    if test_config:
        app.config.update(test_config)

    _register_filters(app)
    _register_security(app)
    _register_routes(app)
    _register_error_handlers(app)
    return app


def money(value, signed: bool = False, cents: bool = False) -> str:
    """$1,234 / -$1,234 / +$1,234 (signed). Blank or junk shows as an em dash."""
    number = analytics.to_float(value)
    if number is None:
        return "\u2014"
    text = f"{abs(number):,.2f}" if cents else f"{abs(number):,.0f}"
    sign = "-" if number < 0 else ("+" if signed and number > 0 else "")
    return f"{sign}${text}"


def pct(value, digits: int = 1, ratio: bool = True) -> str:
    """0.667 -> 66.7% (ratio) or 4.6 -> 4.6% (ratio=False)."""
    number = analytics.to_float(value)
    if number is None:
        return "\u2014"
    return f"{number * 100 if ratio else number:.{digits}f}%"


def _register_filters(app: Flask) -> None:
    app.jinja_env.filters["money"] = money
    app.jinja_env.filters["pct"] = pct
    app.jinja_env.filters["num"] = analytics.to_float


def _register_security(app: Flask) -> None:
    @app.before_request
    def _check_host():
        host = request.host
        if host.startswith("["):  # IPv6 literal: "[::1]:5000" -> "[::1]"
            host = host[: host.find("]") + 1]
        else:
            host = host.split(":")[0]
        if host not in TRUSTED_HOSTS:
            abort(400)

    @app.after_request
    def _headers(response: Response) -> Response:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Cache-Control"] = "no-store"
        return response


def csrf_token() -> str:
    """Return this session's CSRF token, creating it on first use."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf() -> None:
    """Abort with 400 unless the submitted token matches the session token (compared as bytes)."""
    # Compared as bytes: hmac.compare_digest raises TypeError on non-ASCII *str* input.
    sent = request.form.get("csrf", "").encode("utf-8", "replace")
    expected = str(session.get("csrf", "")).encode("utf-8", "replace")
    if not sent or not hmac.compare_digest(sent, expected):
        abort(400)


def _number(args, name: str, default: float, low: float, high: float, errors: list[str], label: str,
            whole: bool = False) -> float:
    """Read one numeric query/form value; out-of-range or junk input falls back to the default with a message."""
    raw = args.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    text = str(raw).strip()
    try:
        if len(text) > 24:
            raise ValueError
        value = float(text)
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError
    except ValueError:
        errors.append(f"{label}: not a number, used {default:g}.")
        return default
    if value < low or value > high:
        clamped = min(max(value, low), high)
        errors.append(f"{label}: must be between {low:g} and {high:g}, used {clamped:g}.")
        value = clamped
    return float(int(value)) if whole else value


def current_settings(app: Flask) -> tuple[dict, dict, dict]:
    """(effective settings, defaults, saved overrides). The effective values are what the bot would load."""
    base = strategy_settings.defaults()
    overrides = strategy_settings.load(app.config["SETTINGS_PATH"], base=base)
    effective = dict(base)
    effective.update(overrides)
    return effective, base, overrides


def _svg(markup: str) -> Markup:
    # Safe only because charts.py escapes every string it embeds (CLAUDE.md conventions).
    return Markup(markup)


def _journal_filters():
    rows = data_source.build(_app_config()).journal()
    action = request.args.get("action") or None
    start = request.args.get("start") or None
    end = request.args.get("end") or None
    filtered, warnings = analytics.filter_rows(rows, action, start, end)
    filtered = sorted(filtered, key=lambda r: str(r.get("time") or ""), reverse=True)
    return filtered, warnings, {"action": action or "", "start": start or "", "end": end or ""}


def _app_config():
    from flask import current_app

    return current_app.config


def _register_routes(app: Flask) -> None:
    @app.context_processor
    def _inject():
        return {"csrf_token": csrf_token, "mode": app.config["MODE"]}

    @app.get("/")
    def dashboard():
        effective, _base, overrides = current_settings(app)
        context = {"page": "dashboard", "source_error": None, "summary": None, "overrides": overrides,
                   "breakeven": planner.breakeven_win_rate(effective["TAKE_PROFIT"], effective["STOP_LOSS"])}
        try:
            source = data_source.build(app.config)
            account = source.account()
            journal_rows = source.journal()
            # Anchor the curve so it ends at today's equity: start = equity - sum of closed P&L. (Using Alpaca's
            # last_equity as the start added the whole journal on top of yesterday's equity: review finding 1.)
            closed_pnl = analytics.summary(journal_rows, start_equity=0)["total_pnl"]
            summary = analytics.summary(journal_rows, start_equity=account["equity"] - closed_pnl)
            rows = sorted(journal_rows, key=lambda r: str(r.get("time") or ""), reverse=True)
            clock = source.clock()
            position = source.position()
        except data_source.SourceError as exc:
            context["source_error"] = str(exc)
            return render_template("dashboard.html", **context)
        if not clock["is_open"]:
            status = "Market closed."
        elif position:
            status = "Holding today's condor."
        elif effective["ENTRY_START_MINUTES"] <= clock["minutes_since_open"] <= effective["ENTRY_END_MINUTES"]:
            status = "Market open, inside the entry window."
        else:
            status = "Market open, flat."
        context.update(
            account=account, summary=summary, clock=clock, position=position, status=status,
            recent=rows[:8],
            equity_svg=_svg(charts.line_chart(summary["equity_curve"], label="Equity after each closed trade",
                                                 x_unit="trades")),
        )
        return render_template("dashboard.html", **context)

    @app.get("/journal")
    def journal():
        rows, warnings, filters = _journal_filters()
        return render_template("journal.html", page="journal", rows=rows, warnings=warnings, filters=filters)

    @app.get("/journal.csv")
    def journal_csv():
        rows, _warnings, filters = _journal_filters()
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(data_source.JOURNAL_FIELDS)
        for row in rows:
            writer.writerow([analytics.csv_safe(row.get(field)) for field in data_source.JOURNAL_FIELDS])
        parts = ["condor-journal"] + [v for v in (filters["action"], filters["start"], filters["end"])
                                      if v and all(c.isalnum() or c == "-" for c in v)]
        filename = "-".join(parts) + ".csv"
        return Response(buffer.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    @app.get("/planner", endpoint="planner")
    def planner_page():
        effective, _base, _overrides = current_settings(app)
        try:
            snap = data_source.build(app.config).snapshot()
        except data_source.SourceError:
            snap = data_source.DemoSource().snapshot()
        errors: list[str] = []
        args = request.args
        inputs = {
            "spot": _number(args, "spot", snap["price"], 1, 10_000, errors, "SPY price"),
            "prev_close": _number(args, "prev_close", snap["prev_close"], 1, 10_000, errors, "Previous close"),
            "vol": _number(args, "vol", snap["iv"] * 100, 1, 200, errors, "Implied volatility"),
            "minutes": _number(args, "minutes", 330, 1, 390, errors, "Minutes to close", whole=True),
            "equity": _number(args, "equity", 100_000, 0, 1_000_000_000, errors, "Account equity"),
        }
        plan = planner.plan_condor(inputs["spot"], inputs["prev_close"], inputs["vol"] / 100, inputs["minutes"],
                                   inputs["equity"], effective)
        payoff_svg = _svg(charts.payoff_chart(plan.payoff, plan.breakevens, inputs["spot"]))
        return render_template("planner.html", page="planner", plan=plan, inputs=inputs, errors=errors,
                               settings=effective, payoff_svg=payoff_svg)

    @app.get("/simulator", endpoint="simulator")
    def simulator_page():
        effective, _base, _overrides = current_settings(app)
        errors: list[str] = []
        args = request.args
        inputs = {
            "days": _number(args, "days", 250, 1, simulator.MAX_DAYS, errors, "Trading days", whole=True),
            "seed": _number(args, "seed", 7, 0, 2**31 - 1, errors, "Seed", whole=True),
            "vol": _number(args, "vol", 15, 1, 100, errors, "Implied volatility"),
            "realized_ratio": _number(args, "realized_ratio", 1.0, 0.1, 3.0, errors, "Realized / implied"),
            "start_equity": _number(args, "start_equity", 100_000, 1_000, 1_000_000_000, errors, "Starting equity"),
        }
        result = None
        charts_svg = {}
        if "days" in args:
            result = simulator.simulate(int(inputs["days"]), int(inputs["seed"]), inputs["vol"] / 100,
                                        inputs["realized_ratio"], inputs["start_equity"], effective)
            charts_svg = {
                "equity": _svg(charts.line_chart(result["equity_curve"], label="Simulated equity, day by day")),
                "histogram": _svg(charts.histogram(result["trade_pnls"])),
            }
        return render_template("simulator.html", page="simulator", inputs=inputs, errors=errors, result=result,
                               charts=charts_svg)

    def _fields(values: dict, base: dict, errors: dict | None = None, saved: dict | None = None):
        groups = []
        for group in strategy_settings.GROUPS:
            items = []
            for name, (kind, low, high, g, help_text) in strategy_settings.SCHEMA.items():
                if g != group:
                    continue
                items.append({
                    "name": name, "label": name.replace("_", " ").capitalize(), "value": values.get(name, base[name]),
                    "default": base[name], "low": low, "high": high, "help": help_text,
                    "step": "1" if kind is int else "0.01", "error": (errors or {}).get(name),
                    "changed": saved is not None and name in saved and saved[name] != base[name],
                })
            groups.append({"name": group, "fields": items})
        return groups

    @app.get("/settings")
    def settings():
        effective, base, overrides = current_settings(app)
        return render_template("settings.html", page="settings", groups=_fields(effective, base, saved=overrides),
                               message=None, failed=False)

    @app.post("/settings")
    def settings_save():
        check_csrf()
        base = strategy_settings.defaults()
        form = {k: v for k, v in request.form.items() if k != "csrf"}
        values, errors = strategy_settings.validate(form, base=base)
        if errors:
            shown = dict(base)
            shown.update({k: form[k] for k in form if k in base})
            return render_template(
                "settings.html", page="settings", groups=_fields(shown, base, errors=errors, saved=None),
                message="Nothing was saved. Fix the highlighted fields.", failed=True), 400
        diffs = {k: v for k, v in values.items() if v != base[k]}
        path = app.config["SETTINGS_PATH"]
        if diffs:
            strategy_settings.save(diffs, path)
        else:
            strategy_settings.delete(path)
        message = (f"Saved. {len(diffs)} setting(s) differ from the defaults. The bot uses them the next time it "
                   "starts.") if diffs else "Saved. Every setting is at its default."
        effective = dict(base)
        effective.update(diffs)
        return render_template("settings.html", page="settings", groups=_fields(effective, base, saved=diffs),
                               message=message, failed=False)

    @app.post("/settings/reset")
    def settings_reset():
        check_csrf()
        removed = strategy_settings.delete(app.config["SETTINGS_PATH"])
        base = strategy_settings.defaults()
        message = "Reset. The overrides file was deleted; the bot will use the defaults." if removed else \
            "Already at the defaults: there was no overrides file."
        return render_template("settings.html", page="settings", groups=_fields(base, base, saved={}),
                               message=message, failed=False)


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(400)
    def _bad_request(_e):
        # Plain text: url_for has no URL adapter when the Host header was rejected.
        return Response("Bad request.\n", status=400, mimetype="text/plain")

    @app.errorhandler(405)
    def _method_not_allowed(_e):
        return render_template("error.html", code=405, message="That page does not accept this kind of request."), 405

    @app.errorhandler(404)
    def _not_found(_e):
        return render_template("error.html", code=404, message="That page does not exist."), 404

    @app.errorhandler(data_source.SourceError)
    def _source_error(e):
        return render_template("error.html", code=503, message=str(e)), 503

    @app.errorhandler(500)
    def _server_error(_e):
        return render_template("error.html", code=500, message="Something broke on the server."), 500
