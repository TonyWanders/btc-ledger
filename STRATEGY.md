# Strategy

One position at a time, all-in (100% of holdings), chosen by cross-sectional
momentum: after a 48-candle (12 hour) warmup, the bot buys whichever of ETH,
SOL or RAY (quoted in BTC) has the strongest 48-candle return, provided it is
positive, deciding on that asset's own line using the latest closes seen.

Exit is drawdown-guarded, matching the score (final BTC x (1 - worst
drawdown)): sell 100% when the held asset falls 4% below its peak close since
entry, or when its 8-candle (2 hour) momentum drops below -2%. After a sale
the bot cools down for 2 steps before it can re-enter, which limits fee churn
(0.3% per trade). It never shorts and never holds more than one asset, so a
single bad leg cannot compound across positions.

Parameters were chosen by backtesting on the kit's practice window
(2026-12-01 to 2026-12-04, 288 steps) against momentum, EMA-trend and
dip-buying families at several lookbacks, sizes and exits; the 48/8/4%
configuration scored about 1.069 (final about 1.088 BTC, worst drawdown
about 1.8%, 1 filled trade in practice) and favoured shallow drawdown over
trade count. A late-window guard buys 20% if no trade has filled by step 270,
so the entry always clears the one-trade minimum bar. Deterministic, stdlib
only, no network.
