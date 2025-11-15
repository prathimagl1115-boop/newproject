"""
Backtesting Engine
==================
Backtest the breakout strategy on historical data (5+ years).

Flow:
1. Load historical Nifty data (5 min candles)
2. For each day:
   - Identify 9:15-9:45 range
   - Wait for breakout after 9:45
   - Simulate option entry with ATM strike
   - Calculate P&L based on 1:2 RR
3. Generate performance report
"""

import pandas as pd
import numpy as np
from datetime import datetime, time, timedelta
from typing import List, Dict
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import (
    CAPITAL, STRATEGY_START_TIME, RANGE_CANDLE_END,
    BACKTEST_START_DATE, PROCESSED_DATA_DIR
)
from src.strategy.breakout_strategy import BreakoutStrategy
from database.models import BacktestResult, get_session
import uuid


class BacktestEngine:
    """Backtest engine for strategy validation"""
    
    def __init__(self, initial_capital: float = CAPITAL):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.trades = []
        self.equity_curve = []
        
    def load_historical_data(self, filepath: str) -> pd.DataFrame:
        """Load historical Nifty 5-minute data"""
        df = pd.read_csv(filepath)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['date'] = df['timestamp'].dt.date
        df['time'] = df['timestamp'].dt.time
        return df
    
    def simulate_option_price_movement(
        self, 
        spot_entry: float,
        spot_exit: float,
        option_type: str,
        strike: int
    ) -> float:
        """
        Simulate option price change based on spot movement
        Simplified: Assume delta of ~0.5 for ATM options
        """
        spot_change = spot_exit - spot_entry
        spot_change_pct = (spot_change / spot_entry) * 100
        
        # ATM delta ~0.5, so option moves ~50% of spot movement
        if option_type == 'CALL':
            option_change_pct = spot_change_pct * 0.5
        else:  # PUT
            option_change_pct = -spot_change_pct * 0.5
        
        return option_change_pct
    
    def run_backtest(self, df: pd.DataFrame):
        """Run backtest on historical data"""
        
        print("\n" + "="*60)
        print("STARTING BACKTEST")
        print("="*60)
        
        strategy = BreakoutStrategy(self.capital)
        
        # Group by date
        for date, day_data in df.groupby('date'):
            print(f"\n--- Testing {date} ---")
            
            # Reset strategy for new day
            strategy.reset_daily()
            
            # Get morning range data (9:15 - 9:45)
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
                    # Generate entry signal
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
                print(f"No breakout on {date}")
                continue
            
            # Simulate trade
            trade = self.simulate_trade(
                trade_signal,
                post_range_data,
                strategy
            )
            
            if trade:
                self.trades.append(trade)
                self.capital += trade['pnl']
                self.equity_curve.append({
                    'date': date,
                    'capital': self.capital,
                    'trade_pnl': trade['pnl']
                })
                
                print(f"[TRADE] Trade executed: PnL = Rs {trade['pnl']:,.0f}")
        
        print("\n" + "="*60)
        print("BACKTEST COMPLETED")
        print("="*60)
        
        return self.generate_report()
    
    def simulate_trade(
        self,
        signal: Dict,
        post_entry_data: pd.DataFrame,
        strategy: BreakoutStrategy
    ) -> Dict:
        """Simulate a single trade"""
        
        # Assume option entry at 100 rupees (simplified)
        option_entry_price = 100
        
        # Calculate position size
        quantity, risk_amount, reward_amount = strategy.calculate_position_size(
            option_entry_price, lot_size=50
        )
        
        # Calculate targets
        sl_price, target_price = strategy.calculate_targets(
            option_entry_price, risk_amount, reward_amount, quantity
        )
        
        # Simulate price movement
        entry_spot = signal['entry_price_spot']
        
        # Check if target or SL hit
        for idx, row in post_entry_data.iterrows():
            if row['timestamp'] <= signal['entry_time']:
                continue
            
            # Calculate option price based on spot movement
            spot_change_pct = ((row['close'] - entry_spot) / entry_spot) * 100
            
            # Simplified: ATM option moves ~50% of spot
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
            
            # Check target
            elif option_price >= target_price:
                pnl = reward_amount
                exit_reason = 'TARGET'
                exit_time = row['timestamp']
                exit_price = option_price
                break
        else:
            # End of day - close at market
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
            'range_low': signal['range_low']
        }
        
        return trade
    
    def generate_report(self) -> Dict:
        """Generate backtest performance report"""
        
        if not self.trades:
            print("No trades executed")
            return {}
        
        trades_df = pd.DataFrame(self.trades)
        
        # Calculate metrics
        total_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df['pnl'] > 0])
        losing_trades = len(trades_df[trades_df['pnl'] <= 0])
        win_rate = (winning_trades / total_trades) * 100
        
        total_pnl = trades_df['pnl'].sum()
        total_return = ((self.capital - self.initial_capital) / self.initial_capital) * 100
        
        avg_win = trades_df[trades_df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
        avg_loss = trades_df[trades_df['pnl'] <= 0]['pnl'].mean() if losing_trades > 0 else 0
        
        best_trade = trades_df['pnl'].max()
        worst_trade = trades_df['pnl'].min()
        
        # Calculate drawdown
        equity_df = pd.DataFrame(self.equity_curve)
        equity_df['peak'] = equity_df['capital'].cummax()
        equity_df['drawdown'] = equity_df['capital'] - equity_df['peak']
        max_drawdown = equity_df['drawdown'].min()
        max_drawdown_pct = (max_drawdown / self.initial_capital) * 100
        
        report = {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'total_return_pct': total_return,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            'max_drawdown': max_drawdown,
            'max_drawdown_pct': max_drawdown_pct,
            'final_capital': self.capital,
            'initial_capital': self.initial_capital
        }
        
        # Print report
        print("\n" + "="*60)
        print("BACKTEST RESULTS")
        print("="*60)
        print(f"Period: {trades_df['date'].min()} to {trades_df['date'].max()}")
        print(f"Initial Capital: Rs {self.initial_capital:,.0f}")
        print(f"Final Capital: Rs {self.capital:,.0f}")
        print(f"\nTotal Trades: {total_trades}")
        print(f"Winning Trades: {winning_trades}")
        print(f"Losing Trades: {losing_trades}")
        print(f"Win Rate: {win_rate:.2f}%")
        print(f"\nTotal P&L: Rs {total_pnl:,.0f}")
        print(f"Total Return: {total_return:.2f}%")
        print(f"\nAvg Win: Rs {avg_win:,.0f}")
        print(f"Avg Loss: Rs {avg_loss:,.0f}")
        print(f"Best Trade: Rs {best_trade:,.0f}")
        print(f"Worst Trade: Rs {worst_trade:,.0f}")
        print(f"\nMax Drawdown: Rs {max_drawdown:,.0f} ({max_drawdown_pct:.2f}%)")
        print("="*60)
        
        # Save to database
        self.save_to_database(report)
        
        return report
    
    def save_to_database(self, report: Dict):
        """Save backtest results to database"""
        session = get_session()
        
        result = BacktestResult(
            backtest_id=str(uuid.uuid4()),
            run_date=datetime.now(),
            start_date=BACKTEST_START_DATE,
            end_date=str(datetime.now().date()),
            initial_capital=self.initial_capital,
            total_trades=report['total_trades'],
            winning_trades=report['winning_trades'],
            losing_trades=report['losing_trades'],
            win_rate=report['win_rate'],
            total_pnl=report['total_pnl'],
            total_return_percent=report['total_return_pct'],
            max_drawdown=report['max_drawdown'],
            max_drawdown_percent=report['max_drawdown_pct'],
            avg_win=report['avg_win'],
            avg_loss=report['avg_loss'],
            avg_win_loss_ratio=abs(report['avg_win'] / report['avg_loss']) if report['avg_loss'] != 0 else 0,
            best_trade=report['best_trade'],
            worst_trade=report['worst_trade'],
            total_commissions=0,
            final_capital=report['final_capital']
        )
        
        session.add(result)
        session.commit()
        # Access the backtest_id before closing the session to avoid
        # DetachedInstanceError caused by attribute expiration on commit.
        saved_backtest_id = result.backtest_id
        session.close()

        print(f"\n[OK] Results saved to database (ID: {saved_backtest_id})")