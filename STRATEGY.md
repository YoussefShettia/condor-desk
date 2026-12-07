# The 0DTE SPY Iron Condor

An automated options strategy run on an Alpaca paper account that started with $100,000. The rules live in
`config.py`; the bot follows them on its own with no human input.

## The idea

Most days, SPY (an S&P 500 index fund) doesn't move very far. An **iron condor** is a bet that SPY will finish the
day inside a range. The bot sells options just outside that range and gets paid up front. If SPY stays inside,
those options expire worthless and the bot keeps the money.

"0DTE" means **zero days to expiration**: every trade opens and closes on the same day.

## The rules

| Step | Rule |
|---|---|
| When | Once a day, between 30 and 90 minutes after the open (10:00–11:00am ET) |
| Sit out | If SPY has already moved more than 1% from yesterday's close |
| What to sell | The put and the call with roughly a **10% chance** of finishing in the money (10-delta) |
| Protection | Buy a put and a call **$5 further out**, so the most the trade can lose is capped |
| Minimum pay | Skip unless the trade pays at least $0.20 per share |
| Size | Enough contracts that the absolute worst case costs at most **5% of the account** |
| Take profit | Close once half the money collected has been earned |
| Stop loss | Close if the trade costs twice what was collected to undo (lose about 1x the credit) |
| End of day | Close everything by about 3:10pm ET, no matter what |

## Why this is risky

- **It wins often but small, and loses rarely but bigger.** A single sharp move can wipe out many days of gains.
- **The odds are tighter than they look.** Each short option has about a 10% chance of finishing in the money, but
  the whole condor stays inside its range only about 80% of the time, and SPY touching a short strike during the
  day is more common still. Because a stop-loss costs about twice what a take-profit earns, the bot needs to win
  roughly **2 trades out of 3 just to break even** on paper.
- **Prices are approximate.** The free data feed gives approximate option quotes. The bot ignores quotes that look
  broken or too wide, but its exit decisions still rely on approximate prices.
- **It only checks periodically**, so a fast move can blow past the stop before the bot reacts.
- It earns nothing on days it sits out, and it doesn't share in the market's long-term growth.
- **It hasn't been backtested.** Free data doesn't include the historical intraday option prices that would
  require. The paper results *are* the test.

## Files

- `bot.py`: the trader. It opens, watches, or closes the day's trade.
- `config.py`: every number in the table above.
- `journal/trades.csv`: a log of every trade, with the reason for it.
- `report.py`: prints the track record and compares it with holding SPY.
- `bot.log`: a detailed log.
