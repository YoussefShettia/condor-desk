"""The settings schema shared by the trading bot and Condor Desk.

One schema means the bot can never accept a value the web form would reject (or the other way round).

    SCHEMA   field name -> (type, min, max, group, help text)
    validate(form)  -> (values, errors)   coerce types, check ranges and cross-field rules
    load()          -> dict of overrides, or {} if the file is missing or invalid
    save(values)    -> write atomically (temp file + os.replace)
    apply_overrides(namespace) -> set valid values onto config.py's globals, or nothing at all

SCAFFOLD: the schema table and the five functions above are declared below with their contracts; the bodies
are TODO. Do not add a setting anywhere else: it belongs in SCHEMA, with a range test.
"""

from __future__ import annotations

SETTINGS_PATH = "strategy_settings.json"

SCHEMA: dict[str, tuple[type, float, float, str, str]] = {
    "ENTRY_START_MINUTES": (int, 0, 200, "Entry", "Minutes after the open when the bot may enter."),
    "ENTRY_END_MINUTES": (int, 0, 200, "Entry", "Minutes after the open when entries stop."),
    "SHORT_DELTA": (float, 0.02, 0.30, "Strikes", "Target delta for the short put and call."),
    "WING_WIDTH": (int, 1, 20, "Strikes", "Dollars between a short strike and its long protection."),
    "MIN_CREDIT": (float, 0.05, 2.00, "Entry", "Skip the day below this credit per share."),
    "MAX_MOVE_PCT": (float, 0.2, 3.0, "Entry", "Skip if SPY has moved more than this % from yesterday's close."),
    "RISK_PCT": (float, 0.5, 10.0, "Risk", "Worst-case loss as a % of equity."),
    "MAX_CONTRACTS": (int, 1, 100, "Risk", "Hard cap on contracts per trade."),
    "TAKE_PROFIT": (float, 0.1, 0.95, "Exits", "Close once this fraction of the credit is earned."),
    "STOP_LOSS": (float, 1.5, 5.0, "Exits", "Close when the cost to undo reaches this multiple of the credit."),
    "EXIT_MINUTES_BEFORE_CLOSE": (int, 5, 180, "Exits", "Flatten everything this long before the bell."),
}


def validate(form: dict) -> tuple[dict, dict]:
    """Coerce and range-check form input.

    Returns ``(values, errors)``: ``values`` holds coerced numbers for the fields that were present and valid,
    ``errors`` maps a field name to a human-readable message. Cross-field rules to enforce:

      * ENTRY_START_MINUTES < ENTRY_END_MINUTES
      * MIN_CREDIT < WING_WIDTH (a credit can never exceed the risk it caps)
      * STOP_LOSS wide enough that a normal fill cannot trigger it (ties to MIN_CREDIT)

    TODO: implement. Non-numeric and huge-number input must produce an error, never an exception.
    """
    raise NotImplementedError


def load(path: str | None = None) -> dict:
    """Return the validated overrides on disk, or ``{}``.

    TODO: implement. Any problem (missing file, bad JSON, unknown key, out-of-range value) returns ``{}`` so the
    bot runs on its defaults rather than a half-applied mix. Resolve ``path`` when called, not at import time.
    """
    raise NotImplementedError


def save(values: dict, path: str | None = None) -> None:
    """Write validated overrides atomically: temp file in the same directory, then os.replace.

    TODO: implement.
    """
    raise NotImplementedError


def delete(path: str | None = None) -> bool:
    """Remove the overrides file (used by the Reset button). Return True if something was deleted.

    TODO: implement.
    """
    raise NotImplementedError


def apply_overrides(namespace: dict) -> None:
    """Apply valid overrides onto a module's ``globals()``; apply nothing if any value is invalid.

    Called as the last line of ``config.py``.

    TODO: implement. Must never raise: a broken settings file must not stop the bot from starting.
    """
    raise NotImplementedError
