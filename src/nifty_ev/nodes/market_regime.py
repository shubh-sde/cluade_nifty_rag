from __future__ import annotations

from ..models import MarketRegime, NiftyStateV3, TrendBias


def market_regime_node(state: NiftyStateV3) -> dict:
    """
    N03 — Market regime + trend bias (simplified).
    """
    vix_value = state.vix.value if state.vix else 0.0

    if vix_value >= 18:
        regime = MarketRegime.HIGH_VOL
    elif vix_value <= 12:
        regime = MarketRegime.LOW_VOL
    else:
        regime = MarketRegime.NORMAL

    # Very simple placeholder: neutral trend
    trend = TrendBias.NEUTRAL

    return {"regime": regime, "trend": trend}

