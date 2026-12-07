"""Tests for strategy_settings.py: the module that stands between a web form and the live bot's risk.

Planned while the module was a scaffold, implemented once strategy_settings.py existed.

Planned tests
-------------
* test_valid_input_round_trips          save() then load() returns the same values
* test_type_coercion                   "0.4" becomes 0.4 (float), "5" becomes 5 (int)
* test_rejects_out_of_range            RISK_PCT 25 and TAKE_PROFIT 0.4 each give a per-field message
* test_rejects_non_numeric             "abc" gives a message, not a ValueError
* test_rejects_huge_number             a 400-digit integer gives a message, not an OverflowError on every page
* test_rejects_unknown_key             a key not in SCHEMA is refused (no silent pass-through to config)
* test_cross_field_entry_window        start >= end is refused
* test_cross_field_stop_loss           a stop too tight for MIN_CREDIT is refused
* test_invalid_file_applies_nothing    load() on a broken file returns {} and config keeps every default
* test_config_module_applies_overrides importlib.reload(config) picks up a saved file
* test_config_module_ignores_invalid   reload(config) with a broken file leaves the defaults in force
* test_atomic_save                     a failed write leaves the previous file intact (temp file + os.replace)
"""


import importlib
import json
import os

import pytest

import strategy_settings as ss


@pytest.fixture()
def path(tmp_path):
    return str(tmp_path / "strategy_settings.json")


def test_defaults_match_config_file():
    """defaults() reads config.py without importing it; every schema key must be there."""
    d = ss.defaults()
    assert set(d) == set(ss.SCHEMA)
    assert d["RISK_PCT"] == 5.0 and d["WING_WIDTH"] == 5


def test_valid_input_round_trips(path):
    values, errors = ss.validate({"RISK_PCT": "4", "TAKE_PROFIT": "0.4"})
    assert errors == {}
    ss.save(values, path)
    assert ss.load(path) == {"RISK_PCT": 4.0, "TAKE_PROFIT": 0.4}


def test_type_coercion():
    values, errors = ss.validate({"MIN_CREDIT": "0.4", "WING_WIDTH": "5"})
    assert errors == {}
    assert values["MIN_CREDIT"] == 0.4 and isinstance(values["MIN_CREDIT"], float)
    assert values["WING_WIDTH"] == 5 and isinstance(values["WING_WIDTH"], int)


def test_whole_number_required_for_int_fields():
    _values, errors = ss.validate({"WING_WIDTH": "4.5"})
    assert errors == {"WING_WIDTH": "Must be a whole number."}


def test_rejects_out_of_range():
    _values, errors = ss.validate({"RISK_PCT": "25", "TAKE_PROFIT": "0.05"})
    assert errors["RISK_PCT"] == "Must be between 0.5 and 10."
    assert errors["TAKE_PROFIT"] == "Must be between 0.1 and 0.95."


@pytest.mark.parametrize("name", list(ss.SCHEMA))
def test_every_field_enforces_its_range(name):
    kind, low, high, _g, _h = ss.SCHEMA[name]
    step = 1 if kind is int else 0.01
    assert name in ss.validate({name: str(low - step)})[1]
    assert name in ss.validate({name: str(high + step)})[1]


@pytest.mark.parametrize("raw", ["abc", "", "nan", "inf", "1e400", "0x10", None, True])
def test_rejects_non_numeric(raw):
    _values, errors = ss.validate({"RISK_PCT": raw})
    assert "RISK_PCT" in errors


def test_rejects_huge_number():
    _values, errors = ss.validate({"MAX_CONTRACTS": "9" * 400})
    assert errors == {"MAX_CONTRACTS": "Must be a number."}


def test_rejects_unknown_key():
    _values, errors = ss.validate({"RISK_PCT": "4", "__import__": "os"})
    assert errors == {"__import__": "Unknown setting."}


def test_cross_field_entry_window():
    _values, errors = ss.validate({"ENTRY_START_MINUTES": "90", "ENTRY_END_MINUTES": "90"})
    assert "ENTRY_END_MINUTES" in errors


def test_cross_field_min_credit_below_width():
    _values, errors = ss.validate({"WING_WIDTH": "1", "MIN_CREDIT": "1.5"})
    assert "MIN_CREDIT" in errors


def test_cross_field_stop_loss():
    """(1.5 - 1) x 0.05 = 0.025 of room, less than MIN_STOP_ROOM: refused. Defaults give 0.20: fine."""
    _values, errors = ss.validate({"STOP_LOSS": "1.5", "MIN_CREDIT": "0.05"})
    assert "STOP_LOSS" in errors
    assert ss.validate({"STOP_LOSS": "1.5", "MIN_CREDIT": "0.20"})[1] == {}


def test_invalid_file_applies_nothing(path):
    with open(path, "w") as fh:
        json.dump({"RISK_PCT": 4, "TAKE_PROFIT": 9}, fh)  # one valid, one invalid
    assert ss.load(path) == {}
    namespace = dict(ss.defaults())
    ss.apply_overrides(namespace, path)
    assert namespace == ss.defaults()


@pytest.mark.parametrize("content", ["{not json", "[1, 2]", '"text"', '{"RISK_PCT": "4"}x', ""])
def test_broken_files_give_empty_overrides(path, content):
    with open(path, "w") as fh:
        fh.write(content)
    assert ss.load(path) == {}


def test_missing_file_is_empty(path):
    assert ss.load(path) == {}


def test_apply_overrides_never_raises(path):
    namespace = {"RISK_PCT": 5.0}  # missing most keys: cross-field check cannot run
    with open(path, "w") as fh:
        json.dump({"RISK_PCT": 4}, fh)
    ss.apply_overrides(namespace, path)
    assert namespace == {"RISK_PCT": 5.0}


def test_config_module_applies_overrides(monkeypatch, tmp_path):
    target = tmp_path / "strategy_settings.json"
    target.write_text(json.dumps({"RISK_PCT": 4, "SHORT_DELTA": 0.12}))
    monkeypatch.setattr(ss, "SETTINGS_PATH", str(target))
    import config

    config = importlib.reload(config)
    assert config.RISK_PCT == 4 and config.SHORT_DELTA == 0.12
    assert config.WING_WIDTH == 5


def test_config_module_ignores_invalid(monkeypatch, tmp_path):
    target = tmp_path / "strategy_settings.json"
    target.write_text(json.dumps({"RISK_PCT": 4, "MAX_CONTRACTS": 5000}))
    monkeypatch.setattr(ss, "SETTINGS_PATH", str(target))
    import config

    config = importlib.reload(config)
    assert config.RISK_PCT == 5.0 and config.MAX_CONTRACTS == 50


def test_settings_path_does_not_depend_on_cwd(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert os.path.isabs(ss.SETTINGS_PATH)
    assert os.path.dirname(ss.SETTINGS_PATH) == os.path.dirname(os.path.abspath(ss.__file__))


def test_atomic_save(path, monkeypatch):
    ss.save({"RISK_PCT": 4.0}, path)

    def boom(*_a, **_k):
        raise OSError("disk full")

    monkeypatch.setattr(ss.os, "replace", boom)
    with pytest.raises(OSError):
        ss.save({"RISK_PCT": 3.0}, path)
    assert ss.load(path) == {"RISK_PCT": 4.0}
    assert [f for f in os.listdir(os.path.dirname(path)) if f.startswith(".settings-")] == []


def test_delete(path):
    assert ss.delete(path) is False
    ss.save({"RISK_PCT": 4.0}, path)
    assert ss.delete(path) is True and not os.path.exists(path)
