from __future__ import annotations

from typing import Any, Dict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph

from .models import NiftyStateV3
from .nodes import (
    addon_confluence_node,
    data_ingestion_node,
    entry_price_node,
    ev_risk_node,
    expected_move_node,
    market_guard_node,
    market_regime_node,
    oi_analysis_node,
    output_synthesis_node,
    strike_selection_node,
)


def build_graph() -> Any:
    graph = StateGraph(NiftyStateV3)

    graph.add_node("market_guard", market_guard_node)
    graph.add_node("data_ingestion", data_ingestion_node)
    graph.add_node("expected_move", expected_move_node)
    graph.add_node("market_regime", market_regime_node)
    graph.add_node("oi_analysis", oi_analysis_node)
    graph.add_node("strike_selection", strike_selection_node)
    graph.add_node("entry_price", entry_price_node)
    graph.add_node("addon_confluence", addon_confluence_node)
    graph.add_node("ev_risk", ev_risk_node)
    graph.add_node("output_synthesis", output_synthesis_node)

    graph.set_entry_point("market_guard")

    graph.add_edge("market_guard", "data_ingestion")
    graph.add_edge("data_ingestion", "expected_move")
    graph.add_edge("expected_move", "market_regime")
    graph.add_edge("market_regime", "oi_analysis")
    graph.add_edge("oi_analysis", "strike_selection")

    def strike_selection_router(state: NiftyStateV3) -> str:
        candidates = state.candidates or []
        return "entry_price" if candidates else "output_synthesis"

    graph.add_conditional_edges(
        "strike_selection",
        strike_selection_router,
        {
            "entry_price": "entry_price",
            "output_synthesis": "output_synthesis",
        },
    )

    graph.add_edge("entry_price", "addon_confluence")

    def addon_router(state: NiftyStateV3) -> str:
        confluence = state.confluence
        if confluence and getattr(confluence, "net_confidence", 0) >= 55:
            return "ev_risk"
        return "output_synthesis"

    graph.add_conditional_edges("addon_confluence", addon_router)

    # From ev_risk always go to synthesis
    graph.add_edge("ev_risk", "output_synthesis")
    
    graph.add_edge("output_synthesis", END)

    app = graph.compile(
        checkpointer=InMemorySaver(),
        interrupt_before=["output_synthesis"],
    )
    return app

