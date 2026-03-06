from __future__ import annotations

from typing import List

from ..models import CandidateStrike, NiftyStateV3


def strike_selection_node(state: NiftyStateV3) -> dict:
    """
    N05 — Strike selection.
    """
    if state.chain is None or state.em is None:
        return {}

    candidates: List[CandidateStrike] = []
    atm = state.chain.atm

    strikes = sorted(state.chain.chain.keys())
    window = [s for s in strikes if abs(s - atm) <= 500]

    for strike in window:
        ce_leg, pe_leg = state.chain.chain[strike]

        # CE
        ce_mid = ce_leg.mid_price
        ce_spread_pct = (ce_leg.ask - ce_leg.bid) / ce_leg.ltp * 100 if ce_leg.ltp else 0
        ce_liquid = ce_leg.volume > 500 and ce_spread_pct <= 5
        ce_candidate = CandidateStrike(
            strike=strike,
            option_type="CE",
            ltp=ce_leg.ltp,
            mid_entry=ce_mid,
            delta=ce_leg.delta,
            theta_per_day=ce_leg.theta,
            iv_rank=50.0,
            is_liquid=ce_liquid,
        )
        ce_candidate.is_in_profit_zone = (
            state.em.ce_profit_zone[0]
            <= ce_candidate.breakeven
            <= state.em.ce_profit_zone[1]
        )
        if ce_candidate.is_liquid and ce_candidate.is_in_profit_zone:
            candidates.append(ce_candidate)

        # PE
        pe_mid = pe_leg.mid_price
        pe_spread_pct = (pe_leg.ask - pe_leg.bid) / pe_leg.ltp * 100 if pe_leg.ltp else 0
        pe_liquid = pe_leg.volume > 500 and pe_spread_pct <= 5
        pe_candidate = CandidateStrike(
            strike=strike,
            option_type="PE",
            ltp=pe_leg.ltp,
            mid_entry=pe_mid,
            delta=pe_leg.delta,
            theta_per_day=pe_leg.theta,
            iv_rank=50.0,
            is_liquid=pe_liquid,
        )
        pe_candidate.is_in_profit_zone = (
            state.em.pe_profit_zone[0]
            <= pe_candidate.breakeven
            <= state.em.pe_profit_zone[1]
        )
        if pe_candidate.is_liquid and pe_candidate.is_in_profit_zone:
            candidates.append(pe_candidate)

    skip_reason = state.skip_reason
    if not candidates and skip_reason is None:
        skip_reason = "SKIP_NO_VALID_STRIKES"

    return {"candidates": candidates, "skip_reason": skip_reason}

