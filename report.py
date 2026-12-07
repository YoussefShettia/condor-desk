"""Print the bot's track record from journal/trades.csv and compare it with simply holding SPY.

Condor Desk supersedes this for daily use (dashboard + analytics), but the CLI stays because it is the quickest
check when SSH'd into the server.

SCAFFOLD: shares its statistics with ``webapp.analytics.summary`` so there is one definition of win rate and
drawdown in the project.

TODO: implement ``main()`` to print: closed trades, win rate, total P&L, max drawdown, best/worst day, and the
buy-and-hold comparison over the same window.
"""

from __future__ import annotations


def main() -> None:
    raise NotImplementedError("report CLI not implemented in this scaffold")


if __name__ == "__main__":
    main()
