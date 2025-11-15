import sys
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime
import time

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from src.data_fetcher.dhan_client import DhanAPI
from src.strategy.order_manager import OrderManager
from database.models import Trade, get_session
import uuid


class TradeExecutor:
    """Execute trades with comprehensive error handling"""
    
    def __init__(self, dhan_client: DhanAPI = None):
        """
        Initialize trade executor
        
        Args:
            dhan_client: DhanAPI instance (optional)
        """
        self.dhan = dhan_client or DhanAPI()
        self.order_manager = OrderManager(self.dhan)
        self.session = get_session()
        
    def execute_entry(
        self,
        signal: Dict,
        option_security_id: str,
        option_price: float,
        quantity: int,
        stop_loss: float,
        target: float,
        risk_amount: float,
        reward_amount: float
    ) -> Optional[Trade]:
        """
        Execute entry order
        
        Args:
            signal: Trading signal dictionary
            option_security_id: Security ID for the option
            option_price: Current option price
            quantity: Quantity to buy
            stop_loss: Stop loss price
            target: Target price
            risk_amount: Risk amount in rupees
            reward_amount: Reward amount in rupees
        
        Returns:
            Trade object if successful, None otherwise
        """
        print(f"\n{'='*70}")
        print(f"EXECUTING ENTRY ORDER")
        print(f"{'='*70}")
        print(f"Signal: {signal['breakout_direction']} breakout")
        print(f"Option: {signal['option_type']} {signal['strike_price']}")
        print(f"Quantity: {quantity}")
        print(f"Price: ₹{option_price}")
        print(f"Stop Loss: ₹{stop_loss}")
        print(f"Target: ₹{target}")
        
        try:
            # Place order via Dhan API
            order_info = self.order_manager.place_entry_order(
                security_id=option_security_id,
                option_type=signal['option_type'],
                strike_price=signal['strike_price'],
                quantity=quantity,
                order_type="MARKET"
            )
            
            if not order_info:
                print("✗ Failed to place entry order")
                return None
            
            # Create trade record
            trade = Trade(
                trade_id=str(uuid.uuid4()),
                date=datetime.now(),
                strategy_name="BreakoutStrategy",
                range_high=signal['range_high'],
                range_low=signal['range_low'],
                breakout_price=signal['breakout_price'],
                breakout_direction=signal['breakout_direction'],
                option_type=signal['option_type'],
                strike_price=signal['strike_price'],
                expiry_date="Weekly",
                option_symbol=f"NIFTY{signal['strike_price']}{signal['option_type']}",
                entry_time=datetime.now(),
                entry_price=option_price,
                quantity=quantity,
                stop_loss=stop_loss,
                target=target,
                risk_amount=risk_amount,
                reward_amount=reward_amount,
                order_id=order_info['order_id'],
                order_status="PLACED",
                is_live=True,
                is_paper=False
            )
            
            # Save to database
            self.session.add(trade)
            self.session.commit()
            
            print(f"\n✓ ENTRY EXECUTED SUCCESSFULLY")
            print(f"  Trade ID: {trade.trade_id}")
            print(f"  Order ID: {order_info['order_id']}")
            print(f"{'='*70}\n")
            
            return trade
            
        except Exception as e:
            print(f"\n✗ ERROR EXECUTING ENTRY: {str(e)}")
            self.session.rollback()
            return None
    
    def execute_exit(
        self,
        trade: Trade,
        exit_price: float,
        exit_reason: str
    ) -> bool:
        """
        Execute exit order
        
        Args:
            trade: Trade object to exit
            exit_price: Current exit price
            exit_reason: Reason for exit (TARGET, STOPLOSS, EOD)
        
        Returns:
            bool: True if successful
        """
        print(f"\n{'='*70}")
        print(f"EXECUTING EXIT ORDER - {exit_reason}")
        print(f"{'='*70}")
        print(f"Trade ID: {trade.trade_id}")
        print(f"Exit Price: ₹{exit_price}")
        
        try:
            # Place exit order
            exit_info = self.order_manager.place_exit_order(
                order_id=trade.order_id,
                reason=exit_reason
            )
            
            if not exit_info:
                print("✗ Failed to place exit order")
                return False
            
            # Update trade record
            trade.exit_time = datetime.now()
            trade.exit_price = exit_price
            trade.exit_reason = exit_reason
            
            # Calculate P&L
            pnl = (exit_price - trade.entry_price) * trade.quantity
            trade.gross_pnl = pnl
            trade.commission = abs(pnl) * 0.0005  # 0.05% commission
            trade.net_pnl = pnl - trade.commission
            trade.pnl_percent = (pnl / (trade.entry_price * trade.quantity)) * 100
            
            self.session.commit()
            
            print(f"\n✓ EXIT EXECUTED SUCCESSFULLY")
            print(f"  Exit Order ID: {exit_info['order_id']}")
            print(f"  P&L: ₹{trade.net_pnl:,.2f}")
            print(f"  Return: {trade.pnl_percent:.2f}%")
            print(f"{'='*70}\n")
            
            return True
            
        except Exception as e:
            print(f"\n✗ ERROR EXECUTING EXIT: {str(e)}")
            self.session.rollback()
            return False
    
    def monitor_and_execute_exit(
        self,
        trade: Trade,
        current_option_price: float
    ) -> Optional[str]:
        """
        Monitor position and execute exit if SL/Target hit
        
        Args:
            trade: Active trade to monitor
            current_option_price: Current option price
        
        Returns:
            str: Exit reason if executed, None if still open
        """
        # Check stop loss
        if current_option_price <= trade.stop_loss:
            print(f"\n⚠️  STOP LOSS HIT!")
            print(f"  Current Price: ₹{current_option_price}")
            print(f"  Stop Loss: ₹{trade.stop_loss}")
            
            success = self.execute_exit(trade, current_option_price, "STOPLOSS")
            return "STOPLOSS" if success else None
        
        # Check target
        elif current_option_price >= trade.target:
            print(f"\n✓ TARGET HIT!")
            print(f"  Current Price: ₹{current_option_price}")
            print(f"  Target: ₹{trade.target}")
            
            success = self.execute_exit(trade, current_option_price, "TARGET")
            return "TARGET" if success else None
        
        return None
    
    def close_eod(self, trade: Trade, current_price: float) -> bool:
        """
        Close position at end of day
        
        Args:
            trade: Trade to close
            current_price: Current market price
        
        Returns:
            bool: True if successful
        """
        print(f"\n⚠️  CLOSING POSITION AT EOD")
        return self.execute_exit(trade, current_price, "EOD")
    
    def verify_order_status(self, order_id: str, max_retries: int = 5) -> Optional[str]:
        """
        Verify order status with retries
        
        Args:
            order_id: Order ID to check
            max_retries: Maximum number of retries
        
        Returns:
            str: Order status or None
        """
        for attempt in range(max_retries):
            status = self.order_manager.check_order_status(order_id)
            
            if status:
                return status
            
            print(f"Retry {attempt + 1}/{max_retries}...")
            time.sleep(2)
        
        return None
    
    def emergency_close_all(self):
        """Emergency function to close all open positions"""
        print("\n" + "="*70)
        print("⚠️  EMERGENCY: CLOSING ALL POSITIONS")
        print("="*70)
        
        # Get all open trades
        open_trades = self.session.query(Trade).filter(
            Trade.exit_time.is_(None),
            Trade.is_live == True
        ).all()
        
        for trade in open_trades:
            print(f"\nClosing trade: {trade.trade_id}")
            # Use current entry price as emergency exit (conservative)
            self.execute_exit(trade, trade.entry_price, "EMERGENCY")
        
        print("\n✓ All positions closed")
        print("="*70)
    
    def get_position_pnl(self, trade: Trade, current_price: float) -> Dict:
        """
        Calculate current P&L for open position
        
        Args:
            trade: Trade object
            current_price: Current market price
        
        Returns:
            Dict with P&L details
        """
        unrealized_pnl = (current_price - trade.entry_price) * trade.quantity
        unrealized_pct = (unrealized_pnl / (trade.entry_price * trade.quantity)) * 100
        
        distance_to_sl = ((current_price - trade.stop_loss) / current_price) * 100
        distance_to_target = ((trade.target - current_price) / current_price) * 100
        
        return {
            'current_price': current_price,
            'entry_price': trade.entry_price,
            'unrealized_pnl': unrealized_pnl,
            'unrealized_pct': unrealized_pct,
            
            }
