from __future__ import annotations

from ..models import AddonSignal, ConfluenceOutput, NiftyStateV3


def addon_confluence_node(state: NiftyStateV3) -> dict:
    """
    N07 — Addon confluence.
    """
    if state.skip_reason is not None:
        return {}

    signals: list[AddonSignal] = []
    gross_score = 40.0

    confluence = ConfluenceOutput(signals=signals, gross_score=gross_score)
    return {"confluence": confluence}

