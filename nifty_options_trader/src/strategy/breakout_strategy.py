"""
Breakout Strategy
=================
Core trading strategy logic for 9:15-9:45 range breakout.

Strategy Rules:
1. Mark high/low of 9:15-9:30 and 9:30-9:45 candles combined
2. After 9:45, wait for breakout
3. Breakout UP → Buy CALL option (ATM)
4. Breakout DOWN → Buy PUT option (ATM)
5. Risk: 4% of capital
6. Target: 8% of capital (1:2 risk:reward)
7. Only 1 trade per day

Key Functions:
- identify_range(): Find high/low of opening range
- check_breakout(): Detect breakout after 9:45
- get_atm_strike(): Find closest ATM strike price
- calculate_position_size(): Calculate lot size based on risk
- get_entry_signal(): Main function to get trade signal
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
    CAPITAL, RISK_REWARD_RATIO
)


class BreakoutStrategy:
    """
    Opening Range Breakout Strategy for Nifty Options
    """
    
    def __init__(self, capital: float = CAPITAL):
        """
        Initialize strategy
        
        Args:
            capital: Trading capital
        """
        self.capital = capital
        self.range_high = None
        self.range_low = None
        self.range_identified = False
        self.trade_taken_today = False
        
    def identify_range(self, df: pd.DataFrame) -> Tuple[float, float]:
        """
        Identify high and low of 9:15-9:45 range
        
        Args:
            df: DataFrame with columns ['timestamp', 'open', 'high', 'low', 'close']
                Must contain data from 9:15 to 9:45
        
        Returns:
            Tuple of (range_high, range_low)
        """
        # Filter data between 9:15 and 9:45
        df['time'] = pd.to_datetime(df['timestamp']).dt.time
        
        range_data = df[
            (df['time'] >= STRATEGY_START_TIME) & 
            (df['time'] <= RANGE_CANDLE_END)
        ]
        
        if len(range_data) == 0:
            raise ValueError("No data available for range identification (9:15-9:45)")
        
        # Get highest high and lowest low of the range
        self.range_high = range_data['high'].max()
        self.range_low = range_data['low'].min()
        self.range_identified = True
        
        print(f"✓ Range identified: High={self.range_high}, Low={self.range_low}")
        
        return self.range_high, self.range_low
    
    def check_breakout(self, current_price: float, current_time: time) -> Optional[str]:
        """
        Check if price has broken out of the range
        
        Args:
            current_price: Current market price
            current_time: Current time
            
        Returns:
            'UP' if breakout above range_high
            'DOWN' if breakout below range_low
            None if no breakout
        """
        if not self.range_identified:
            return None
        
        # Only check for breakout after 9:45
        if current_time < RANGE_CANDLE_END:
            return None
        
        # Check for upward breakout
        if current_price > self.range_high:
            print(f"✓ UPWARD BREAKOUT detected at {current_price} (High: {self.range_high})")
            return 'UP'
        
        # Check for downward breakout
        elif current_price < self.range_low:
            print(f"✓ DOWNWARD BREAKOUT detected at {current_price} (Low: {self.range_low})")
            return 'DOWN'
        
        return None
    
    def get_atm_strike(self, spot_price: float, strike_interval: int = 50) -> int:
        """
        Get closest ATM strike price
        
        Args:
            spot_price: Current Nifty spot price
            strike_interval: Strike price interval (50 for Nifty)
            
        Returns:
            int: Closest ATM strike price
        """
        # Round to nearest strike
        atm_strike = round(spot_price / strike_interval) * strike_interval
        
        print(f"✓ ATM Strike: {atm_strike} (Spot: {spot_price})")
        
        return int(atm_strike)
    
    def calculate_position_size(
        self, 
        option_price: float, 
        lot_size: int = 50
    ) -> Tuple[int, float, float]:
        """
        Calculate number of lots to trade based on risk management
        
        Risk: 4% of capital
        Target: 8% of capital (1:2 RR)
        
        Args:
            option_price: Current option premium price
            lot_size: Lot size (50 for Nifty options)
            
        Returns:
            Tuple of (quantity, risk_amount, reward_amount)
        """
        # Calculate risk and reward amounts
        risk_amount = self.capital * (RISK_PERCENT / 100)  # 4% of capital
        reward_amount = self.capital * (REWARD_PERCENT / 100)  # 8% of capital
        
        # Calculate number of lots
        # Each lot costs: option_price * lot_size
        cost_per_lot = option_price * lot_size
        
        # Maximum lots we can buy with risk amount
        max_lots = int(risk_amount / cost_per_lot)
        
        # Ensure at least 1 lot
        max_lots = max(1, max_lots)
        
        # Total quantity
        quantity = max_lots * lot_size
        
        print(f"\n=== POSITION SIZING ===")
        print(f"Capital: ₹{self.capital:,.0f}")
        print(f"Risk Amount (4%): ₹{risk_amount:,.0f}")
        print(f"Reward Amount (8%): ₹{reward_amount:,.0f}")
        print(f"Option Price: ₹{option_price}")
        print(f"Lots: {max_lots}")
        print(f"Quantity: {quantity}")
        print(f"Total Cost: ₹{cost_per_lot * max_lots:,.0f}")
        print("=" * 23)
        
        return quantity, risk_amount, reward_amount
    
    def calculate_targets(
        self, 
        entry_price: float,
        risk_amount: float,
        reward_amount: float,
        quantity: int
    ) -> Tuple[float, float]:
        """
        Calculate stop loss and target prices
        
        Args:
            entry_price: Option entry price
            risk_amount: Risk amount in rupees
            reward_amount: Reward amount in rupees
            quantity: Total quantity
            
        Returns:
            Tuple of (stop_loss_price, target_price)
        """
        # Stop loss: Entry price - (risk_amount / quantity)
        stop_loss_price = entry_price - (risk_amount / quantity)
        stop_loss_price = max(stop_loss_price, 0.05)  # Minimum 0.05
        
        # Target: Entry price + (reward_amount / quantity)
        target_price = entry_price + (reward_amount / quantity)
        
        print(f"\n=== TARGET LEVELS ===")
        print(f"Entry: ₹{entry_price:.2f}")
        print(f"Stop Loss: ₹{stop_loss_price:.2f} (Risk: ₹{risk_amount:,.0f})")
        print(f"Target: ₹{target_price:.2f} (Reward: ₹{reward_amount:,.0f})")
        print(f"Risk:Reward = 1:{RISK_REWARD_RATIO}")
        print("=" * 21)
        
        return stop_loss_price, target_price
    
    def get_entry_signal(
        self,
        df: pd.DataFrame,
        current_price: float,
        current_time: datetime,
        spot_price: float
    ) -> Optional[Dict]:
        """
        Main function to generate entry signal
        
        Args:
            df: Historical data with opening range
            current_price: Current Nifty price
            current_time: Current datetime
            spot_price: Current spot price
            
        Returns:
            Dict with trade details or None if no signal
        """
        # Check if trade already taken today
        if self.trade_taken_today:
            return None
        
        # Step 1: Identify range if not done
        if not self.range_identified:
            try:
                self.identify_range(df)
            except Exception as e:
                print(f"Error identifying range: {e}")
                return None
        
        # Step 2: Check for breakout
        breakout_direction = self.check_breakout(current_price, current_time.time())
        
        if breakout_direction is None:
            return None
        
        # Step 3: Determine option type
        option_type = OPTION_TYPE_CALL if breakout_direction == 'UP' else OPTION_TYPE_PUT
        
        # Step 4: Get ATM strike
        strike_price = self.get_atm_strike(spot_price)
        
        # Step 5: Return signal (actual option price will be fetched by trader)
        signal = {
            'timestamp': current_time,
            'breakout_direction': breakout_direction,
            'option_type': option_type,
            'strike_price': strike_price,
            'range_high': self.range_high,
            'range_low': self.range_low,
            'breakout_price': current_price,
            'spot_price': spot_price
        }
        
        # Mark trade as taken
        self.trade_taken_today = True
        
        print(f"\n{'='*50}")
        print(f"🔔 ENTRY SIGNAL GENERATED")
        print(f"{'='*50}")
        print(f"Direction: {breakout_direction}")
        print(f"Option Type: {option_type}")
        print(f"Strike: {strike_price}")
        print(f"Range: {self.range_low} - {self.range_high}")
        print(f"Breakout Price: {current_price}")
        print(f"{'='*50}\n")
        
        return signal
    
    def reset_daily(self):
        """Reset strategy for new trading day"""
        self.range_high = None
        self.range_low = None
        self.range_identified = False
        self.trade_taken_today = False
        print("✓ Strategy reset for new trading day")


# Test function
def test_strategy():
    """Test strategy with sample data"""
    print("\n" + "="*50)
    print("TESTING BREAKOUT STRATEGY")
    print("="*50)
    
    # Create sample data
    data = {
        'timestamp': pd.date_range('2024-01-01 09:15:00', periods=10, freq='5T'),
        'open': [22000, 22010, 22020, 22030, 22040, 22050, 22060, 22070, 22080, 22090],
        'high': [22010, 22020, 22030, 22040, 22050, 22060, 22070, 22080, 22090, 22100],
        'low': [21990, 22000, 22010, 22020, 22030, 22040, 22050, 22060, 22070, 22080],
        'close': [22000, 22010, 22020, 22030, 22040, 22050, 22060, 22070, 22080, 22090]
    }
    df = pd.DataFrame(data)
    
    strategy = BreakoutStrategy(capital=100000)
    
    # Identify range
    high, low = strategy.identify_range(df)
    print(f"\nRange: {low} - {high}")
    
    # Check breakout
    breakout = strategy.check_breakout(22100, time(9, 50))
    print(f"Breakout: {breakout}")
    
    # Get ATM strike
    strike = strategy.get_atm_strike(22050)
    print(f"ATM Strike: {strike}")
    
    # Calculate position size
    qty, risk, reward = strategy.calculate_position_size(option_price=100)
    
    # Calculate targets
    sl, target = strategy.calculate_targets(100, risk, reward, qty)
    
    print("\n" + "="*50)
    print("STRATEGY TEST COMPLETED")
    print("="*50)


if __name__ == "__main__":
    test_strategy()