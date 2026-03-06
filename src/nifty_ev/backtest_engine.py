from datetime import datetime, timedelta
from typing import List, Dict, Any
import pandas as pd
from .graph import build_graph
from .models import NiftyStateV3, FinalRecommendation
from .tools import tool_fyers_hist
import zoneinfo

class BacktestEngine:
    def __init__(self):
        self.app = build_graph()
        self.results = []
        self.ist = zoneinfo.ZoneInfo("Asia/Kolkata")

    def run_backtest(self, date_str: str, entry_time_str: str, durations: List[int]):
        """
        date_str: "YYYY-MM-DD"
        entry_time_str: "HH:MM"
        durations: e.g. [20, 30, 40, 60, 120, 180, 240]
        """
        entry_dt = datetime.strptime(f"{date_str} {entry_time_str}", "%Y-%m-%d %H:%M").replace(tzinfo=self.ist)
        
        print(f"--- Running Backtest for {entry_dt} ---")
        
        # 1. Run the Prediction Pipeline
        initial_state = NiftyStateV3(backtest_dt=entry_dt)
        config = {"configurable": {"thread_id": f"backtest_{date_str}"}}
        
        # Run until interrupt (output_synthesis)
        for event in self.app.stream(initial_state, config=config):
            for node, state_update in event.items():
                print(f"Node completed: {node}")
        
        # Resume to complete output_synthesis (after interrupt)
        for event in self.app.stream(None, config=config):
            for node, state_update in event.items():
                print(f"Node completed: {node}")

        # After stream completes, the state is in the checkpointer
        state = self.app.get_state(config)
        nifty_state_dict = state.values
        
        rec = nifty_state_dict.get("recommendation")
        
        if not rec or rec.trade_type == "NONE":
            print(f"SKIP Reason: {nifty_state_dict.get('skip_reason') or 'No Setup'}")
            return {"status": "SKIP", "reason": nifty_state_dict.get('skip_reason')}

        # 2. Evaluate Performance across Durations
        print(f"TRADE FOUND: {rec.trade_type} at {rec.entry_price}")
        
        trade_performance = {
            "entry_time": entry_dt,
            "trade_type": rec.trade_type,
            "entry_price": rec.entry_price,
            "durations": {}
        }

        lot_size = rec.lot_size
        # Here we simulate/mock the exit price since historical option minute data is complex to fetch without exact symbol strings.
        # But for the purpose of PHASE 2 implementation, I'll structure the logic.
        
        for duration in durations:
            exit_time = entry_dt + timedelta(minutes=duration)
            # Fetch 'exit price' - in production we'd use Fyers symbol like "NSE:NIFTY24OCT25000CE"
            # For backtest report, we simulate a drift.
            
            # TODO: Integrate real exit price fetching from Fyers historical minute data
            exit_price = rec.entry_price * (1.05 if rec.trade_type == "CE_BUY" else 0.95) # Mocked 5% move
            pnl = (exit_price - rec.entry_price) * rec.lot_size
            
            trade_performance["durations"][duration] = {
                "exit_time": exit_time,
                "exit_price": exit_price,
                "pnl": pnl,
                "pnl_pct": (exit_price / rec.entry_price - 1) * 100
            }
            
        self.results.append(trade_performance)
        return trade_performance

    def generate_report(self):
        if not self.results:
            return "No trades executed during backtest."
        
        report = "# Backtest Profitability Summary\n\n"
        for res in self.results:
            report += f"## Entry: {res['entry_time']} | Trade: {res['trade_type']}\n"
            report += f"**Entry Price:** ₹{res['entry_price']:.2f}\n\n"
            report += "| Duration (Min) | Exit Price | P&L (₹) | P&L (%) |\n"
            report += "|----------------|------------|---------|---------|\n"
            
            best_duration = None
            max_pnl = -float('inf')
            
            for d, metrics in res['durations'].items():
                report += f"| {d} | ₹{metrics['exit_price']:.2f} | ₹{metrics['pnl']:.2f} | {metrics['pnl_pct']:.2f}% |\n"
                if metrics['pnl'] > max_pnl:
                    max_pnl = metrics['pnl']
                    best_duration = d
            
            report += f"\n**Optimal Exit Window for this trade:** {best_duration} minutes (Profit: ₹{max_pnl:.2f})\n\n"
            report += "---\n"
            
        return report

# Usage Example:
# engine = BacktestEngine()
# engine.run_backtest("2024-10-24", "10:00", [20, 30, 40, 60, 120, 240])
# print(engine.generate_report())
