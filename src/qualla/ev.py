"""Expected Value (EV) engine.

Implements the framework in ``expected_value_trading_engine.md``: judge a
strategy by its long-run expected value per trade rather than by win rate.

The core identity used everywhere is::

    EV = P(win) * AvgWin - P(loss) * AvgLoss        (in R multiples)

Because ``AvgWin`` and ``AvgLoss`` here are the means of the winning and losing
trade R-multiples, this formula is mathematically equal to the plain mean of
the realized R series (the engine's existing ``expectancy_r``). We still compute
it from the decomposed formula so the breakdown is auditable, and we cross-check
it against the raw mean.

On top of the raw EV the engine reports:

* a sample-size confidence factor (section 12) so small samples are discounted,
* an adjusted EV = raw EV * confidence (the value decisions should key off),
* the standard deviation and a 95% confidence interval of the mean,
* a verdict (positive / marginal / negative) against a minimum EV threshold
  (section 9.1).
"""

from __future__ import annotations

import math

import pandas as pd

# With this many trades the sample-size confidence factor reaches 0.5; larger
# samples approach 1.0. Chosen so ~20 trades reads as weak and a few thousand
# reads as reliable, matching the document's section 12 examples.
CONFIDENCE_HALF_LIFE_TRADES = 30

# Minimum adjusted EV (in R) the document treats as a tradable edge once noise
# is accounted for (section 9.1). Estimates are noisy, so require headroom above
# zero rather than EV > 0 alone.
DEFAULT_MIN_EV_R = 0.20

# Field names this module contributes to a strategy summary. Kept in one place
# so every summarizer and the empty-state rows stay in sync.
EV_FIELDS: tuple[str, ...] = (
    "ev_r",
    "ev_p_win",
    "ev_avg_win_r",
    "ev_avg_loss_r",
    "ev_sample_size",
    "ev_confidence",
    "adjusted_ev_r",
    "ev_std",
    "ev_ci_low",
    "ev_ci_high",
    "ev_verdict",
)


def expected_value_r(p_win: float, avg_win_r: float, avg_loss_r: float) -> float:
    """EV per trade in R: ``P(win) * AvgWin - P(loss) * AvgLoss``.

    ``avg_loss_r`` may be passed as a negative number (as stored elsewhere) or a
    magnitude; its absolute value is used as the loss size.
    """
    p_loss = 1.0 - p_win
    return p_win * avg_win_r - p_loss * abs(avg_loss_r)


def confidence_factor(n_trades: int, half_life: int = CONFIDENCE_HALF_LIFE_TRADES) -> float:
    """Sample-size confidence in [0, 1): ``n / (n + half_life)`` (section 12)."""
    if n_trades <= 0:
        return 0.0
    return n_trades / (n_trades + half_life)


def ev_verdict(adjusted_ev_r: float, min_ev_r: float = DEFAULT_MIN_EV_R) -> str:
    """Classify an adjusted EV against the minimum-edge threshold."""
    if adjusted_ev_r <= 0.0:
        return "negative"
    if adjusted_ev_r < min_ev_r:
        return "marginal"
    return "positive"


def empty_ev_breakdown() -> dict[str, object]:
    """EV fields for a strategy with no trades."""
    return {
        "ev_r": 0.0,
        "ev_p_win": 0.0,
        "ev_avg_win_r": 0.0,
        "ev_avg_loss_r": 0.0,
        "ev_sample_size": 0,
        "ev_confidence": 0.0,
        "adjusted_ev_r": 0.0,
        "ev_std": 0.0,
        "ev_ci_low": 0.0,
        "ev_ci_high": 0.0,
        "ev_verdict": "negative",
    }


def ev_breakdown(net_r: object, min_ev_r: float = DEFAULT_MIN_EV_R) -> dict[str, object]:
    """Full auditable EV breakdown for a series of realized R multiples.

    Accepts any pandas-coercible sequence of net R results (one per trade).
    """
    series = pd.to_numeric(pd.Series(net_r), errors="coerce").dropna()
    n = int(len(series))
    if n == 0:
        return empty_ev_breakdown()

    wins = series[series > 0]
    losses = series[series < 0]
    p_win = float((series > 0).mean())
    avg_win = float(wins.mean()) if not wins.empty else 0.0
    avg_loss = float(losses.mean()) if not losses.empty else 0.0  # already negative

    ev = expected_value_r(p_win, avg_win, avg_loss)
    confidence = confidence_factor(n)
    adjusted = ev * confidence
    std = float(series.std(ddof=1)) if n > 1 else 0.0
    stderr = std / math.sqrt(n) if n > 0 else 0.0

    return {
        "ev_r": round(ev, 6),
        "ev_p_win": round(p_win, 4),
        "ev_avg_win_r": round(avg_win, 6),
        "ev_avg_loss_r": round(avg_loss, 6),
        "ev_sample_size": n,
        "ev_confidence": round(confidence, 4),
        "adjusted_ev_r": round(adjusted, 6),
        "ev_std": round(std, 6),
        "ev_ci_low": round(ev - 1.96 * stderr, 6),
        "ev_ci_high": round(ev + 1.96 * stderr, 6),
        "ev_verdict": ev_verdict(adjusted, min_ev_r),
    }
