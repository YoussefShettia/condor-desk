"""Tests for strategy_settings.py: the module that stands between a web form and the live bot's risk.

SCAFFOLD: planned tests listed; unskip by deleting ``pytestmark`` once strategy_settings.py is implemented.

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

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: strategy_settings.py is not implemented yet")
