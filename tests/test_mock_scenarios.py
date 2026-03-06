from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from nifty_ev.models import (
    CandidateStrike,
    DhanOptionChainResponse,
    DhanOptionLeg,
    EVRiskOutput,
    ExpectedMoveOutput,
    NSEContractSpec,
    NiftyStateV3,
    TimeToExpiry,
)
from nifty_ev.nodes.ev_risk import ev_risk_node


def _dummy_state_positive_ev() -> NiftyStateV3:
    ist = ZoneInfo("Asia/Kolkata")
    expiry = date.today()
    leg = DhanOptionLeg(
        ltp=100,
        bid=99,
        ask=101,
        oi=10000,
        delta_oi=100,
        volume=1000,
        iv=15,
        delta=0.4,
        gamma=0.1,
        theta=-5,
        vega=1,
        fetched_at=datetime.now(tz=ist),
    )
    chain = DhanOptionChainResponse(
        underlying=25000,
        expiry=expiry,
        pcr=1.0,
        atm=25000,
        chain={25000: (leg, leg)},
        source="dhan_api",
        fetched_at=datetime.now(tz=ist),
    )
    tte = TimeToExpiry(expiry=expiry, calendar_days=1, trading_days=1)
    em = ExpectedMoveOutput(
        spot=25000,
        em_1sigma=200,
        em_exact=200,
        tte=tte,
    )
    candidate = CandidateStrike(
        strike=25000,
        option_type="CE",
        ltp=leg.ltp,
        mid_entry=leg.mid_price,
        delta=leg.delta,
        theta_per_day=leg.theta,
        iv_rank=50,
        is_liquid=True,
    )
    spec = NSEContractSpec(lot_size=50, tick_size=0.05, updated=datetime.now(tz=ist))
    return NiftyStateV3(
        chain=chain,
        tte=tte,
        em=em,
        candidates=[candidate],
        spec=spec,
    )


def test_ev_risk_positive_ev_gate():
    state = _dummy_state_positive_ev()
    new_state = ev_risk_node(state)
    assert isinstance(new_state.ce_ev, EVRiskOutput)
    assert new_state.ce_ev.ev_verdict != new_state.ce_ev.ev_verdict.SKIP

