"""The settings schema shared by the trading bot and Condor Desk.

One schema means the bot can never accept a value the web form would reject (or the other way round).

    SCHEMA          field name -> (type, min, max, group, help text)
    defaults()      -> the values written in config.py, read without importing it
    validate(form)  -> (values, errors)   coerce types, check ranges and cross-field rules
    load()          -> dict of overrides, or {} if the file is missing or invalid
    save(values)    -> write atomically (temp file + os.replace)
    delete()        -> remove the overrides file (Reset button)
    apply_overrides(namespace) -> set valid values onto config.py's globals, or nothing at all

Do not add a setting anywhere else: it belongs in SCHEMA, with a range test.
"""

from __future__ import annotations

import ast
import json
import logging
import math
import os
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# Resolved next to this file, not the current directory: the bot is started by systemd/cron from another
# directory, and a cwd-relative path would make it silently ignore the settings saved from the web app.
SETTINGS_PATH = os.path.join(HERE, "strategy_settings.json")
CONFIG_PATH = os.path.join(HERE, "config.py")

# Smallest gap, in dollars per share, between the credit and the stop level. Below this an ordinary bid/ask
# wobble right after the fill could trip the stop (cross-field rule 3).
MIN_STOP_ROOM = 0.05

SCHEMA: dict[str, tuple[type, float, float, str, str]] = {
    "ENTRY_START_MINUTES": (int, 0, 200, "Entry", "Minutes after the open when the bot may enter."),
    "ENTRY_END_MINUTES": (int, 0, 200, "Entry", "Minutes after the open when entries stop."),
    "SHORT_DELTA": (float, 0.02, 0.30, "Strikes", "Target delta for the short put and call."),
    "WING_WIDTH": (int, 1, 20, "Strikes", "Dollars between a short strike and its long protection."),
    "MIN_CREDIT": (float, 0.05, 2.00, "Entry", "Skip the day below this credit per share."),
    "MAX_MOVE_PCT": (float, 0.2, 3.0, "Entry", "Skip if SPY has moved more than this % from yesterday's close."),
    "RISK_PCT": (float, 0.5, 10.0, "Risk", "Worst-case loss as a % of equity."),
    "MAX_CONTRACTS": (int, 1, 100, "Risk", "Hard cap on contracts per trade."),
    "TAKE_PROFIT": (
        float, 0.1, 0.95, "Exits",
        "Close when the cost to buy back falls to this fraction of the credit (0.5 keeps half).",
    ),
    "STOP_LOSS": (float, 1.5, 5.0, "Exits", "Close when the cost to undo reaches this multiple of the credit."),
    "EXIT_MINUTES_BEFORE_CLOSE": (int, 5, 180, "Exits", "Flatten everything this long before the bell."),
}

GROUPS = ("Entry", "Strikes", "Risk", "Exits")

log = logging.getLogger(__name__)


def defaults(config_path: str | None = None) -> dict:
    """The default values written in ``config.py``, read with ``ast`` so no override is applied.

    Importing ``config`` would return the *overridden* values, and the web app needs the originals to show
    "default" next to each field and to save only what differs.
    """
    path = config_path or CONFIG_PATH
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    found: dict = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in SCHEMA:
                found[name] = ast.literal_eval(node.value)
    return found


def _coerce(name: str, raw) -> tuple[object | None, str | None]:
    """Turn one raw value into the schema type and range-check it. Returns ``(value, error)``."""
    kind, low, high, _group, _help = SCHEMA[name]
    if isinstance(raw, bool):
        return None, "Must be a number."
    text = str(raw).strip()
    if text == "":
        return None, "Required."
    if len(text) > 32:
        # A 400-digit integer parses fine but overflows float(); refuse long input before converting it.
        return None, "Must be a number."
    try:
        number = float(text)
    except (ValueError, OverflowError):
        return None, "Must be a number."
    if not math.isfinite(number):
        return None, "Must be a number."
    if kind is int:
        if number != int(number):
            return None, "Must be a whole number."
        value = int(number)
    else:
        value = float(number)
    if value < low or value > high:
        return None, f"Must be between {_fmt(low)} and {_fmt(high)}."
    return value, None


def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)


