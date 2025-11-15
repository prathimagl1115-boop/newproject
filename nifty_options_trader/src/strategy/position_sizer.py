"""
Position Sizer
==============
Calculate optimal position size based on risk management rules.
"""

import sys
from pathlib import Path
from typing import Tuple

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import CAPITAL, RISK_PERCENT, REWARD_PERCENT


class PositionSizer:
    """Calculate position sizes based on risk management"""
    
    def __init__(self, capital: float = CAPITAL, risk_percent: float = RISK_PERCENT):
        """
        Initialize position sizer
        
        Args:
            capital: Total trading capital
            risk_percent: Risk percentage per trade (default 4%)
        """
        self.capital = capital
        self.risk_percent = risk_percent
        self.reward_percent = REWARD_PERCENT
        
    def calculate_position_size(
        self,
        entry_price: float,
        stop_loss_price: float,
        lot_size: int = 50
    ) -> Tuple[int, float, float]:
        """
        Calculate position size based on risk per trade
        
        Formula:
        Risk Amount = Capital × Risk%
        Risk Per Unit = Entry Price - Stop Loss Price
        Quantity = Risk Amount / Risk Per Unit
        
        Args:
            entry_price: Entry price of option
            stop_loss_price: Stop loss price
            lot_size: Lot size for the instrument
        
        Returns:
            Tuple of (quantity, risk_amount, max_loss_per_unit)
        """
        # Calculate risk amount (4% of capital)
        risk_amount = self.capital * (self.risk_percent / 100)
        
        # Calculate risk per unit
        risk_per_unit = entry_price - stop_loss_price
        
        if risk_per_unit <= 0:
            raise ValueError("Stop loss must be below entry price")
        
        # Calculate quantity
        # Total units = Risk Amount / Risk Per Unit
        total_units = risk_amount / risk_per_unit
        
        # Round down to nearest lot size
        num_lots = int(total_units / lot_size)
        num_lots = max(1, num_lots)  # At least 1 lot
        
        quantity = num_lots * lot_size
        
        # Recalculate actual risk with rounded quantity
        actual_risk = risk_per_unit * quantity
        
        return quantity, actual_risk, risk_per_unit
    
    def calculate_position_size_by_cost(
        self,
        option_price: float,
        lot_size: int = 50
    ) -> Tuple[int, float, float]:
        """
        Calculate position size based on total cost
        (Alternative method: limit position cost to risk amount)
        
        Args:
            option_price: Current option price
            lot_size: Lot size
        
        Returns:
            Tuple of (quantity, risk_amount, reward_amount)
        """
        # Risk amount (4% of capital)
        risk_amount = self.capital * (self.risk_percent / 100)
        
        # Reward amount (8% of capital)
        reward_amount = self.capital * (self.reward_percent / 100)
        
        # Cost per lot
        cost_per_lot = option_price * lot_size
        
        # Maximum lots we can buy
        max_lots = int(risk_amount / cost_per_lot)
        max_lots = max(1, max_lots)  # At least 1 lot
        
        quantity = max_lots * lot_size
        
        return quantity, risk_amount, reward_amount
    
    def calculate_target_price(
        self,
        entry_price: float,
        stop_loss_price: float,
        risk_reward_ratio: float = 2.0
    ) -> float:
        """
        Calculate target price based on risk:reward ratio
        
        Args:
            entry_price: Entry price
            stop_loss_price: Stop loss price
            risk_reward_ratio: Desired R:R ratio (default 2:1)
        
        Returns:
            float: Target price
        """
        risk = entry_price - stop_loss_price
        reward = risk * risk_reward_ratio
        target_price = entry_price + reward
        
        return target_price
    
    def validate_position_size(
        self,
        quantity: int,
        price: float,
        max_position_value_percent: float = 20.0
    ) -> Tuple[bool, str]:
        """
        Validate if position size is within acceptable limits
        
        Args:
            quantity: Quantity to trade
            price: Price per unit
            max_position_value_percent: Max position value as % of capital
        
        Returns:
            Tuple of (is_valid, message)
        """
        position_value = quantity * price
        position_percent = (position_value / self.capital) * 100
        
        if position_percent > max_position_value_percent:
            return False, f"Position too large: {position_percent:.1f}% of capital"
        
        if quantity <= 0:
            return False, "Quantity must be positive"
        
        return True, "Position size valid"
    
    def calculate_kelly_criterion(
        self,
        win_rate: float,
        avg_win: float,
        avg_loss: float
    ) -> float:
        """
        Calculate Kelly Criterion for optimal position sizing
        
        Kelly % = W - [(1-W) / R]
        Where:
            W = Win rate (as decimal)
            R = Win/Loss ratio
        
        Args:
            win_rate: Historical win rate (0-1)
            avg_win: Average winning trade
            avg_loss: Average losing trade (positive number)
        
        Returns:
            float: Kelly percentage (as percentage, not decimal)
        """
        if avg_loss == 0 or win_rate <= 0 or win_rate >= 1:
            return self.risk_percent  # Return default if invalid
        
        r_ratio = avg_win / avg_loss
        kelly = win_rate - ((1 - win_rate) / r_ratio)
        
        # Kelly as percentage
        kelly_percent = kelly * 100
        
        # Cap at 10% for safety (half-Kelly is often recommended)
        kelly_percent = min(kelly_percent * 0.5, 10)
        kelly_percent = max(kelly_percent, 1)  # Minimum 1%
        
        return kelly_percent
    
    def adjust_capital(self, new_capital: float):
        """Update capital after P&L"""
        self.capital = new_capital
    
    def get_risk_amount(self) -> float:
        """Get current risk amount"""
        return self.capital * (self.risk_percent / 100)
    
    def get_reward_amount(self) -> float:
        """Get current reward amount"""
        return self.capital * (self.reward_percent / 100)


# Test function
def test_position_sizer():
    """Test position sizer"""
    print("\n" + "="*60)
    print("TESTING POSITION SIZER")
    print("="*60)
    
    sizer = PositionSizer(capital=100000, risk_percent=4)
    
    # Test 1: Position size by risk
    print("\nTest 1: Calculate position by risk")
    entry = 100
    sl = 80
    qty, risk, risk_per_unit = sizer.calculate_position_size(entry, sl, lot_size=50)
    
    print(f"Entry: ₹{entry}, SL: ₹{sl}")
    print(f"Quantity: {qty}")
    print(f"Risk Amount: ₹{risk:,.0f}")
    print(f"Risk Per Unit: ₹{risk_per_unit}")
    
    # Test 2: Position size by cost
    print("\nTest 2: Calculate position by cost")
    option_price = 100
    qty2, risk2, reward2 = sizer.calculate_position_size_by_cost(option_price)
    
    print(f"Option Price: ₹{option_price}")
    print(f"Quantity: {qty2}")
    print(f"Risk: ₹{risk2:,.0f}")
    print(f"Reward: ₹{reward2:,.0f}")
    
    # Test 3: Target calculation
    print("\nTest 3: Calculate target price")
    target = sizer.calculate_target_price(entry, sl, risk_reward_ratio=2.0)
    print(f"Entry: ₹{entry}, SL: ₹{sl}")
    print(f"Target (1:2): ₹{target}")
    
    # Test 4: Kelly Criterion
    print("\nTest 4: Kelly Criterion")
    kelly = sizer.calculate_kelly_criterion(win_rate=0.6, avg_win=8000, avg_loss=4000)
    print(f"Kelly %: {kelly:.2f}%")
    
    print("\n" + "="*60)
    print("POSITION SIZER TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_position_sizer()