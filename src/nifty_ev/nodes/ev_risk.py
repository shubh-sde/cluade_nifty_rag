from __future__ import annotations

from typing import Optional, Tuple

from ..models import EVRiskOutput, EVVerdict, NiftyStateV3


def _pick_best(
    ce_ev: Optional[EVRiskOutput], pe_ev: Optional[EVRiskOutput]
) -> Tuple[Optional[EVRiskOutput], str]:
    best = None
    side = "NONE"
    if ce_ev and (best is None or ce_ev.ev > best.ev):
        best = ce_ev
        side = "CE_BUY"
    if pe_ev and (best is None or pe_ev.ev > best.ev):
        best = pe_ev
        side = "PE_BUY"
    return best, side


def ev_risk_node(state: NiftyStateV3) -> dict:
    """
    N08 — EV and risk gate.
    """
    if not state.candidates or state.spec is None:
        return {}

    ce_candidate = next((c for c in state.candidates if c.option_type == "CE"), None)
    pe_candidate = next((c for c in state.candidates if c.option_type == "PE"), None)

    ce_ev: Optional[EVRiskOutput] = None
    pe_ev: Optional[EVRiskOutput] = None

    if ce_candidate:
        entry = ce_candidate.mid_entry
        sl = entry * 0.6  # 40% risk
        ce_ev = EVRiskOutput(
            candidate=ce_candidate,
            entry_mid=entry,
            stop_loss=sl,
            max_qty_lots=1,
        )

    if pe_candidate:
        entry = pe_candidate.mid_entry
        sl = entry * 0.6
        pe_ev = EVRiskOutput(
            candidate=pe_candidate,
            entry_mid=entry,
            stop_loss=sl,
            max_qty_lots=1,
        )

    best, _ = _pick_best(ce_ev, pe_ev)
    skip_reason = state.skip_reason

    if best is None:
        if skip_reason is None:
            skip_reason = "SKIP_NO_VALID_STRIKES"
    elif best.ev_verdict == EVVerdict.SKIP or best.rr < 1.5:
        if skip_reason is None:
            skip_reason = "SKIP_NEGATIVE_EV" if best.ev <= 0 else "SKIP_POOR_RR"

    return {
        "ce_ev": ce_ev,
        "pe_ev": pe_ev,
        "skip_reason": skip_reason,
    }

