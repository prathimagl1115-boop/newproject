"""
Order Manager
=============
Manage order lifecycle: entry, exit, stop loss, target.
"""

import sys
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime
from enum import Enum

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from src.data_fetcher.dhan_client import DhanAPI


class OrderStatus(Enum):
    """Order status enumeration"""
    PENDING = "PENDING"
    PLACED = "PLACED"
    FILLED = "FILLED"
    PARTIAL = "PARTIAL"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class OrderManager:
    """Manage all order operations"""
    
    def __init__(self, dhan_client: DhanAPI = None):
        """
        Initialize order manager
        
        Args:
            dhan_client: DhanAPI instance
        """
        self.dhan = dhan_client or DhanAPI()
        self.active_orders = {}
        self.order_history = []
        
    def place_entry_order(
        self,
        security_id: str,
        option_type: str,
        strike_price: int,
        quantity: int,
        order_type: str = "MARKET",
        limit_price: float = 0
    ) -> Optional[Dict]:
        """
        Place entry order
        
        Args:
            security_id: Security ID from Dhan
            option_type: CALL or PUT
            strike_price: Strike price
            quantity: Quantity to buy
            order_type: MARKET or LIMIT
            limit_price: Limit price (if order_type is LIMIT)
        
        Returns:
            Dict with order details or None
        """
        print(f"\n{'='*60}")
        print(f"PLACING ENTRY ORDER")
        print(f"{'='*60}")
        print(f"Option: {option_type} {strike_price}")
        print(f"Quantity: {quantity}")
        print(f"Order Type: {order_type}")
        
        try:
            order_response = self.dhan.place_order(
                security_id=security_id,
                exchange="NSE_FNO",
                transaction_type="BUY",
                quantity=quantity,
                order_type=order_type,
                price=limit_price,
                product_type="INTRADAY"
            )
            
            if order_response:
                order_id = order_response.get('orderId')
                
                order_info = {
                    'order_id': order_id,
                    'security_id': security_id,
                    'option_type': option_type,
                    'strike_price': strike_price,
                    'quantity': quantity,
                    'order_type': order_type,
                    'transaction_type': 'BUY',
                    'status': OrderStatus.PLACED.value,
                    'placed_at': datetime.now(),
                    'limit_price': limit_price
                }
                
                self.active_orders[order_id] = order_info
                self.order_history.append(order_info)
                
                print(f"✓ Order placed successfully")
                print(f"  Order ID: {order_id}")
                print(f"{'='*60}\n")
                
                return order_info
            else:
                print(f"✗ Order placement failed")
                return None
                
        except Exception as e:
            print(f"✗ Error placing order: {str(e)}")
            return None
    
    def place_exit_order(
        self,
        order_id: str,
        reason: str = "TARGET"
    ) -> Optional[Dict]:
        """
        Place exit order (sell existing position)
        
        Args:
            order_id: Original entry order ID
            reason: Exit reason (TARGET, STOPLOSS, EOD)
        
        Returns:
            Dict with exit order details or None
        """
        if order_id not in self.active_orders:
            print(f"✗ Order {order_id} not found in active orders")
            return None
        
        entry_order = self.active_orders[order_id]
        
        print(f"\n{'='*60}")
        print(f"PLACING EXIT ORDER - {reason}")
        print(f"{'='*60}")
        print(f"Exiting position: {entry_order['option_type']} {entry_order['strike_price']}")
        print(f"Quantity: {entry_order['quantity']}")
        
        try:
            exit_response = self.dhan.place_order(
                security_id=entry_order['security_id'],
                exchange="NSE_FNO",
                transaction_type="SELL",
                quantity=entry_order['quantity'],
                order_type="MARKET",
                product_type="INTRADAY"
            )
            
            if exit_response:
                exit_order_id = exit_response.get('orderId')
                
                exit_info = {
                    'order_id': exit_order_id,
                    'entry_order_id': order_id,
                    'security_id': entry_order['security_id'],
                    'quantity': entry_order['quantity'],
                    'transaction_type': 'SELL',
                    'exit_reason': reason,
                    'status': OrderStatus.PLACED.value,
                    'placed_at': datetime.now()
                }
                
                self.order_history.append(exit_info)
                
                # Remove from active orders
                del self.active_orders[order_id]
                
                print(f"✓ Exit order placed successfully")
                print(f"  Exit Order ID: {exit_order_id}")
                print(f"  Reason: {reason}")
                print(f"{'='*60}\n")
                
                return exit_info
            else:
                print(f"✗ Exit order placement failed")
                return None
                
        except Exception as e:
            print(f"✗ Error placing exit order: {str(e)}")
            return None
    
    def place_stop_loss_order(
        self,
        security_id: str,
        quantity: int,
        trigger_price: float,
        limit_price: float = None
    ) -> Optional[Dict]:
        """
        Place stop loss order
        
        Args:
            security_id: Security ID
            quantity: Quantity to sell
            trigger_price: Trigger price for stop loss
            limit_price: Limit price (optional, for SL-LIMIT)
        
        Returns:
            Dict with SL order details or None
        """
        print(f"\nPlacing Stop Loss Order")
        print(f"Trigger: ₹{trigger_price}")
        
        try:
            sl_response = self.dhan.place_order(
                security_id=security_id,
                exchange="NSE_FNO",
                transaction_type="SELL",
                quantity=quantity,
                order_type="STOP_LOSS" if not limit_price else "STOP_LOSS_LIMIT",
                trigger_price=trigger_price,
                price=limit_price or trigger_price,
                product_type="INTRADAY"
            )
            
            if sl_response:
                sl_order_id = sl_response.get('orderId')
                print(f"✓ Stop Loss order placed: {sl_order_id}")
                return {
                    'order_id': sl_order_id,
                    'trigger_price': trigger_price,
                    'status': OrderStatus.PLACED.value
                }
            
            return None
            
        except Exception as e:
            print(f"✗ Error placing SL order: {str(e)}")
            return None
    
    def check_order_status(self, order_id: str) -> Optional[str]:
        """
        Check status of an order
        
        Args:
            order_id: Order ID to check
        
        Returns:
            Order status string or None
        """
        try:
            orders = self.dhan.get_orders()
            
            if orders:
                for order in orders:
                    if order.get('orderId') == order_id:
                        status = order.get('orderStatus')
                        
                        # Update in active orders
                        if order_id in self.active_orders:
                            self.active_orders[order_id]['status'] = status
                        
                        return status
            
            return None
            
        except Exception as e:
            print(f"Error checking order status: {str(e)}")
            return None
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order
        
        Args:
            order_id: Order ID to cancel
        
        Returns:
            bool: True if cancelled successfully
        """
        try:
            success = self.dhan.cancel_order(order_id)
            
            if success and order_id in self.active_orders:
                self.active_orders[order_id]['status'] = OrderStatus.CANCELLED.value
                del self.active_orders[order_id]
            
            return success
            
        except Exception as e:
            print(f"Error cancelling order: {str(e)}")
            return False
    
    def get_active_orders(self) -> Dict:
        """Get all active orders"""
        return self.active_orders
    
    def get_order_history(self) -> list:
        """Get order history"""
        return self.order_history
    
    def close_all_positions(self):
        """Close all active positions (EOD)"""
        print("\n⚠️  Closing all active positions...")
        
        for order_id in list(self.active_orders.keys()):
            self.place_exit_order(order_id, reason="EOD")
        
        print("✓ All positions closed")


# Test function
def test_order_manager():
    """Test order manager"""
    print("\n" + "="*60)
    print("TESTING ORDER MANAGER")
    print("="*60)
    
    manager = OrderManager()
    
    print("\nNote: This is a dry run (not placing real orders)")
    print("Active orders:", len(manager.get_active_orders()))
    print("Order history:", len(manager.get_order_history()))
    
    print("\n" + "="*60)
    print("ORDER MANAGER TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_order_manager()