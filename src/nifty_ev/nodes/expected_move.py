from __future__ import annotations

import math
from datetime import date

from ..models import ExpectedMoveOutput, NiftyStateV3, TimeToExpiry


def _build_tte(expiry: date) -> TimeToExpiry:
    today = date.today()
    calendar_days = max((expiry - today).days, 0)
    # For now, approximate trading_days as calendar_days
    tte = TimeToExpiry(expiry=expiry, calendar_days=calendar_days, trading_days=calendar_days)
    return tte


def expected_move_node(state: NiftyStateV3) -> dict:
    """
    N02 — Expected move.
    """
    if state.chain is None:
        return {}

    spot = state.chain.underlying
    expiry = state.chain.expiry

    tte = _build_tte(expiry)
    t = max(tte.t_in_years, 1e-6)

    # Approximate ATM IV as average of CE/PE IV at ATM strike
    atm_strike = state.chain.atm
    ce_leg, pe_leg = state.chain.chain.get(atm_strike, next(iter(state.chain.chain.values())))
    iv_atm = (ce_leg.iv + pe_leg.iv) / 2.0

    em_1sigma = spot * (iv_atm / 100.0) * math.sqrt(t)

    # For now use same value for em_exact
    em_exact = em_1sigma

    em = ExpectedMoveOutput(
        spot=spot,
        em_1sigma=em_1sigma,
        em_exact=em_exact,
        tte=tte,
    )

    return {"em": em, "tte": tte}

