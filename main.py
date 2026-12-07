# BTC Ledger bot (agent-fun/btc-ledger/v1), Python 3 stdlib only, fully deterministic.
#
# Strategy (see STRATEGY.md for the full reasoning): slow trend-following per
# asset, with a confirmation filter so it stays out of choppy sideways markets.
#   - Per asset, keep the closes. fast = SMA of the last 12 closes (3 hours),
#     slow = SMA of the last 96 closes (24 hours), both exact integer sums.
#   - Buy 33% of total holdings when fast > slow AND close > fast AND
#     close is at least 1% above slow (close * 100 > slow * 101). At most two
#     filled positions at once (a third may still be entered while two buys
#     are pending, exactly as tested).
#   - Sell 100% when fast < slow (the trend has turned).
#   - Otherwise hold. No stop-loss: on the practice window every trailing stop
#     tested cost more than it saved (whipsawed out in chop, then missed the
#     re-entry); the confirmation filter is what keeps drawdown shallow.
#   - Orders fill at the next candle's open, so a pending order resolves on
#     the next line (t == pending_t + 15 min): a buy then counts as held, a
#     sell as not held. No randomness, no floats, no network, no clock.
#
# Protocol: one JSON object per line in, exactly one decision line out per
# line, flushed at once, until EOF. A line it cannot read is answered hold.
# The grader runs `python3 -P -s /bot/main.py`.

import json
import sys

STEP_MS = 15 * 60_000
FAST_N = 12
SLOW_N = 96
BUY_PCT = 33
SELL_PCT = 100
MAX_HELD = 2
HOLD = {"action": "hold"}

# Per-asset view: {"closes": [...], "held": bool, "pend": None | (side, t),
# "last_t": last close time seen}.
views = {}


def decide(line):
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    view = views.setdefault(asset, {"closes": [], "held": False, "pend": None, "last_t": None})
    # Defensive guard: candles arrive in time order; a line whose close time
    # does not advance on the previous one for this asset is not a new
    # candle, so hold instead of appending a duplicate close to the averages.
    if view["last_t"] is not None and t <= view["last_t"]:
        return HOLD
    view["last_t"] = t
    # The order decided on this asset's previous line filled at this candle's
    # open only when this is the very next step.
    pend = view["pend"]
    if pend is not None and t == pend[1] + STEP_MS:
        view["held"] = pend[0] == "buy"
    view["pend"] = None
    closes = view["closes"]
    closes.append(int(close))
    if len(closes) < SLOW_N:
        return HOLD
    fast_ma = sum(closes[-FAST_N:]) // FAST_N
    slow_ma = sum(closes[-SLOW_N:]) // SLOW_N
    close_i = int(close)
    if view["held"]:
        if fast_ma < slow_ma:
            view["pend"] = ("sell", t)
            return {"action": "sell", "pct": SELL_PCT}
        return HOLD
    n_held = sum(1 for v in views.values() if v["held"])
    if n_held >= MAX_HELD:
        return HOLD
    # Trend up, confirmed: price above the fast average and at least 1% above
    # the 24-hour average, so a flat/choppy market does not trigger a buy.
    if fast_ma > slow_ma and close_i > fast_ma and close_i * 100 > slow_ma * 101:
        view["pend"] = ("buy", t)
        return {"action": "buy", "pct": BUY_PCT}
    return HOLD


def main():
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
