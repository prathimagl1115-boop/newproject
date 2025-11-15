"""
Enhanced Backtest with Improved Strategy
========================================
Run backtest using the enhanced breakout strategy with filters and optimizations.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.backtesting.backtest_engine import BacktestEngine
from src.strategy.enhanced_breakout_strategy import EnhancedBreakoutStrategy
from config.settings import PROCESSED_DATA_DIR, CAPITAL
import pandas as pd
from datetime import datetime
import uuid
from database.models import BacktestResult, get_session


def run_enhanced_backtest():
    """Run backtest with enhanced strategy"""
    
    print("\n" + "="*70)
    print("RUNNING ENHANCED BACKTEST - NIFTY BREAKOUT STRATEGY WITH FILTERS")
    print("="*70)
    
    # Load processed data
    data_file = PROCESSED_DATA_DIR / "nifty_5min_processed.csv"
    
    if not data_file.exists():
        print(f"\n[ERROR] Data file not found: {data_file}")
        return
    
    # Initialize backtest engine
    engine = BacktestEngine(initial_capital=CAPITAL)
    
    # Load data
    print(f"\nLoading data from: {data_file}")
    df = engine.load_historical_data(str(data_file))
    print(f"[OK] Loaded {len(df)} records")
    print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
    
    # Run enhanced backtest
    results = run_enhanced_backtest_logic(df, engine)
    
    print("\n" + "="*70)
    print("ENHANCED BACKTEST COMPLETED")
    print("="*70 + "\n")


def run_enhanced_backtest_logic(df: pd.DataFrame, engine: BacktestEngine):
    """Run backtest with enhanced strategy logic"""
    
    print("\n" + "="*60)
    print("STARTING ENHANCED BACKTEST")
    print("="*60)
    
    strategy = EnhancedBreakoutStrategy(engine.capital)
    
    trades = []
    equity_curve = []
    
    # Group by date
    for date, day_data in df.groupby('date'):
        print(f"\n--- Testing {date} ---")
        
        # Reset strategy for new day
        strategy.reset_daily()
        
        # Get morning range data (9:15 - 9:45)
        from config.settings import STRATEGY_START_TIME, RANGE_CANDLE_END
        
        range_data = day_data[
            (day_data['time'] >= STRATEGY_START_TIME) &
            (day_data['time'] <= RANGE_CANDLE_END)
        ]
        
        if len(range_data) < 2:
            print(f"Insufficient data for {date}")
            continue
        
        # Identify range
        try:
            range_high, range_low = strategy.identify_range(range_data)
        except Exception as e:
            print(f"Error: {e}")
            continue
        
        # Check for breakout after 9:45
        post_range_data = day_data[day_data['time'] > RANGE_CANDLE_END]
        
        trade_signal = None
        for idx, row in post_range_data.iterrows():
            breakout = strategy.check_breakout(row['close'], row['time'])
            
            if breakout:
                # Generate entry signal with all filters
                signal = strategy.get_entry_signal(
                    day_data,
                    row['close'],
                    row['timestamp'],
                    row['close']
                )
                
                if signal:
                    trade_signal = signal
                    trade_signal['entry_price_spot'] = row['close']
                    trade_signal['entry_time'] = row['timestamp']
                    break
        
        if not trade_signal:
            print(f"No valid signal on {date} (after filters)")
            continue
        
        # Simulate trade
        trade = simulate_enhanced_trade(
            trade_signal,
            post_range_data,
            strategy
        )
        
        if trade:
            trades.append(trade)
            engine.capital += trade['pnl']
            equity_curve.append({
                'date': date,
                'capital': engine.capital,
                'trade_pnl': trade['pnl']
            })
            
            print(f"[TRADE] Trade executed: {trade_signal['option_type']} {trade_signal['strike_price']} | PnL = Rs {trade['pnl']:,.0f}")
    
    print("\n" + "="*60)
    print("BACKTEST COMPLETED")
    print("="*60)
    
    # Generate and save report
    if trades:
        engine.trades = trades
        engine.equity_curve = equity_curve
        report = engine.generate_report()
        engine.save_to_database(report)


def simulate_enhanced_trade(signal, post_entry_data, strategy):
    """Simulate a trade with enhanced logic"""
    
    option_entry_price = 100
    
    # Dynamic position sizing based on ATR
    quantity, risk_amount, reward_amount = strategy.calculate_position_size_dynamic(
        option_entry_price, 
        signal['atr'],
        lot_size=50
    )
    
    # Calculate targets with partial exit
    sl_price, partial_target, full_target = strategy.calculate_targets(
        option_entry_price, risk_amount, reward_amount, quantity
    )
    
    entry_spot = signal['entry_price_spot']
    partial_exit_taken = False
    
    for idx, row in post_entry_data.iterrows():
        if row['timestamp'] <= signal['entry_time']:
            continue
        
        spot_change_pct = ((row['close'] - entry_spot) / entry_spot) * 100
        
        if signal['option_type'] == 'CALL':
            option_price = option_entry_price * (1 + spot_change_pct * 0.005)
        else:
            option_price = option_entry_price * (1 - spot_change_pct * 0.005)
        
        # Check SL
        if option_price <= sl_price:
            pnl = -risk_amount
            exit_reason = 'STOPLOSS'
            exit_time = row['timestamp']
            exit_price = option_price
            break
        
        # Check partial target (exit 50%, keep 50%)
        elif option_price >= partial_target and not partial_exit_taken:
            partial_pnl = reward_amount * 0.5
            partial_exit_taken = True
            print(f"    -> Partial exit at {partial_target:.2f}: +Rs {partial_pnl:,.0f} (50% locked)")
            continue
        
        # Check full target
        elif option_price >= full_target:
            pnl = reward_amount
            exit_reason = 'TARGET'
            exit_time = row['timestamp']
            exit_price = option_price
            break
    else:
        # End of day
        if partial_exit_taken:
            pnl = reward_amount * 0.5  # Booked partial profit
            exit_reason = 'EOD_PARTIAL'
        else:
            pnl = (post_entry_data.iloc[-1]['close'] - entry_spot) * quantity * 0.005
            exit_reason = 'EOD'
        
        exit_time = post_entry_data.iloc[-1]['timestamp']
        exit_price = option_entry_price
    
    trade = {
        'date': signal['timestamp'].date(),
        'entry_time': signal['entry_time'],
        'exit_time': exit_time,
        'option_type': signal['option_type'],
        'strike': signal['strike_price'],
        'entry_price': option_entry_price,
        'exit_price': exit_price,
        'quantity': quantity,
        'pnl': pnl,
        'exit_reason': exit_reason,
        'range_high': signal['range_high'],
        'range_low': signal['range_low'],
        'atr': signal['atr'],
        'trend': signal['trend']
    }
    
    return trade


if __name__ == "__main__":
    run_enhanced_backtest()
