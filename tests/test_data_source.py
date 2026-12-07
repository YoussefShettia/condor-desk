"""Tests for webapp/data_source.py: demo determinism and the read-only promise of live mode.

SCAFFOLD: planned tests listed; unskip by deleting ``pytestmark`` once data_source.py is implemented.

Planned tests
-------------
* test_demo_is_deterministic            two DemoSource instances give identical journal and account
* test_demo_needs_no_keys               builds with an empty environment and no alpaca-py installed
* test_build_defaults_to_demo           an unknown or missing MODE falls back to demo, never live
* test_live_source_only_reads           fake Alpaca client: only get_* calls are made; no submit/cancel/replace
* test_live_positions_sorted_by_strike  puts before calls, by strike (not alphabetical by the letter C/P)
* test_live_error_becomes_source_error  a client that raises gives SourceError, which pages render as a banner
* test_live_refuses_non_paper_keys      ALPACA_PAPER=false raises instead of connecting
"""

import pytest

pytestmark = pytest.mark.skip(reason="scaffold: webapp/data_source.py is not implemented yet")
