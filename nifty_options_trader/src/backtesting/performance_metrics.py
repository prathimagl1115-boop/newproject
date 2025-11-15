"""
Performance Metrics
===================
Calculate trading performance metrics and statistics.
"""

import pandas as pd
import numpy as np
from typing import Dict, List
from datetime import datetime


class PerformanceMetrics:
    """Calculate trading performance metrics"""
    
    def __init__(self, trades: List[Dict], initial_capital: float):
        """
        Initialize performance calculator
        
        Args:
            trades: List of trade dictionaries
            initial_capital: Starting capital
        """
        self.trades = trades
        self.initial_capital = initial_capital
        self.trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()
        
    def calculate_all_metrics(self) -> Dict:
        """Calculate all performance metrics"""
        if self.trades_df.empty:
            return self._empty_metrics()
        
        metrics = {
            **self.basic_metrics(),
            **self.return_metrics(),
            **self.risk_metrics(),
            **self.trade_analysis(),
            **self.time_analysis()
        }
        
        return metrics
    
    def basic_metrics(self) -> Dict:
        """Calculate basic trading metrics"""
        df = self.trades_df
        
        total_trades = len(df)
        
        if 'pnl' in df.columns:
            winning_trades = len(df[df['pnl'] > 0])
            losing_trades = len(df[df['pnl'] <= 0])
        else:
            winning_trades = 0
            losing_trades = 0
        
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': round(win_rate, 2)
        }
    
    def return_metrics(self) -> Dict:
        """Calculate return-based metrics"""
        df = self.trades_df
        
        if 'pnl' not in df.columns:
            return {
                'total_pnl': 0,
                'total_return_pct': 0,
                'avg_return_per_trade': 0
            }
        
        total_pnl = df['pnl'].sum()
        total_return_pct = (total_pnl / self.initial_capital) * 100
        avg_return = total_pnl / len(df) if len(df) > 0 else 0
        
        # Calculate cumulative returns
        df_sorted = df.sort_values('date') if 'date' in df.columns else df
        df_sorted['cumulative_pnl'] = df_sorted['pnl'].cumsum()
        df_sorted['capital'] = self.initial_capital + df_sorted['cumulative_pnl']
        
        final_capital = df_sorted['capital'].iloc[-1] if len(df_sorted) > 0 else self.initial_capital
        
        return {
            'total_pnl': round(total_pnl, 2),
            'total_return_pct': round(total_return_pct, 2),
            'avg_return_per_trade': round(avg_return, 2),
            'final_capital': round(final_capital, 2)
        }
    
    def risk_metrics(self) -> Dict:
        """Calculate risk metrics"""
        df = self.trades_df
        
        if 'pnl' not in df.columns or len(df) == 0:
            return {
                'max_drawdown': 0,
                'max_drawdown_pct': 0,
                'sharpe_ratio': 0,
                'sortino_ratio': 0
            }
        
        # Sort by date
        df_sorted = df.sort_values('date') if 'date' in df.columns else df
        df_sorted['cumulative_pnl'] = df_sorted['pnl'].cumsum()
        df_sorted['capital'] = self.initial_capital + df_sorted['cumulative_pnl']
        
        # Calculate drawdown
        df_sorted['peak'] = df_sorted['capital'].cummax()
        df_sorted['drawdown'] = df_sorted['capital'] - df_sorted['peak']
        df_sorted['drawdown_pct'] = (df_sorted['drawdown'] / df_sorted['peak']) * 100
        
        max_drawdown = df_sorted['drawdown'].min()
        max_drawdown_pct = df_sorted['drawdown_pct'].min()
        
        # Sharpe Ratio (assuming 252 trading days, 6% risk-free rate)
        returns = df_sorted['pnl'] / self.initial_capital
        avg_return = returns.mean()
        std_return = returns.std()
        
        sharpe_ratio = (avg_return - 0.06/252) / std_return if std_return != 0 else 0
        sharpe_ratio_annual = sharpe_ratio * np.sqrt(252)
        
        # Sortino Ratio (only downside deviation)
        downside_returns = returns[returns < 0]
        downside_std = downside_returns.std()
        
        sortino_ratio = (avg_return - 0.06/252) / downside_std if downside_std != 0 else 0
        sortino_ratio_annual = sortino_ratio * np.sqrt(252)
        
        return {
            'max_drawdown': round(max_drawdown, 2),
            'max_drawdown_pct': round(max_drawdown_pct, 2),
            'sharpe_ratio': round(sharpe_ratio_annual, 2),
            'sortino_ratio': round(sortino_ratio_annual, 2)
        }
    
    def trade_analysis(self) -> Dict:
        """Analyze winning and losing trades"""
        df = self.trades_df
        
        if 'pnl' not in df.columns or len(df) == 0:
            return {
                'avg_win': 0,
                'avg_loss': 0,
                'largest_win': 0,
                'largest_loss': 0,
                'avg_win_loss_ratio': 0,
                'profit_factor': 0
            }
        
        winning_trades = df[df['pnl'] > 0]
        losing_trades = df[df['pnl'] <= 0]
        
        avg_win = winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['pnl'].mean() if len(losing_trades) > 0 else 0
        
        largest_win = winning_trades['pnl'].max() if len(winning_trades) > 0 else 0
        largest_loss = losing_trades['pnl'].min() if len(losing_trades) > 0 else 0
        
        avg_win_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # Profit Factor
        gross_profit = winning_trades['pnl'].sum() if len(winning_trades) > 0 else 0
        gross_loss = abs(losing_trades['pnl'].sum()) if len(losing_trades) > 0 else 1
        
        profit_factor = gross_profit / gross_loss if gross_loss != 0 else 0
        
        return {
            'avg_win': round(avg_win, 2),
            'avg_loss': round(avg_loss, 2),
            'largest_win': round(largest_win, 2),
            'largest_loss': round(largest_loss, 2),
            'avg_win_loss_ratio': round(avg_win_loss_ratio, 2),
            'profit_factor': round(profit_factor, 2)
        }
    
    def time_analysis(self) -> Dict:
        """Analyze time-based metrics"""
        df = self.trades_df
        
        if 'entry_time' not in df.columns or 'exit_time' not in df.columns:
            return {
                'avg_trade_duration_minutes': 0,
                'longest_trade_minutes': 0,
                'shortest_trade_minutes': 0
            }
        
        # Calculate trade duration
        df['entry_time'] = pd.to_datetime(df['entry_time'])
        df['exit_time'] = pd.to_datetime(df['exit_time'])
        df['duration'] = (df['exit_time'] - df['entry_time']).dt.total_seconds() / 60
        
        avg_duration = df['duration'].mean()
        longest_trade = df['duration'].max()
        shortest_trade = df['duration'].min()
        
        return {
            'avg_trade_duration_minutes': round(avg_duration, 2),
            'longest_trade_minutes': round(longest_trade, 2),
            'shortest_trade_minutes': round(shortest_trade, 2)
        }
    
    def consecutive_wins_losses(self) -> Dict:
        """Calculate consecutive wins/losses streaks"""
        df = self.trades_df
        
        if 'pnl' not in df.columns or len(df) == 0:
            return {
                'max_consecutive_wins': 0,
                'max_consecutive_losses': 0
            }
        
        # Sort by date
        df_sorted = df.sort_values('date') if 'date' in df.columns else df
        
        df_sorted['win'] = df_sorted['pnl'] > 0
        df_sorted['streak'] = (df_sorted['win'] != df_sorted['win'].shift()).cumsum()
        
        streaks = df_sorted.groupby('streak')['win'].agg(['first', 'count'])
        
        max_win_streak = streaks[streaks['first'] == True]['count'].max() if len(streaks[streaks['first'] == True]) > 0 else 0
        max_loss_streak = streaks[streaks['first'] == False]['count'].max() if len(streaks[streaks['first'] == False]) > 0 else 0
        
        return {
            'max_consecutive_wins': int(max_win_streak) if not pd.isna(max_win_streak) else 0,
            'max_consecutive_losses': int(max_loss_streak) if not pd.isna(max_loss_streak) else 0
        }
    
    def monthly_returns(self) -> pd.DataFrame:
        """Calculate monthly returns"""
        df = self.trades_df
        
        if 'date' not in df.columns or 'pnl' not in df.columns:
            return pd.DataFrame()
        
        df['date'] = pd.to_datetime(df['date'])
        df['month'] = df['date'].dt.to_period('M')
        
        monthly = df.groupby('month')['pnl'].agg(['sum', 'count']).reset_index()
        monthly.columns = ['month', 'pnl', 'trades']
        monthly['return_pct'] = (monthly['pnl'] / self.initial_capital) * 100
        
        return monthly
    
    def _empty_metrics(self) -> Dict:
        """Return empty metrics structure"""
        return {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0,
            'total_pnl': 0,
            'total_return_pct': 0,
            'max_drawdown': 0,
            'max_drawdown_pct': 0,
            'sharpe_ratio': 0,
            'avg_win': 0,
            'avg_loss': 0,
            'profit_factor': 0
        }
    
    def print_summary(self):
        """Print formatted performance summary"""
        metrics = self.calculate_all_metrics()
        
        print("\n" + "="*70)
        print("PERFORMANCE SUMMARY")
        print("="*70)
        
        print(f"\n📊 BASIC METRICS")
        print(f"  Total Trades: {metrics['total_trades']}")
        print(f"  Winning Trades: {metrics['winning_trades']}")
        print(f"  Losing Trades: {metrics['losing_trades']}")
        print(f"  Win Rate: {metrics['win_rate']}%")
        
        print(f"\n💰 RETURNS")
        print(f"  Total P&L: ₹{metrics['total_pnl']:,.2f}")
        print(f"  Total Return: {metrics['total_return_pct']}%")
        print(f"  Avg Return/Trade: ₹{metrics['avg_return_per_trade']:,.2f}")
        
        print(f"\n⚠️  RISK METRICS")
        print(f"  Max Drawdown: ₹{metrics['max_drawdown']:,.2f} ({metrics['max_drawdown_pct']}%)")
        print(f"  Sharpe Ratio: {metrics['sharpe_ratio']}")
        print(f"  Sortino Ratio: {metrics['sortino_ratio']}")
        
        print(f"\n📈 TRADE ANALYSIS")
        print(f"  Avg Win: ₹{metrics['avg_win']:,.2f}")
        print(f"  Avg Loss: ₹{metrics['avg_loss']:,.2f}")
        print(f"  Best Trade: ₹{metrics['largest_win']:,.2f}")
        print(f"  Worst Trade: ₹{metrics['largest_loss']:,.2f}")
        print(f"  Win/Loss Ratio: {metrics['avg_win_loss_ratio']}")
        print(f"  Profit Factor: {metrics['profit_factor']}")
        
        print("\n" + "="*70)


