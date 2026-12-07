"""Condor Desk: the web app that observes, explains, simulates and configures the trading bot.

The app factory lives here, with the routes and the security plumbing. Routes are thin: parse the request, call a
service, render. No finance maths in this file, and no order code anywhere in the package (see CLAUDE.md rule 1).

SCAFFOLD: routes, headers and CSRF are wired; the service calls are commented TODO because the service modules are
stubs. Pages currently render their placeholder state.
"""

from __future__ import annotations

import hmac
import os
import secrets

from flask import Flask, Response, abort, render_template, request, session

from . import data_source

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
        SETTINGS_PATH="strategy_settings.json",
        JOURNAL_PATH=os.path.join("journal", "trades.csv"),
        MODE=os.environ.get("CONDOR_DESK_MODE", "demo"),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
    )
    if test_config:
        app.config.update(test_config)

    _register_security(app)
    _register_routes(app)
    _register_error_handlers(app)
    return app


def _register_security(app: Flask) -> None:
    @app.before_request
    def _check_host():
        host = request.host.split(":")[0]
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
    sent = request.form.get("csrf", "").encode()
    expected = str(session.get("csrf", "")).encode()
    if not sent or not hmac.compare_digest(sent, expected):
        abort(400)


def _register_routes(app: Flask) -> None:
    @app.context_processor
    def _inject():
        return {"csrf_token": csrf_token, "mode": app.config["MODE"]}

    @app.get("/")
    def dashboard():
        # TODO: source = data_source.build(app.config); context = analytics.summary(source.journal())
        return render_template("dashboard.html", page="dashboard")

    @app.get("/journal")
    def journal():
        # TODO: parse and validate the action/start/end filters, then filter the journal rows
        return render_template("journal.html", page="journal", rows=[])

    @app.get("/journal.csv")
    def journal_csv():
        # TODO: same filters as /journal, csv_safe() every cell, send as text/csv attachment
        abort(501)

    @app.get("/planner")
    def planner():
        # TODO: read market inputs from the query string, call planner.plan_condor(...) and charts.payoff_svg(...)
        return render_template("planner.html", page="planner")

    @app.get("/simulator")
    def simulator():
        # TODO: on submit, call simulator.simulate(...) with the form inputs and render the KPIs and charts
        return render_template("simulator.html", page="simulator")

    @app.get("/settings")
    def settings():
        # TODO: render fields from strategy_settings.SCHEMA with values, ranges and help text
        return render_template("settings.html", page="settings", fields=[])

    @app.post("/settings")
    def settings_save():
        check_csrf()
        # TODO: values, errors = strategy_settings.validate(request.form); save on success, re-render on error
        abort(501)

    @app.post("/settings/reset")
    def settings_reset():
        check_csrf()
        # TODO: strategy_settings.delete(); confirm on the page
        abort(501)


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(400)
    def _bad_request(_e):
        # Plain text: url_for has no URL adapter when the Host header was rejected.
        return Response("Bad request.\n", status=400, mimetype="text/plain")

    @app.errorhandler(404)
    def _not_found(_e):
        return render_template("error.html", code=404, message="That page does not exist."), 404

    @app.errorhandler(data_source.SourceError)
    def _source_error(e):
        return render_template("error.html", code=503, message=str(e)), 503

    @app.errorhandler(500)
    def _server_error(_e):
        return render_template("error.html", code=500, message="Something broke on the server."), 500
