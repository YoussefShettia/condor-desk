"""Tests for webapp/analytics.py: statistics over journal rows, including malformed input.

SCAFFOLD: planned tests listed; unskip by deleting ``pytestmark`` once analytics.py is implemented.

Planned tests
-------------
* test_us1_summary                 closed/wins/losses/win rate/total/avg win/avg loss over the fixture rows
* test_us1_max_drawdown           a known peak-to-trough sequence gives an exact, negative number
* test_us2_filter_by_action       only close rows; only skip rows
* test_us2_filter_by_date_range   inclusive start and end
* test_us2_bad_date_ignored       "yesterday" returns (rows unchanged, one warning), never an exception
* test_skipped_days_counted       skip rows counted, never counted as losses
* test_malformed_rows_skipped     blank pnl, "n/a" pnl, missing keys, unknown action
* test_csv_safe                   '=cmd' and '@sum' prefixed, 'RQ=' untouched, '' stays '', -3 stays -3
* test_empty_journal              zeros everywhere, no ZeroDivisionError
"""

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: webapp/analytics.py is not implemented yet")
