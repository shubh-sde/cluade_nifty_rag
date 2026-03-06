from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from ..models import MarketSessionStatus, NiftyStateV3


def market_guard_node(state: NiftyStateV3) -> dict:
    """
    N00 — Market guard.
    """
    ist = ZoneInfo("Asia/Kolkata")
    now = datetime.now(tz=ist)
    is_weekday = now.weekday() < 5
    is_session = (now.hour > 9 or (now.hour == 9 and now.minute >= 15)) and (
        now.hour < 15 or (now.hour == 15 and now.minute <= 30)
    )
    is_open = is_weekday and is_session

    session = MarketSessionStatus(
        is_open=is_open,
        reason=None if is_open else "SKIP_MARKET_CLOSED",
    )

    return {
        "session": session,
        "skip_reason": None if is_open else "SKIP_MARKET_CLOSED",
    }

