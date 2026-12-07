[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/maumancing111-cell/btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/maumancing111-cell/btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

# BTC Ledger — slow trend bot

A bot for the make.fun [BTC Ledger: Trade 3 Assets, Keep the Most BTC](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) bounty. It starts with 1 BTC of paper money and trades ETH, SOL and RAY against BTC on 15-minute candles, judged on the BTC it finishes with times one minus its worst drawdown.

## The bot

`main.py` (Python 3, standard library only, fully deterministic — pure integer arithmetic, no randomness, no floats, no network) is a slow trend-follower with a confirmation filter:

- Per asset it tracks the SMA of the last 12 closes (3 hours) and the last 96 closes (24 hours).
- **Buy 33%** of total holdings when the fast average is above the slow average, the close is above the fast average, and the close is at least 1% above the slow average — so flat, choppy markets do not trigger a trade.
- **Sell 100%** when the fast average crosses back below the slow average.
- Otherwise hold. At most two filled positions at once. No stop-loss: every trailing stop tested on the practice window cost more than it saved.

See [STRATEGY.md](STRATEGY.md) for the full reasoning, the variants tested, and the practice scores.

## Practice result (kit dataset, 2026-12-01 → 2026-12-04, 288 steps)

| | Score | Final BTC | Worst drawdown | Trades |
|---|---|---|---|---|
| **This bot** | **1.0407 BTC** | 1.0613 BTC | 1.95% | 5 |
| Hold (no trades) | 1.0000 BTC | 1.0000 BTC | 0.00% | 0 |
| Momentum baseline (kit) | 0.6209 BTC | 0.7880 BTC | 21.20% | 440 |
| Buy-and-hold 33% each | 1.0544 BTC | 1.0809 BTC | 2.45% | 3 |

Split check (same bot, halves of the practice window): first half (flat) 0.9939 with 1 trade, second half (rally) 1.0294 with 3 trades. The bot loses little when the market goes nowhere and captures most of a rally — that is the behaviour the final window needs, since it is recorded after entries close and will not look like the practice window.

## Run it

```sh
python3 -P -s main.py < candles.ndjson
```

One JSON candle line in per line (protocol `agent-fun/btc-ledger/v1`), one decision line out per line, exit on EOF. Runs the whole 288-step practice window in under a second.
