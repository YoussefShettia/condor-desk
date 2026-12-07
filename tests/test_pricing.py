"""Tests for webapp/pricing.py, written against independent oracles rather than the module's own formulas.

SCAFFOLD: planned tests listed; unskip by deleting ``pytestmark`` once pricing.py is implemented.

Planned tests
-------------
* test_put_call_parity        C - P == S - K, exactly, for a grid of spots, strikes, vols and times
* test_delta_difference_is_one delta('C') - delta('P') == 1 for every input
* test_intrinsic_at_expiry    price at 0 minutes == max(0, S-K) for calls and max(0, K-S) for puts
* test_delta_bounds           0 < delta('C') < 1 and -1 < delta('P') < 0
* test_strike_for_delta       the returned strike's |delta| is the closest of the $1 grid, and ties go outward
* test_t_years                330 minutes == 330 / (390 * 252)
"""

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: webapp/pricing.py is not implemented yet")
