"""Regression tests, one per accepted finding from the independent (second-model) review.

Each test exists because a review finding was reproduced and accepted. Keep the name tied to the finding so the
audit trail in docs/06-ai-workflow.md §6.4 points somewhere real.

SCAFFOLD: add a test as each finding is accepted (see docs/06-ai-workflow.md §6.4).

Planned tests (names follow the shape of the finding)
-----------------------------------------------------
* test_stop_loss_floor_cannot_self_trigger   a normal fill at the mid cannot trip the stop on the next check
* test_simulator_entry_respects_min_credit   the entry concession is capped, and a trade below MIN_CREDIT is skipped
* test_host_header_allowlist                 Host: evil.example is 400, and the 400 page is plain text
* test_non_ascii_csrf_is_400                 a non-ASCII CSRF value gives 400, not a 500
* test_huge_number_in_settings_is_rejected   an enormous integer is a validation error, not an OverflowError
* test_csv_formula_guard_all_columns         every column is guarded, empty cells stay empty, plain numbers stay
* test_demo_clock_not_frozen                 the demo clock advances with the minute cache key
* test_no_false_changed_labels               after a failed save no field is labelled "Changed"
* test_cache_control_no_store                every response carries Cache-Control: no-store
* test_live_positions_sorted_by_strike       display order matches the planner and the bot
"""

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: no review findings triaged yet")
