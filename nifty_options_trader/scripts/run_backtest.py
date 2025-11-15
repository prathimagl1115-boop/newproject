"""
Run Backtest
============
Execute backtest on historical data and generate report.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.backtesting.backtest_engine import BacktestEngine
from config.settings import PROCESSED_DATA_DIR, CAPITAL


def main():
    """Run backtest"""
    
    print("\n" + "="*70)
    print("RUNNING BACKTEST - NIFTY BREAKOUT STRATEGY")
    print("="*70)
    
    # Load processed data
    data_file = PROCESSED_DATA_DIR / "nifty_5min_processed.csv"
    
    if not data_file.exists():
        print(f"\n❌ Data file not found: {data_file}")
        print("Please run: python scripts/download_historical_data.py")
        return
    
    # Initialize backtest engine
    engine = BacktestEngine(initial_capital=CAPITAL)
    
    # Load data
    print(f"\nLoading data from: {data_file}")
    df = engine.load_historical_data(str(data_file))
    print(f"✓ Loaded {len(df)} records")
    print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
    
    # Run backtest
    results = engine.run_backtest(df)
    
    # Save trades to CSV
    if engine.trades:
        import pandas as pd
        trades_df = pd.DataFrame(engine.trades)
        trades_file = PROCESSED_DATA_DIR / "backtest_trades.csv"
        trades_df.to_csv(trades_file, index=False)
        print(f"\n✓ Trades saved to: {trades_file}")
    
    print("\n" + "="*70)
    print("BACKTEST COMPLETED - Check database for results")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()