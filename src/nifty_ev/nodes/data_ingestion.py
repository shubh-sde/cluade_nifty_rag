from __future__ import annotations

from datetime import datetime, timedelta

from ..models import (
    NiftyStateV3,
    NSEContractSpec,
    NSEFIIData,
    NSEIndiaVIX,
    RiskFreeRate,
)
from ..tools import (
    safe_tool_call,
    tool_dhan_chain,
    tool_fyers_hist,
    tool_nse_fetch,
)


def data_ingestion_node(state: NiftyStateV3) -> dict:
    """
    N01 — Data ingestion.
    """
    tool_results = list(state.tool_log)
    skip_reason = state.skip_reason

    # If backtest_dt is provided, we use historical fetches
    backtest_dt = getattr(state, "backtest_dt", None)

    # Dhan option chain
    if backtest_dt:
        # In actual implementation, we'd need a historical option chain source
        # or simulate it from underlying + IV.
        chain, tr_chain = safe_tool_call("tool_dhan_chain", tool_dhan_chain)
    else:
        chain, tr_chain = safe_tool_call("tool_dhan_chain", tool_dhan_chain)
    tool_results.append(tr_chain)

    # VIX (usually EOD for historical)
    vix_model, tr_vix = safe_tool_call("tool_nse_fetch", tool_nse_fetch)
    tool_results.append(tr_vix)

    # Historical OHLCV via Fyers
    if backtest_dt:
        hist_start = (backtest_dt - timedelta(days=60)).strftime("%Y-%m-%d")
        hist_end = backtest_dt.strftime("%Y-%m-%d")
        hist, tr_hist = safe_tool_call("tool_fyers_hist", tool_fyers_hist, range_from=hist_start, range_to=hist_end)
    else:
        hist, tr_hist = safe_tool_call("tool_fyers_hist", tool_fyers_hist)
    tool_results.append(tr_hist)

    # If any of the critical tools failed and we have no chain, mark data failure
    if (chain is None or vix_model is None or hist is None) and skip_reason is None:
        skip_reason = "SKIP_DATA_FAILURE"

    # Default spec and rfr for verification
    spec = state.spec or NSEContractSpec(lot_size=50, updated=datetime.now())
    rfr = state.rfr or RiskFreeRate(rate=0.07, source="fallback", fetched_at=datetime.now())

    return {
        "chain": chain or state.chain,
        "vix": vix_model or state.vix,
        "hist": hist or state.hist,
        "spec": spec,
        "rfr": rfr,
        "tool_log": tool_results,
        "skip_reason": skip_reason,
    }

