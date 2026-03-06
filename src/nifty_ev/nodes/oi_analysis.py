from __future__ import annotations

from ..models import NiftyStateV3, OIAnalysisOutput


def oi_analysis_node(state: NiftyStateV3) -> dict:
    """
    N04 — Basic OI analysis.
    """
    if state.chain is None:
        return {}

    support_levels: list[int] = []
    resistance_levels: list[int] = []

    for strike, (ce, pe) in state.chain.chain.items():
        if pe.oi > 0:
            support_levels.append(strike)
        if ce.oi > 0:
            resistance_levels.append(strike)

    oi_output = OIAnalysisOutput(
        support_levels=sorted(set(support_levels)),
        resistance_levels=sorted(set(resistance_levels)),
        comment="Simplified OI map from chain data",
    )

    return {"oi": oi_output}

