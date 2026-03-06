from __future__ import annotations

from .models import FinalRecommendation


def format_recommendation(rec: FinalRecommendation) -> str:
    if rec.trade_type == "NONE" or rec.best_trade_ev <= 0:
        skip_reason = rec.skip_reason or "SKIP_NEGATIVE_EV"
        return f"SKIP ({skip_reason})"

    lines: list[str] = []
    lines.append("NIFTY OPTIONS — EV-BASED RECOMMENDATION")
    lines.append(f"Generated: {rec.generated_at} | Valid until: {rec.valid_until_ist}")
    lines.append("")
    lines.append(
        f"Spot: {rec.spot} | VIX: {rec.vix} | PCR: {rec.pcr} | "
        f"Trend: {rec.trend} | Regime: {rec.regime}"
    )
    lines.append(
        f"1σ Range: {rec.expected_range} (±{rec.em_1sigma:.0f} pts from spot)"
    )
    lines.append("")
    lines.append(
        f"TRADE: {rec.trade_type} | EV: {rec.best_trade_ev:.2f} "
        f"| PoP: {rec.best_trade_pop*100:.1f}%"
    )
    lines.append(
        f"Entry: {rec.entry_price:.2f}, SL: {rec.stop_loss:.2f}, "
        f"T1: {rec.target_1:.2f}, T2: {rec.target_2:.2f}, T3: {rec.target_3:.2f}"
    )
    lines.append(
        f"Lots: max {rec.max_lots} (lot size {rec.lot_size}), "
        f"Exit mode: {rec.exit_mode}"
    )
    lines.append(
        f"Theta risk: {rec.theta_risk} | IV crush risk: {rec.iv_crush_risk}"
    )
    lines.append(f"Confidence: {rec.overall_confidence:.1f}%")
    if rec.active_addons:
        lines.append(f"Active signals: {', '.join(rec.active_addons)}")
    if rec.warnings:
        lines.append(f"Warnings: {', '.join(rec.warnings)}")
    lines.append(rec.disclaimer)
    return "\n".join(lines)

