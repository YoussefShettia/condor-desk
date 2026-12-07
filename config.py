"""Every number the trading bot uses. Change these, or override them from Condor Desk.

Overrides saved by the web app live in strategy_settings.json. Every value is range-checked; if any is invalid
the file is ignored and the defaults below stay in force.
"""

UNDERLYING = "SPY"

# Entry window, in minutes after the opening bell (skips the chaotic first half hour).
ENTRY_START_MINUTES = 30
ENTRY_END_MINUTES = 90

# Sell the put and call whose delta is closest to this. Each one alone has roughly a 10% chance of
# finishing in the money, so the whole condor finishes inside its range only about 80% of the time.
SHORT_DELTA = 0.10
# Distance in dollars from each short strike to its protective long strike.
WING_WIDTH = 5
# Skip the day if the whole condor pays less than this per share.
MIN_CREDIT = 0.20
# Skip the day if SPY has already moved more than this % from yesterday's close.
MAX_MOVE_PCT = 1.0

# Size the trade so the worst case (price blows through a wing) loses at most this % of equity.
RISK_PCT = 5.0
MAX_CONTRACTS = 50

# Close when the cost to buy back is at or below this fraction of the credit (keep 50%).
TAKE_PROFIT = 0.50
# Close when the cost to buy back reaches this multiple of the credit (lose about 1x the credit).
STOP_LOSS = 2.0
# Close everything this many minutes before the closing bell, whatever happens.
EXIT_MINUTES_BEFORE_CLOSE = 50

# Ignore any option quote whose bid-ask spread is wider than this (dollars per share).
MAX_LEG_SPREAD = 0.20

# How often the bot checks the market (seconds).
CHECK_SECONDS = 20

# How long to wait for each limit price before trying a less favorable one.
FILL_WAIT_SECONDS = 20
# How long to wait for Alpaca to confirm a cancel or a market order fill.
CONFIRM_WAIT_SECONDS = 30

# Overrides saved from the Condor Desk web app (strategy_settings.json).
from strategy_settings import apply_overrides  # noqa: E402

apply_overrides(globals())
