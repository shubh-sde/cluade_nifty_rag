from __future__ import annotations

from datetime import datetime

from .formatting import format_recommendation
from .graph import build_graph
from .models import FinalRecommendation, NiftyStateV3, TrendBias, MarketRegime


def run_once() -> None:
    app = build_graph()

    initial_state = NiftyStateV3()
    config = {"configurable": {"thread_id": "1"}}

    # Initial invocation
    app.invoke(initial_state, config=config)

    # Resume if interrupted
    while True:
        state = app.get_state(config)
        if not state.next:
            break
        app.invoke(None, config=config)

    # Get the final state
    final_state = app.get_state(config)
    recommendation = final_state.values.get("recommendation")

    if recommendation is None:
        print("SKIP")
        return

    print(format_recommendation(recommendation))


if __name__ == "__main__":
    run_once()

