"""
Visualizer
==========
Create charts and visualizations for backtesting results.
"""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from typing import List, Dict
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import LOGS_DIR

# Set style
sns.set_style("darkgrid")
plt.rcParams['figure.figsize'] = (12, 6)


class BacktestVisualizer:
    """Create visualizations for backtest results"""
    
    def __init__(self, trades: List[Dict], initial_capital: float):
        """
        Initialize visualizer
        
        Args:
            trades: List of trade dictionaries
            initial_capital: Starting capital
        """
        self.trades = trades
        self.initial_capital = initial_capital
        self.trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()
        
        # Prepare data
        if not self.trades_df.empty and 'pnl' in self.trades_df.columns:
            self.trades_df = self.trades_df.sort_values('date') if 'date' in self.trades_df.columns else self.trades_df
            self.trades_df['cumulative_pnl'] = self.trades_df['pnl'].cumsum()
            self.trades_df['capital'] = self.initial_capital + self.trades_df['cumulative_pnl']
    
    def plot_equity_curve(self, save_path: str = None):
        """
        Plot equity curve over time
        
        Args:
            save_path: Path to save figure (optional)
        """
        if self.trades_df.empty:
            print("No trades to plot")
            return
        
        fig, ax = plt.subplots(figsize=(14, 7))
        
        # Plot equity curve
        ax.plot(self.trades_df.index, self.trades_df['capital'], 
                linewidth=2, label='Portfolio Value', color='#2E86AB')
        
        # Add initial capital line
        ax.axhline(y=self.initial_capital, color='gray', 
                   linestyle='--', alpha=0.5, label='Initial Capital')
        
        # Shade profit/loss areas
        ax.fill_between(self.trades_df.index, 
                        self.initial_capital, 
                        self.trades_df['capital'],
                        where=self.trades_df['capital'] >= self.initial_capital,
                        color='green', alpha=0.2, label='Profit')
        ax.fill_between(self.trades_df.index, 
                        self.initial_capital, 
                        self.trades_df['capital'],
                        where=self.trades_df['capital'] < self.initial_capital,
                        color='red', alpha=0.2, label='Loss')
        
        ax.set_xlabel('Trade Number', fontsize=12)
        ax.set_ylabel('Portfolio Value (₹)', fontsize=12)
        ax.set_title('Equity Curve - Portfolio Growth Over Time', fontsize=14, fontweight='bold')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)
        
        # Format y-axis
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'₹{x:,.0f}'))
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ Equity curve saved to: {save_path}")
        
        plt.show()
    
    def plot_drawdown(self, save_path: str = None):
        """
        Plot drawdown chart
        
        Args:
            save_path: Path to save figure (optional)
        """
        if self.trades_df.empty:
            print("No trades to plot")
            return
        
        # Calculate drawdown
        df = self.trades_df.copy()
        df['peak'] = df['capital'].cummax()
        df['drawdown'] = df['capital'] - df['peak']
        df['drawdown_pct'] = (df['drawdown'] / df['peak']) * 100
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)
        
        # Plot 1: Capital with peak
        ax1.plot(df.index, df['capital'], linewidth=2, label='Capital', color='#2E86AB')
        ax1.plot(df.index, df['peak'], linewidth=1, linestyle='--', 
                label='Peak Capital', color='green', alpha=0.7)
        ax1.fill_between(df.index, df['capital'], df['peak'], 
                        color='red', alpha=0.2)
        ax1.set_ylabel('Capital (₹)', fontsize=12)
        ax1.set_title('Drawdown Analysis', fontsize=14, fontweight='bold')
        ax1.legend(loc='best')
        ax1.grid(True, alpha=0.3)
        ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'₹{x:,.0f}'))
        
        # Plot 2: Drawdown percentage
        ax2.fill_between(df.index, 0, df['drawdown_pct'], 
                        color='red', alpha=0.5, label='Drawdown %')
        ax2.set_xlabel('Trade Number', fontsize=12)
        ax2.set_ylabel('Drawdown (%)', fontsize=12)
        ax2.legend(loc='best')
        ax2.grid(True, alpha=0.3)
        
        # Mark maximum drawdown
        max_dd_idx = df['drawdown_pct'].idxmin()
        max_dd = df.loc[max_dd_idx, 'drawdown_pct']
        ax2.plot(max_dd_idx, max_dd, 'ro', markersize=10, 
                label=f'Max DD: {max_dd:.2f}%')
        ax2.legend(loc='best')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ Drawdown chart saved to: {save_path}")
        
        plt.show()
    
    def plot_monthly_returns(self, save_path: str = None):
        """
        Plot monthly returns heatmap
        
        Args:
            save_path: Path to save figure (optional)
        """
        if self.trades_df.empty or 'date' not in self.trades_df.columns:
            print("No date data to plot")
            return
        
        df = self.trades_df.copy()
        df['date'] = pd.to_datetime(df['date'])
        df['year'] = df['date'].dt.year
        df['month'] = df['date'].dt.month
        
        # Calculate monthly returns
        monthly = df.groupby(['year', 'month'])['pnl'].sum().reset_index()
        monthly['return_pct'] = (monthly['pnl'] / self.initial_capital) * 100
        
        # Pivot for heatmap
        heatmap_data = monthly.pivot(index='month', columns='year', values='return_pct')
        
        # Create heatmap
        fig, ax = plt.subplots(figsize=(12, 8))
        
        sns.heatmap(heatmap_data, annot=True, fmt='.2f', cmap='RdYlGn', 
                   center=0, cbar_kws={'label': 'Return (%)'}, ax=ax)
        
        ax.set_title('Monthly Returns Heatmap', fontsize=14, fontweight='bold')
        ax.set_xlabel('Year', fontsize=12)
        ax.set_ylabel('Month', fontsize=12)
        
        # Set month labels
        month_labels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                       'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        ax.set_yticklabels(month_labels, rotation=0)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ Monthly returns heatmap saved to: {save_path}")
        
        plt.show()
    
    def plot_trade_distribution(self, save_path: str = None):
        """
        Plot distribution of trade P&L
        
        Args:
            save_path: Path to save figure (optional)
        """
        if self.trades_df.empty or 'pnl' not in self.trades_df.columns:
            print("No P&L data to plot")
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Histogram
        ax1.hist(self.trades_df['pnl'], bins=20, color='#2E86AB', 
                alpha=0.7, edgecolor='black')
        ax1.axvline(x=0, color='red', linestyle='--', linewidth=2, alpha=0.7)
        ax1.set_xlabel('P&L (₹)', fontsize=12)
        ax1.set_ylabel('Frequency', fontsize=12)
        ax1.set_title('Trade P&L Distribution', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        
        # Box plot
        winning_trades = self.trades_df[self.trades_df['pnl'] > 0]['pnl']
        losing_trades = self.trades_df[self.trades_df['pnl'] <= 0]['pnl']
        
        box_data = [winning_trades, losing_trades]
        bp = ax2.boxplot(box_data, labels=['Winning Trades', 'Losing Trades'],
                        patch_artist=True)
        
        bp['boxes'][0].set_facecolor('green')
        bp['boxes'][0].set_alpha(0.5)
        bp['boxes'][1].set_facecolor('red')
        bp['boxes'][1].set_alpha(0.5)
        
        ax2.set_ylabel('P&L (₹)', fontsize=12)
        ax2.set_title('Win/Loss Distribution', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ Trade distribution saved to: {save_path}")
        
        plt.show()
    
    def plot_win_rate_over_time(self, window: int = 10, save_path: str = None):
        """
        Plot rolling win rate over time
        
        Args:
            window: Rolling window size
            save_path: Path to save figure (optional)
        """
        if self.trades_df.empty or 'pnl' not in self.trades_df.columns:
            print("No data to plot")
            return
        
        df = self.trades_df.copy()
        df['win'] = (df['pnl'] > 0).astype(int)
        df['rolling_win_rate'] = df['win'].rolling(window=window).mean() * 100
        
        fig, ax = plt.subplots(figsize=(14, 6))
        
        ax.plot(df.index, df['rolling_win_rate'], linewidth=2, 
               color='#2E86AB', label=f'{window}-Trade Rolling Win Rate')
        ax.axhline(y=50, color='red', linestyle='--', alpha=0.5, label='Break-even (50%)')
        
        # Shade above/below 50%
        ax.fill_between(df.index, 50, df['rolling_win_rate'],
                       where=df['rolling_win_rate'] >= 50,
                       color='green', alpha=0.2)
        ax.fill_between(df.index, 50, df['rolling_win_rate'],
                       where=df['rolling_win_rate'] < 50,
                       color='red', alpha=0.2)
        
        ax.set_xlabel('Trade Number', fontsize=12)
        ax.set_ylabel('Win Rate (%)', fontsize=12)
        ax.set_title(f'Rolling Win Rate (Window: {window} trades)', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)
        ax.set_ylim([0, 100])
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ Win rate chart saved to: {save_path}")
        
        plt.show()
    
    def plot_comprehensive_dashboard(self, save_path: str = None):
        """
        Create comprehensive dashboard with all key metrics
        
        Args:
            save_path: Path to save figure (optional)
        """
        if self.trades_df.empty:
            print("No trades to plot")
            return
        
        fig = plt.figure(figsize=(16, 12))
        gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
        
        # 1. Equity Curve
        ax1 = fig.add_subplot(gs[0, :])
        ax1.plot(self.trades_df.index, self.trades_df['capital'], 
                linewidth=2, color='#2E86AB')
        ax1.axhline(y=self.initial_capital, color='gray', linestyle='--', alpha=0.5)
        ax1.fill_between(self.trades_df.index, self.initial_capital, 
                        self.trades_df['capital'],
                        where=self.trades_df['capital'] >= self.initial_capital,
                        color='green', alpha=0.2)
        ax1.set_title('Equity Curve', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Capital (₹)')
        ax1.grid(True, alpha=0.3)
        
        # 2. Drawdown
        df = self.trades_df.copy()
        df['peak'] = df['capital'].cummax()
        df['drawdown_pct'] = ((df['capital'] - df['peak']) / df['peak']) * 100
        
        ax2 = fig.add_subplot(gs[1, 0])
        ax2.fill_between(df.index, 0, df['drawdown_pct'], color='red', alpha=0.5)
        ax2.set_title('Drawdown', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Drawdown (%)')
        ax2.grid(True, alpha=0.3)
        
        # 3. Trade Distribution
        ax3 = fig.add_subplot(gs[1, 1])
        ax3.hist(self.trades_df['pnl'], bins=15, color='#2E86AB', 
                alpha=0.7, edgecolor='black')
        ax3.axvline(x=0, color='red', linestyle='--', linewidth=2)
        ax3.set_title('P&L Distribution', fontsize=12, fontweight='bold')
        ax3.set_xlabel('P&L (₹)')
        ax3.set_ylabel('Frequency')
        ax3.grid(True, alpha=0.3)
        
        # 4. Win Rate
        df['win'] = (df['pnl'] > 0).astype(int)
        df['rolling_wr'] = df['win'].rolling(window=10).mean() * 100
        
        ax4 = fig.add_subplot(gs[2, 0])
        ax4.plot(df.index, df['rolling_wr'], linewidth=2, color='#2E86AB')
        ax4.axhline(y=50, color='red', linestyle='--', alpha=0.5)
        ax4.set_title('Rolling Win Rate (10 trades)', fontsize=12, fontweight='bold')
        ax4.set_ylabel('Win Rate (%)')
        ax4.set_ylim([0, 100])
        ax4.grid(True, alpha=0.3)
        
        # 5. Cumulative P&L
        ax5 = fig.add_subplot(gs[2, 1])
        ax5.plot(df.index, df['cumulative_pnl'], linewidth=2, color='green')
        ax5.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        ax5.fill_between(df.index, 0, df['cumulative_pnl'],
                        where=df['cumulative_pnl'] >= 0,
                        color='green', alpha=0.2)
        ax5.fill_between(df.index, 0, df['cumulative_pnl'],
                        where=df['cumulative_pnl'] < 0,
                        color='red', alpha=0.2)
        ax5.set_title('Cumulative P&L', fontsize=12, fontweight='bold')
        ax5.set_ylabel('Cumulative P&L (₹)')
        ax5.grid(True, alpha=0.3)
        
        fig.suptitle('Backtest Performance Dashboard', 
                    fontsize=16, fontweight='bold', y=0.995)
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ Dashboard saved to: {save_path}")
        
        plt.show()
    
    def save_all_charts(self, output_dir: Path = None):
        """
        Generate and save all charts
        
        Args:
            output_dir: Directory to save charts (defaults to logs/)
        """
        if output_dir is None:
            output_dir = LOGS_DIR / "charts"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print("\nGenerating all charts...")
        
        self.plot_equity_curve(save_path=output_dir / "equity_curve.png")
        self.plot_drawdown(save_path=output_dir / "drawdown.png")
        self.plot_trade_distribution(save_path=output_dir / "trade_distribution.png")
        self.plot_win_rate_over_time(save_path=output_dir / "win_rate.png")
        self.plot_comprehensive_dashboard(save_path=output_dir / "dashboard.png")
        
        if 'date' in self.trades_df.columns:
            self.plot_monthly_returns(save_path=output_dir / "monthly_returns.png")
        
        print(f"\n✓ All charts saved to: {output_dir}")


# Test function
def test_visualizer():
    """Test visualizer"""
    print("\n" + "="*60)
    print("TESTING BACKTEST VISUALIZER")
    print("="*60)
    
    # Generate sample trades
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=50, freq='D')
    
    trades = []
    for i, date in enumerate(dates):
        # 60% win rate
        pnl = np.random.choice([8000, -4000], p=[0.6, 0.4])
        trades.append({
            'date': date,
            'pnl': pnl,
            'entry_time': date + pd.Timedelta(hours=9, minutes=50),
            'exit_time': date + pd.Timedelta(hours=14, minutes=30)
        })
    
    visualizer = BacktestVisualizer(trades, initial_capital=100000)
    
    print("\nGenerating sample charts...")
    visualizer.plot_equity_curve()
    # visualizer.plot_drawdown()
    # visualizer.plot_trade_distribution()
    # visualizer.plot_comprehensive_dashboard()
    
    print("\n" + "="*60)
    print("VISUALIZER TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_visualizer()