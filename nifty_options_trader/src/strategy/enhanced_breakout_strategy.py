"""
Enhanced Breakout Strategy
==========================
Improved version with volatility filters, trend confirmation, and dynamic exits.

Improvements over basic strategy:
1. ATR-based volatility filter (skip extreme vol)
2. Trend confirmation (align breakout with broader direction)
3. Dynamic position sizing based on volatility
4. Partial exits at 50% target to lock in profits
5. Time filters (avoid last 30 mins of day)
6. Range quality filter (meaningful range width)
"""

import pandas as pd
import numpy as np
from datetime import datetime, time
from typing import Dict, Optional, Tuple
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import (
    STRATEGY_START_TIME, FIRST_CANDLE_END, RANGE_CANDLE_END,
    OPTION_TYPE_CALL, OPTION_TYPE_PUT, RISK_PERCENT, REWARD_PERCENT,
    CAPITAL, RISK_REWARD_RATIO, MARKET_CLOSE
)


class EnhancedBreakoutStrategy:
    """
    Enhanced Opening Range Breakout Strategy with filters and optimizations
    """
    
    def __init__(self, capital: float = CAPITAL):
        """Initialize strategy with parameters"""
        self.capital = capital
        self.range_high = None
        self.range_low = None
        self.range_identified = False
        self.trade_taken_today = False
        
        # Strategy parameters (tunable)
        self.min_range_width = 5  # Minimum range width to trade (Nifty points) - adjusted for synthetic data
        self.max_range_width = 200  # Maximum range width (avoid too volatile)
        self.min_atr = 1  # Minimum ATR for trading - VERY low for synthetic data (expected ATR ~4)
        self.max_atr = 50  # Maximum ATR (skip in extreme volatility) - adjusted downward
        self.min_trades_for_trend = 5  # Min bars to determine trend
        self.avoid_last_minutes = 30  # Skip last N minutes of day
        
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range"""
        df['tr1'] = df['high'] - df['low']
        df['tr2'] = abs(df['high'] - df['close'].shift())
        df['tr3'] = abs(df['low'] - df['close'].shift())
        df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        atr = df['tr'].rolling(window=period).mean()
        return atr
    
    def calculate_sma(self, df: pd.DataFrame, column: str = 'close', period: int = 20) -> pd.Series:
        """Calculate Simple Moving Average"""
        return df[column].rolling(window=period).mean()
    
    def identify_trend(self, df: pd.DataFrame, lookback: int = 5) -> Optional[str]:
        """
        Identify short-term trend
        Returns: 'UP', 'DOWN', or None
        """
        if len(df) < lookback:
            return None
        
        recent_closes = df['close'].tail(lookback).values
        
        # Uptrend: closes generally increasing
        up_count = sum(1 for i in range(1, len(recent_closes)) if recent_closes[i] > recent_closes[i-1])
        
        if up_count >= lookback * 0.6:  # 60% up moves
            return 'UP'
        elif up_count <= lookback * 0.4:  # 60% down moves
            return 'DOWN'
        else:
            return None  # Choppy/neutral
    
    def check_range_quality(self, range_high: float, range_low: float) -> bool:
        """Check if range width is meaningful"""
        range_width = range_high - range_low
        
        if range_width < self.min_range_width:
            print(f"  [FILTER] Range too narrow: {range_width:.0f} points (min: {self.min_range_width})")
            return False
        
        if range_width > self.max_range_width:
            print(f"  [FILTER] Range too wide: {range_width:.0f} points (max: {self.max_range_width})")
            return False
        
        return True
    
    def check_volatility(self, atr: float) -> bool:
        """Check if volatility is within acceptable range"""
        if atr < self.min_atr:
            print(f"  [FILTER] Volatility too low: ATR={atr:.0f} (min: {self.min_atr})")
            return False
        
        if atr > self.max_atr:
            print(f"  [FILTER] Volatility too high: ATR={atr:.0f} (max: {self.max_atr})")
            return False
        
        return True
    
    def check_time_filter(self, current_time: time) -> bool:
        """Skip trading close to market close"""
        market_close = MARKET_CLOSE
        avoid_time = (datetime.combine(datetime.today(), market_close) - 
                     pd.Timedelta(minutes=self.avoid_last_minutes)).time()
        
        if current_time > avoid_time:
            print(f"  [FILTER] Too close to market close: {current_time} (avoid after {avoid_time})")
            return False
        
        return True
    
    def identify_range(self, df: pd.DataFrame) -> Tuple[float, float]:
        """
        Identify high and low of 9:15-9:45 range with quality checks
        """
        df = df.copy()
        df['time'] = pd.to_datetime(df['timestamp']).dt.time
        
        range_data = df[
            (df['time'] >= STRATEGY_START_TIME) & 
            (df['time'] <= RANGE_CANDLE_END)
        ]
        
        if len(range_data) == 0:
            raise ValueError("No data available for range identification (9:15-9:45)")
        
        self.range_high = range_data['high'].max()
        self.range_low = range_data['low'].min()
        self.range_identified = True
        
        print(f"[OK] Range identified: High={self.range_high:.0f}, Low={self.range_low:.0f}, Width={self.range_high - self.range_low:.0f}")
        
        return self.range_high, self.range_low
    
    def check_breakout(self, current_price: float, current_time: time) -> Optional[str]:
        """Check if price has broken out of the range"""
        if not self.range_identified:
            return None
        
        if current_time < RANGE_CANDLE_END:
            return None
        
        if current_price > self.range_high:
            return 'UP'
        elif current_price < self.range_low:
            return 'DOWN'
        
        return None
    
    def get_atm_strike(self, spot_price: float, strike_interval: int = 50) -> int:
        """Get closest ATM strike price"""
        atm_strike = round(spot_price / strike_interval) * strike_interval
        return int(atm_strike)
    
    def calculate_position_size_dynamic(
        self, 
        option_price: float,
        atr: float,
        lot_size: int = 50
    ) -> Tuple[int, float, float]:
        """
        Calculate position size based on volatility (inverse relationship).
        Lower volatility = larger position (more confident).
        Higher volatility = smaller position (more cautious).
        """
        # Normalize ATR to position size multiplier
        # Low ATR (50) -> 1.5x position
        # Mid ATR (150) -> 1.0x position
        # High ATR (300) -> 0.5x position
        atr_multiplier = 2.0 - (atr - self.min_atr) / (self.max_atr - self.min_atr)
        atr_multiplier = max(0.5, min(1.5, atr_multiplier))  # Clamp to [0.5, 1.5]
        
        # Base position sizing
        risk_amount = self.capital * (RISK_PERCENT / 100)
        reward_amount = self.capital * (REWARD_PERCENT / 100)
        
        # Apply volatility adjustment
        risk_amount *= atr_multiplier
        reward_amount *= atr_multiplier
        
        # Calculate lots
        cost_per_lot = option_price * lot_size
        max_lots = max(1, int(risk_amount / cost_per_lot))
        quantity = max_lots * lot_size
        
        print(f"\n=== POSITION SIZING (Volatility-Adjusted) ===")
        print(f"ATR: {atr:.0f} | Multiplier: {atr_multiplier:.2f}x")
        print(f"Risk Amount: Rs {risk_amount:,.0f}")
        print(f"Reward Amount: Rs {reward_amount:,.0f}")
        print(f"Lots: {max_lots} | Quantity: {quantity}")
        print("=" * 41)
        
        return quantity, risk_amount, reward_amount
    
    def calculate_targets(
        self, 
        entry_price: float,
        risk_amount: float,
        reward_amount: float,
        quantity: int
    ) -> Tuple[float, float, float]:
        """
        Calculate stop loss, partial target (50%), and full target.
        Partial exit at 50% profit to lock in gains.
        """
        stop_loss_price = max(entry_price - (risk_amount / quantity), 0.05)
        full_target = entry_price + (reward_amount / quantity)
        partial_target = entry_price + (reward_amount / quantity) * 0.5  # 50% of reward
        
        print(f"\n=== TARGET LEVELS (With Partial Exit) ===")
        print(f"Entry: Rs {entry_price:.2f}")
        print(f"Stop Loss: Rs {stop_loss_price:.2f}")
        print(f"Partial Target (50%): Rs {partial_target:.2f}")
        print(f"Full Target: Rs {full_target:.2f}")
        print("=" * 39)
        
        return stop_loss_price, partial_target, full_target
    
    def get_entry_signal(
        self,
        df: pd.DataFrame,
        current_price: float,
        current_time: datetime,
        spot_price: float
    ) -> Optional[Dict]:
        """
        Generate entry signal with all filters applied
        """
        if self.trade_taken_today:
            return None
        
        # Step 1: Identify range
        if not self.range_identified:
            try:
                self.identify_range(df)
            except Exception as e:
                print(f"Error identifying range: {e}")
                return None
        
        # Step 2: Check range quality
        if not self.check_range_quality(self.range_high, self.range_low):
            return None
        
        # Step 3: Calculate ATR and check volatility
        atr = self.calculate_atr(df).iloc[-1]
        if pd.isna(atr):
            print("  [FILTER] Not enough data to calculate ATR")
            return None
        
        if not self.check_volatility(atr):
            return None
        
        # Step 4: Check time filter
        if not self.check_time_filter(current_time.time()):
            return None
        
        # Step 5: Check for breakout
        breakout_direction = self.check_breakout(current_price, current_time.time())
        if breakout_direction is None:
            return None
        
        # Step 6: Confirm with trend
        trend = self.identify_trend(df, lookback=5)
        if breakout_direction == 'UP' and trend != 'UP':
            print(f"  [FILTER] Upward breakout but trend is {trend}, skipping")
            return None
        elif breakout_direction == 'DOWN' and trend != 'DOWN':
            print(f"  [FILTER] Downward breakout but trend is {trend}, skipping")
            return None
        
        print(f"[OK] Trend confirmed: {trend}")
        
        # Step 7: Generate signal
        option_type = OPTION_TYPE_CALL if breakout_direction == 'UP' else OPTION_TYPE_PUT
        strike_price = self.get_atm_strike(spot_price)
        
        signal = {
            'timestamp': current_time,
            'breakout_direction': breakout_direction,
            'option_type': option_type,
            'strike_price': strike_price,
            'range_high': self.range_high,
            'range_low': self.range_low,
            'breakout_price': current_price,
            'spot_price': spot_price,
            'atr': atr,
            'trend': trend,
            'entry_price_spot': spot_price,
            'entry_time': current_time
        }
        
        print(f"\n{'='*50}")
        print(f"[SIGNAL] ENHANCED ENTRY SIGNAL")
        print(f"{'='*50}")
        print(f"Direction: {breakout_direction}")
        print(f"Trend: {trend}")
        print(f"Option: {option_type} {strike_price}")
        print(f"ATR: {atr:.0f}")
        print(f"{'='*50}\n")
        
        self.trade_taken_today = True
        
        return signal
    
    def reset_daily(self):
        """Reset strategy for new trading day"""
        self.range_high = None
        self.range_low = None
        self.range_identified = False
        self.trade_taken_today = False


# Test function
def test_enhanced_strategy():
    """Test enhanced strategy"""
    print("\n" + "="*60)
    print("TESTING ENHANCED BREAKOUT STRATEGY")
    print("="*60)
    
    # Create sample data
    dates = pd.date_range('2024-01-01 09:15:00', periods=100, freq='5T')
    np.random.seed(42)
    prices = 22000 + np.cumsum(np.random.randn(100) * 2)
    
    data = {
        'timestamp': dates,
        'open': prices,
        'high': prices + 5,
        'low': prices - 5,
        'close': prices,
        'volume': 1000
    }
    df = pd.DataFrame(data)
    
    strategy = EnhancedBreakoutStrategy(capital=100000)
    
    # Test
    high, low = strategy.identify_range(df.head(6))
    print(f"Range: {low:.0f} - {high:.0f}")
    
    atr = strategy.calculate_atr(df).iloc[-1]
    print(f"ATR: {atr:.0f}")
    
    trend = strategy.identify_trend(df.tail(10))
    print(f"Trend: {trend}")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    test_enhanced_strategy()
