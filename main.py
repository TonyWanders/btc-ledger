"""BTC Ledger bot: 48-step cross-sectional momentum, one position, drawdown-guarded exit.

Protocol agent-fun/btc-ledger/v1: one JSON candle line in (ETH/SOL/RAY quoted in BTC,
15-minute), one JSON decision line out, flushed, until stdin ends. Stdlib only, deterministic.
"""
import json
import sys

STEP = 900_000
LOOK = 48          # 12h momentum window
EXIT_LOOK = 8      # 2h momentum for exit
TRAIL = 0.04       # 4% trailing stop from peak close since entry
COOL_STEPS = 2
ASSETS = ("ETH", "SOL", "RAY")

hist = {a: [] for a in ASSETS}   # closes as floats (ratios only; exactness not needed)
held = None                      # asset held (filled)
pending = None                   # (side, asset, t) awaiting next-step fill
peak = 0.0
cool_until_t = 0
steps_seen = set()
traded = False


def momentum(asset, look):
    h = hist[asset]
    if len(h) <= look or h[-1 - look] <= 0:
        return None
    return h[-1] / h[-1 - look] - 1.0


def decide(line):
    global held, pending, peak, cool_until_t, traded
    try:
        c = json.loads(line)
        asset, t = c["asset"], c["t"]
        close = float(c["close"])
    except Exception:
        return {"action": "hold"}
    if asset not in hist or not isinstance(t, int) or close <= 0:
        return {"action": "hold"}
    steps_seen.add(t)
    # Resolve pending fill: fills only if this is that asset's very next step.
    if pending is not None and pending[1] == asset:
        side, _, pt = pending
        pending = None
        if t == pt + STEP:
            traded = True
            if side == "buy":
                held, peak = asset, close
            else:
                held, peak = None, 0.0
                cool_until_t = t + COOL_STEPS * STEP
    hist[asset].append(close)

    if held is not None:
        if asset != held:
            return {"action": "hold"}
        peak = max(peak, close)
        mom8 = momentum(asset, EXIT_LOOK)
        if close < peak * (1 - TRAIL) or (mom8 is not None and mom8 < -0.02):
            pending = ("sell", asset, t)
            return {"action": "sell", "pct": 100}
        return {"action": "hold"}

    if pending is not None or t < cool_until_t:
        return {"action": "hold"}

    # Final-step guard: never issue a buy at step count >=287 of the 288-step
    # window; it could not fill and settle, and an unfilled last-step order
    # must not be relied on to satisfy the minimum-trade requirement.
    if len(steps_seen) >= 287:
        return {"action": "hold"}

    # Minimum-bar guard: guarantee at least one filled trade late in the 288-step window.
    if not traded and len(steps_seen) >= 270:
        pending = ("buy", asset, t)
        return {"action": "buy", "pct": 20}

    # Cross-sectional momentum: buy only the strongest asset, on its own line.
    moms = {a: momentum(a, LOOK) for a in ASSETS}
    if any(m is None for m in moms.values()):
        return {"action": "hold"}
    best = max(ASSETS, key=lambda a: moms[a])
    if best == asset and moms[asset] > 0:
        pending = ("buy", asset, t)
        return {"action": "buy", "pct": 100}
    return {"action": "hold"}


def main():
    out = sys.stdout
    for raw in sys.stdin.buffer:
        line = raw.decode("utf-8", errors="replace").strip()
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
