"""Tests for webapp/planner.py: the module that must agree with the bot.

SCAFFOLD: planned tests listed; unskip by deleting ``pytestmark`` once planner.py is implemented.

Planned tests
-------------
* test_fr7_sizes_from_worst_accepted_credit   size(102_000, 5, 0.40, 5, 50) == 10 (best credit would give 11)
* test_fr7_respects_max_contracts             a huge equity still caps at MAX_CONTRACTS
* test_fr7_zero_when_budget_too_small         equity too small returns 0, never a negative or fractional size
* test_fr9_breakeven_win_rate                 (TP 0.5, SL 2.0) == 2/3; formula, not a hard-coded table
* test_us4_legs_in_order                      buy put < sell put < sell call < buy call, each delta on the right side
* test_us4_credit_matches_legs                credit == sum of short prices - sum of long prices
* test_fr8_skips_on_move_gate                 prev_close 588 with spot 600 gives "moved +2.04%"
* test_fr8_skips_below_min_credit             low vol/time produces a skip reason
* test_us5_payoff_endpoints                   at spot +/- far the P&L is exactly width - credit
* test_plan_still_returned_when_skipped       the skip reason and the plan are both present
"""

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: webapp/planner.py is not implemented yet")
