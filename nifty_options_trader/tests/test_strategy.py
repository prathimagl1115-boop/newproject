"""
Test Strategy
=============
Unit tests for breakout strategy.
"""

import pytest
import pandas as pd
from datetime import datetime, time
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.strategy.breakout_strategy import BreakoutStrategy


def test_strategy_initialization():
    """Test strategy initialization"""
    strategy = BreakoutStrategy(capital=100000)
    assert strategy.capital == 100000
    assert strategy.range_high is None
    assert strategy.range_low is None
    assert strategy.range_identified == False


def test_identify_range():
    """Test range identification"""
    strategy = BreakoutStrategy()
    
    # Create sample data
    data = {
        'timestamp': pd.date_range('2024-01-01 09:15:00', periods=7, freq='5T'),
        'open': [22000, 22010, 22020, 22005, 22015, 22025, 22030],
        'high': [22020, 22030, 22040, 22025, 22035, 22045, 22050],
        'low': [21990, 22000, 22010, 21995, 22005, 22015, 22020],
        'close': [22010, 22020, 22030, 22015, 22025, 22035, 22040]
    }
    df = pd.DataFrame(data)
    
    high, low = strategy.identify_range(df)
    
    assert high == 22040  # Highest high in range
    assert low == 21990   # Lowest low in range
    assert strategy.range_identified == True


def test_check_breakout_up():
    """Test upward breakout detection"""
    strategy = BreakoutStrategy()
    strategy.range_high = 22050
    strategy.range_low = 22000
    strategy.range_identified = True
    
    # Test upward breakout
    result = strategy.check_breakout(22055, time(9, 50))
    assert result == 'UP'


def test_check_breakout_down():
    """Test downward breakout detection"""
    strategy = BreakoutStrategy()
    strategy.range_high = 22050
    strategy.range_low = 22000
    strategy.range_identified = True
    
    # Test downward breakout
    result = strategy.check_breakout(21995, time(9, 50))
    assert result == 'DOWN'


def test_no_breakout():
    """Test when price is within range"""
    strategy = BreakoutStrategy()
    strategy.range_high = 22050
    strategy.range_low = 22000
    strategy.range_identified = True
    
    result = strategy.check_breakout(22025, time(9, 50))
    assert result is None


def test_get_atm_strike():
    """Test ATM strike calculation"""
    strategy = BreakoutStrategy()
    
    assert strategy.get_atm_strike(22025) == 22000
    assert strategy.get_atm_strike(22049) == 22050
    assert strategy.get_atm_strike(22076) == 22100


def test_position_sizing():
    """Test position size calculation"""
    strategy = BreakoutStrategy(capital=100000)
    
    option_price = 100
    quantity, risk, reward = strategy.calculate_position_size(option_price, lot_size=50)
    
    assert risk == 4000  # 4% of 100000
    assert reward == 8000  # 8% of 100000
    assert quantity > 0


def test_calculate_targets():
    """Test stop loss and target calculation"""
    strategy = BreakoutStrategy()
    
    entry = 100
    risk = 4000
    reward = 8000
    quantity = 100
    
    sl, target = strategy.calculate_targets(entry, risk, reward, quantity)
    
    assert sl < entry
    assert target > entry
    assert target - entry > entry - sl  # 1:2 RR


if __name__ == "__main__":
    pytest.main([__file__, "-v"])