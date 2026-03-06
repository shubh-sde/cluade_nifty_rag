from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..models import (
    EVRiskOutput,
    FinalRecommendation,
    MarketRegime,
    NiftyStateV3,
    TrendBias,
)


def _best_side(ce_ev: EVRiskOutput | None, pe_ev: EVRiskOutput | None) -> tuple[str, EVRiskOutput | None]:
    if ce_ev is None and pe_ev is None:
        return "NONE", None
    if ce_ev is None:
        return "PE_BUY", pe_ev
    if pe_ev is None:
        return "CE_BUY", ce_ev
    return ("CE_BUY", ce_ev) if ce_ev.ev >= pe_ev.ev else ("PE_BUY", pe_ev)


def output_synthesis_node(state: NiftyStateV3) -> dict:
    """
    N09 — Final recommendation assembly.
    """
    spot = state.chain.underlying if state.chain else 0.0
    vix = state.vix.value if state.vix else 0.0
    pcr = state.chain.pcr if state.chain else 0.0
    trend = state.trend or TrendBias.NEUTRAL
    regime = state.regime or MarketRegime.NORMAL

    trade_type, best = _best_side(state.ce_ev, state.pe_ev)
    skip_reason = state.skip_reason

    if best is None or best.ev <= 0 or skip_reason is not None:
        trade_type = "NONE"

    ist = ZoneInfo("Asia/Kolkata")
    now = datetime.now(tz=ist)
    valid_until = now + timedelta(minutes=5)

    em_1sigma = state.em.em_1sigma if state.em else 0.0
    lower = spot - em_1sigma
    upper = spot + em_1sigma
    expected_range = f"{lower:.0f}–{upper:.0f}"

    if trade_type == "NONE":
        rec = FinalRecommendation(
            spot=spot,
            trend=trend,
            regime=regime,
            vix=vix,
            pcr=pcr,
            em_1sigma=em_1sigma,
            expected_range=expected_range,
            trade_type="NONE",
            ce=state.ce_ev,
            pe=state.pe_ev,
            combined_strategy="NO_TRADE",
            best_trade_ev=best.ev if best else 0.0,
            best_trade_pop=best.candidate.pop if best else 0.0,
            best_breakeven=best.candidate.breakeven if best else 0.0,
            theta_risk="HIGH",
            iv_crush_risk="MED",
            entry_price=best.entry_mid if best else 0.0,
            stop_loss=best.stop_loss if best else 0.0,
            target_1=best.target_1 if best else 0.0,
            target_2=best.target_2 if best else 0.0,
            target_3=best.target_3 if best else 0.0,
            lot_size=state.spec.lot_size if state.spec else 50,
            max_lots=best.max_qty_lots if best else 0,
            exit_mode=best.theta_exit_mode if best else "scalp",
            valid_until_ist=valid_until,
            overall_confidence=state.confluence.net_confidence if state.confluence else 0.0,
            active_addons=[s.name for s in state.confluence.signals] if state.confluence else [],
            warnings=[],
            skip_reason=skip_reason or "SKIP_NEGATIVE_EV",
            trace_id="",
        )
        return {"recommendation": rec}

    rec = FinalRecommendation(
        spot=spot,
        trend=trend,
        regime=regime,
        vix=vix,
        pcr=pcr,
        em_1sigma=em_1sigma,
        expected_range=expected_range,
        trade_type=trade_type,
        ce=state.ce_ev,
        pe=state.pe_ev,
        combined_strategy=trade_type,
        best_trade_ev=best.ev,
        best_trade_pop=best.candidate.pop,
        best_breakeven=best.candidate.breakeven,
        theta_risk="LOW" if best.candidate.theta_survival_d > 1 else "HIGH",
        iv_crush_risk="MED",
        entry_price=best.entry_mid,
        stop_loss=best.stop_loss,
        target_1=best.target_1,
        target_2=best.target_2,
        target_3=best.target_3,
        lot_size=state.spec.lot_size if state.spec else 50,
        max_lots=best.max_qty_lots,
        exit_mode=best.theta_exit_mode,
        valid_until_ist=valid_until,
        overall_confidence=state.confluence.net_confidence if state.confluence else 0.0,
        active_addons=[s.name for s in state.confluence.signals] if state.confluence else [],
        warnings=[],
        skip_reason=None,
        trace_id="",
    )
    return {"recommendation": rec}