def validate(form, base: dict | None = None) -> tuple[dict, dict]:
    """Coerce and range-check form input.

    Returns ``(values, errors)``: ``values`` holds coerced numbers for the fields that were present and valid,
    ``errors`` maps a field name to a human-readable message. Keys outside SCHEMA are errors too (there is no
    silent pass-through to ``config``). Cross-field rules are checked on ``base`` (defaults) merged with the
    submitted values:

      * ENTRY_START_MINUTES < ENTRY_END_MINUTES
      * MIN_CREDIT < WING_WIDTH (a credit can never exceed the risk it caps)
      * (STOP_LOSS - 1) x MIN_CREDIT >= MIN_STOP_ROOM, so a normal fill cannot trigger the stop

    Never raises on bad input.
    """
    values: dict = {}
    errors: dict = {}
    for key in form.keys():
        if key == "csrf":
            continue
        if key not in SCHEMA:
            errors[key] = "Unknown setting."
            continue
        value, error = _coerce(key, form[key])
        if error:
            errors[key] = error
        else:
            values[key] = value

    if errors:
        return values, errors

    merged = dict(base if base is not None else defaults())
    merged.update(values)
    try:
        if merged["ENTRY_START_MINUTES"] >= merged["ENTRY_END_MINUTES"]:
            errors["ENTRY_END_MINUTES"] = "Entries must stop after they start."
        if merged["MIN_CREDIT"] >= merged["WING_WIDTH"]:
            errors["MIN_CREDIT"] = "The minimum credit must be less than the wing width."
        if (merged["STOP_LOSS"] - 1) * merged["MIN_CREDIT"] < MIN_STOP_ROOM - 1e-9:
            errors["STOP_LOSS"] = (
                f"Too tight for a ${merged['MIN_CREDIT']:.2f} credit: an ordinary price wobble could trigger it. "
                "Raise the stop or the minimum credit."
            )
    except KeyError as missing:  # base without a schema key: treat as invalid rather than crash
        errors[str(missing.args[0])] = "Missing value."
    return values, errors


def load(path: str | None = None, base: dict | None = None) -> dict:
    """Return the validated overrides on disk, or ``{}``.

    Any problem (missing file, bad JSON, not an object, unknown key, out-of-range value, cross-field failure)
    returns ``{}`` so the bot runs on its defaults rather than a half-applied mix. Every reason except "no file"
    is logged as a warning, so a rejected file is never silent (review finding 8).
    """
    path = path or SETTINGS_PATH
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}  # no overrides saved: the normal case, nothing to report
    except (OSError, ValueError) as exc:
        log.warning("Ignoring %s: could not read it as JSON (%s). Using the defaults.", path, exc.__class__.__name__)
        return {}
    if not isinstance(data, dict):
        log.warning("Ignoring %s: it is not a JSON object. Using the defaults.", path)
        return {}
    try:
        values, errors = validate(data, base=base)
    except Exception:  # noqa: BLE001 - a settings file must never crash a caller
        log.warning("Ignoring %s: validation failed unexpectedly. Using the defaults.", path)
        return {}
    if errors:
        detail = "; ".join(f"{k}: {v}" for k, v in sorted(errors.items()))
        log.warning("Ignoring every setting in %s because some are invalid (%s). Using the defaults.", path, detail)
        return {}
    return values


def save(values: dict, path: str | None = None) -> None:
    """Write validated overrides atomically: temp file in the same directory, then os.replace."""
    path = path or SETTINGS_PATH
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".settings-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(values, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def delete(path: str | None = None) -> bool:
    """Remove the overrides file (used by the Reset button). Return True if something was deleted."""
    path = path or SETTINGS_PATH
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False


def apply_overrides(namespace: dict, path: str | None = None) -> dict:
    """Apply valid overrides onto a module's ``globals()``; apply nothing if any value is invalid.

    Called as the last line of ``config.py``. Never raises: a broken settings file must not stop the bot from
    starting. Returns what was applied, so the bot can log it.
    """
    try:
        base = {k: namespace[k] for k in SCHEMA if k in namespace}
        overrides = load(path, base=base)
        namespace.update(overrides)
        return overrides
    except Exception:  # noqa: BLE001
        log.exception("Ignoring strategy settings: could not apply them")
        return {}
