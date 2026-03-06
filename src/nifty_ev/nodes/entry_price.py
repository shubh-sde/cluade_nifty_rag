from __future__ import annotations

from ..models import NiftyStateV3


def entry_price_node(state: NiftyStateV3) -> dict:
    """
    N06 — Entry price refinement.
    """
    if state.chain is None or not state.candidates:
        return {}

    updated_candidates = []
    for c in state.candidates:
        legs = state.chain.chain.get(c.strike)
        if legs is None:
            updated_candidates.append(c)
            continue
        ce_leg, pe_leg = legs
        mid = ce_leg.mid_price if c.option_type == "CE" else pe_leg.mid_price
        updated_candidates.append(c.model_copy(update={"mid_entry": mid}))

    return {"candidates": updated_candidates}

