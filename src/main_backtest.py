from nifty_ev.backtest_engine import BacktestEngine
from datetime import date, timedelta, datetime
import os

def run_phase_2_test():
    engine = BacktestEngine()
    
    # Target "yesterday"
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # 10:00 AM entrance simulation
    durations = [20, 30, 40, 60, 120, 180, 240]
    
    print(f"Starting Phase 2 Backtest for date: {yesterday}")
    try:
        results = engine.run_backtest(yesterday, "10:00", durations)
        
        report = engine.generate_report()
        
        # Save report to a file for user review
        report_path = os.path.join(os.getcwd(), "backtest_analysis.md")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
            
        print(f"Backtest complete. Report saved to {report_path}")
        return report
    except Exception as e:
        print(f"Error during backtest: {str(e)}")
        return None

if __name__ == "__main__":
    run_phase_2_test()
