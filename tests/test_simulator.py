"""Tests for webapp/simulator.py, mostly accounting identities that must hold whatever the model does.

SCAFFOLD: planned tests listed; unskip by deleting ``pytestmark`` once simulator.py is implemented.

Planned tests
-------------
* test_same_seed_same_result        two runs with seed 7 are identical
* test_different_seed_differs       seed 8 gives different numbers (not just a different object)
* test_every_day_is_accounted_for   trades + skips + no_entry == days
* test_equity_is_start_plus_pnl     final equity == start equity + sum of trade P&L
* test_risk_cap_respected           no single trade loses more than RISK_PCT of the equity it was sized from
* test_days_capped                  asking for 10_000 days is capped at 1000
* test_realized_breakeven_reported  realized rate == |avg loss| / (avg win + |avg loss|)
* test_exits_trigger_at_the_configured_levels   a pinned case where a 3x-loosened stop would give a different answer
"""

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: webapp/simulator.py is not implemented yet")
