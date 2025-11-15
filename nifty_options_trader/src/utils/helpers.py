"""
Helper Functions
================
Utility functions used across the system.
"""

from datetime import datetime, time
import pytz
from typing import Dict, List
import pandas as pd


def is_market_open(timezone_str: str = "Asia/Kolkata") -> bool:
    """
    Check if market is currently open
    
    Returns:
        bool: True if market is open
    """
    tz = pytz.timezone(timezone_str)
    now = datetime.now(tz).time()
    
    market_open = time(9, 15)
    market_close = time(15, 30)
    
    return market_open <= now <= market_close


def is_trading_day() -> bool:
    """
    Check if today is a trading day (Monday-Friday)
    
    Returns:
        bool: True if trading day
    """
    return datetime.now().weekday() < 5  # 0-4 are Mon-Fri


def calculate_pnl(entry_price: float, exit_price: float, quantity: int) -> float:
    """
    Calculate P&L for a trade
    
    Args:
        entry_price: Entry price
        exit_price: Exit price
        quantity: Quantity traded
    
    Returns:
        float: P&L amount
    """
    return (exit_price - entry_price) * quantity


def format_currency(amount: float) -> str:
    """
    Format amount in Indian currency format
    
    Args:
        amount: Amount to format
    
    Returns:
        str: Formatted currency string
    """
    return f"₹{amount:,.2f}"


def get_next_weekly_expiry() -> str:
    """
    Get next weekly expiry date for Nifty options
    
    Returns:
        str: Expiry date in YYYY-MM-DD format
    """
    today = datetime.now()
    
    # Weekly expiry is on Thursday
    days_until_thursday = (3 - today.weekday()) % 7
    if days_until_thursday == 0 and today.time() > time(15, 30):
        days_until_thursday = 7
    
    expiry_date = today + pd.Timedelta(days=days_until_thursday)
    return expiry_date.strftime("%Y-%m-%d")


def round_to_nearest(value: float, base: int = 50) -> int:
    """
    Round value to nearest base (for strike prices)
    
    Args:
        value: Value to round
        base: Base to round to (default 50 for Nifty)
    
    Returns:
        int: Rounded value
    """
    return int(round(value / base) * base)


def validate_trade_params(trade_dict: Dict) -> bool:
    """
    Validate trade parameters before execution
    
    Args:
        trade_dict: Trade parameters dictionary
    
    Returns:
        bool: True if valid
    """
    required_keys = [
        'option_type', 'strike_price', 'entry_price',
        'quantity', 'stop_loss', 'target'
    ]
    
    for key in required_keys:
        if key not in trade_dict:
            print(f"Missing required key: {key}")
            return False
    
    # Validate values
    if trade_dict['quantity'] <= 0:
        print("Quantity must be positive")
        return False
    
    if trade_dict['entry_price'] <= 0:
        print("Entry price must be positive")
        return False
    
    if trade_dict['stop_loss'] >= trade_dict['entry_price']:
        print("Stop loss must be below entry price")
        return False
    
    if trade_dict['target'] <= trade_dict['entry_price']:
        print("Target must be above entry price")
        return False
    
    return True


def create_trade_summary(trades_list: List[Dict]) -> Dict:
    """
    Create summary statistics from list of trades
    
    Args:
        trades_list: List of trade dictionaries
    
    Returns:
        Dict with summary statistics
    """
    if not trades_list:
        return {
            'total_trades': 0,
            'total_pnl': 0,
            'win_rate': 0,
            'avg_pnl': 0
        }
    
    df = pd.DataFrame(trades_list)
    
    total_trades = len(df)
    winning_trades = len(df[df['net_pnl'] > 0])
    
    summary = {
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': total_trades - winning_trades,
        'win_rate': (winning_trades / total_trades * 100) if total_trades > 0 else 0,
        'total_pnl': df['net_pnl'].sum(),
        'avg_pnl': df['net_pnl'].mean(),
        'best_trade': df['net_pnl'].max(),
        'worst_trade': df['net_pnl'].min()
    }
    
    return summary