# Test function
def test_performance_metrics():
    """Test performance metrics calculator"""
    print("\n" + "="*60)
    print("TESTING PERFORMANCE METRICS")
    print("="*60)
    
    # Sample trades
    trades = [
        {'date': '2024-01-01', 'pnl': 8000, 'entry_time': '2024-01-01 09:50', 'exit_time': '2024-01-01 14:00'},
        {'date': '2024-01-02', 'pnl': -4000, 'entry_time': '2024-01-02 10:00', 'exit_time': '2024-01-02 11:30'},
        {'date': '2024-01-03', 'pnl': 8000, 'entry_time': '2024-01-03 09:50', 'exit_time': '2024-01-03 13:45'},
        {'date': '2024-01-04', 'pnl': 8000, 'entry_time': '2024-01-04 10:15', 'exit_time': '2024-01-04 15:00'},
        {'date': '2024-01-05', 'pnl': -4000, 'entry_time': '2024-01-05 09:45', 'exit_time': '2024-01-05 10:30'},
    ]
    
    calculator = PerformanceMetrics(trades, initial_capital=100000)
    calculator.print_summary()
    
    # Monthly returns
    print("\n📅 MONTHLY RETURNS")
    monthly = calculator.monthly_returns()
    if not monthly.empty:
        print(monthly)
    
    print("\n" + "="*60)