"""
Live Trading System
===================
Real money trading using Dhan live API.

⚠️  WARNING: This will place REAL ORDERS with REAL MONEY!
Only use after successful paper trading.
"""

import time
from datetime import datetime, time as dt_time
import schedule
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from src.data_fetcher.dhan_client import DhanAPI
from src.strategy.breakout_strategy import BreakoutStrategy
from database.models import Trade, Position, get_session
from config.settings import (
    CAPITAL, STRATEGY_START_TIME, RANGE_CANDLE_END, 
    NIFTY_SECURITY_ID, TIMEZONE, IS_LIVE
)
import pandas as pd
import uuid


class LiveTrader:
    """Live trading system - REAL MONEY"""
    
    def __init__(self):
        if not IS_LIVE:
            raise ValueError("Set MODE=live in .env file to use live trading!")
        
        self.dhan = DhanAPI()
        self.strategy = BreakoutStrategy(CAPITAL)
        self.session = get_session()
        self.is_trading_day = False
        self.today_candles = []
        self.trade_taken = False
        self.current_position = None
        self.order_id = None
        
    def start(self):
        """Start live trading system"""
        
        print("\n" + "="*70)
        print("⚠️  LIVE TRADING SYSTEM STARTED - REAL MONEY MODE ⚠️")
        print("="*70)
        print(f"Capital: ₹{CAPITAL:,.0f}")
        print(f"Risk per trade: 4% = ₹{CAPITAL * 0.04:,.0f}")
        print(f"Strategy: Opening Range Breakout (9:15-9:45)")
        print("="*70)
        
        # Get user confirmation
        confirmation = input("\n⚠️  This will place REAL orders. Type 'CONFIRM' to proceed: ")
        if confirmation != "CONFIRM":
            print("❌ Trading cancelled by user")
            return
        
        # Authenticate
        if not self.dhan.authenticate():
            print("❌ Authentication failed. Exiting...")
            return
        
        # Check funds
        funds = self.dhan.get_fund_limits()
        if funds:
            available = funds.get('availableBalance', 0)
            print(f"\n✓ Available Balance: ₹{available:,.2f}")
            if available < CAPITAL * 0.1:
                print("⚠️  WARNING: Low balance!")
        
        # Schedule tasks
        schedule.every().day.at("09:14").do(self.prepare_for_trading)
        schedule.every(1).minutes.do(self.check_market)
        schedule.every().day.at("15:31").do(self.end_of_day)
        
        print("\n✓ Live trading system is running...")
        print("  Press Ctrl+C to stop\n")
        
        # Main loop
        while True:
            schedule.run_pending()
            time.sleep(30)
    
    def prepare_for_trading(self):
        """Prepare for trading day"""
        self.is_trading_day = True
        self.today_candles = []
        self.trade_taken = False
        self.strategy.reset_daily()
        
        print(f"\n🔔 [{datetime.now().strftime('%H:%M:%S')}] Live trading day started")
    
    def check_market(self):
        """Check market and execute strategy"""
        
        if not self.is_trading_day:
            return
        
        now = datetime.now(TIMEZONE).time()
        
        if now < STRATEGY_START_TIME or now > dt_time(15, 30):
            return
        
        try:
            # Fetch current Nifty price
            ltp = self.dhan.get_ltp(NIFTY_SECURITY_ID, "NSE_EQ")
            
            if ltp is None:
                return
            
            self.today_candles.append({
                'timestamp': datetime.now(),
                'price': ltp,
                'time': now
            })
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Nifty: {ltp:.2f}")
            
            # Check for entry after 9:45
            if now >= RANGE_CANDLE_END and not self.trade_taken:
                self.check_for_entry(ltp, now)
            
            # Monitor position
            if self.current_position:
                self.monitor_position()
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")
    
    def check_for_entry(self, current_price: float, current_time: dt_time):
        """Check for entry signal and place REAL order"""
        
        if len(self.today_candles) < 6:
            return
        
        df = pd.DataFrame(self.today_candles)
        df['open'] = df['price']
        df['high'] = df['price']
        df['low'] = df['price']
        df['close'] = df['price']
        
        signal = self.strategy.get_entry_signal(
            df, current_price, datetime.now(), current_price
        )
        
        if signal:
            self.place_live_order(signal)
    
    def place_live_order(self, signal: dict):
        """Place REAL order via Dhan API"""
        
        print(f"\n{'='*70}")
        print(f"🚀 PLACING LIVE ORDER - REAL MONEY!")
        print(f"{'='*70}")
        
        # Get option security ID (you'll need to fetch this from Dhan)
        # For now, this is a placeholder
        option_security_id = "option_security_id_here"
        
        # Fetch current option price
        option_quote = self.dhan.get_quote(option_security_id)
        if not option_quote:
            print("❌ Could not fetch option price")
            return
        
        option_price = option_quote.get('last_price', 100)
        
        # Calculate position size
        quantity, risk, reward = self.strategy.calculate_position_size(option_price)
        
        # Calculate targets
        sl, target = self.strategy.calculate_targets(option_price, risk, reward, quantity)
        
        print(f"\n⚠️  ABOUT TO PLACE ORDER:")
        print(f"  Option: {signal['option_type']} {signal['strike_price']}")
        print(f"  Quantity: {quantity}")
        print(f"  Entry: ₹{option_price}")
        print(f"  Stop Loss: ₹{sl:.2f}")
        print(f"  Target: ₹{target:.2f}")
        
        # Final confirmation
        confirm = input("\nType 'BUY' to execute order: ")
        if confirm != "BUY":
            print("❌ Order cancelled")
            return
        
        # Place order via Dhan API
        order_response = self.dhan.place_order(
            security_id=option_security_id,
            exchange="NSE_FNO",
            transaction_type="BUY",
            quantity=quantity,
            order_type="MARKET"
        )
        
        if not order_response:
            print("❌ Order placement failed!")
            return
        
        self.order_id = order_response.get('orderId')
        
        # Create trade record
        trade = Trade(
            trade_id=str(uuid.uuid4()),
            date=datetime.now(),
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
            stop_loss=sl,
            target=target,
            risk_amount=risk,
            reward_amount=reward,
            order_id=self.order_id,
            is_live=True,
            is_paper=False,
            order_status="PENDING"
        )
        
        self.session.add(trade)
        self.session.commit()
        
        self.current_position = trade
        self.trade_taken = True
        
        print(f"\n✓ LIVE ORDER PLACED!")
        print(f"  Order ID: {self.order_id}")
        print(f"{'='*70}\n")
    
    def monitor_position(self):
        """Monitor live position and exit at SL/Target"""
        
        if not self.current_position or not self.order_id:
            return
        
        # Check order status
        orders = self.dhan.get_orders()
        if orders:
            current_order = next((o for o in orders if o['orderId'] == self.order_id), None)
            if current_order and current_order['orderStatus'] == 'TRADED':
                self.current_position.order_status = 'FILLED'
                self.session.commit()
        
        # Get current position from Dhan
        positions = self.dhan.get_positions()
        if not positions:
            return
        
        position = positions[0]  # Assuming single position
        current_price = position.get('lastPrice', 0)
        
        # Check SL
        if current_price <= self.current_position.stop_loss:
            print(f"\n⚠️  STOP LOSS HIT!")
            self.exit_live_position("STOPLOSS")
        
        # Check Target
        elif current_price >= self.current_position.target:
            print(f"\n✓ TARGET HIT!")
            self.exit_live_position("TARGET")
    
    def exit_live_position(self, reason: str):
        """Exit live position - Place SELL order"""
        
        print(f"\n{'='*70}")
        print(f"🏁 EXITING LIVE POSITION - {reason}")
        print(f"{'='*70}")
        
        # Place exit order
        exit_order = self.dhan.place_order(
            security_id="option_security_id_here",
            exchange="NSE_FNO",
            transaction_type="SELL",
            quantity=self.current_position.quantity,
            order_type="MARKET"
        )
        
        if exit_order:
            print(f"✓ Exit order placed: {exit_order.get('orderId')}")
            
            # Update trade record
            self.current_position.exit_time = datetime.now()
            self.current_position.exit_reason = reason
            
            # P&L will be updated after exit order fills
            
            self.session.commit()
            self.current_position = None
            
            print(f"{'='*70}\n")
    
    def end_of_day(self):
        """End of day - Close all positions"""
        
        if self.current_position:
            print("\n⚠️  Closing position at EOD")
            self.exit_live_position("EOD")
        
        self.is_trading_day = False
        print(f"\n✓ Live trading day ended\n")


def main():
    """Main function for live trading"""
    
    print("\n" + "="*70)
    print("⚠️  LIVE TRADING - REAL MONEY WARNING ⚠️")
    print("="*70)
    print("This system will place REAL orders with REAL money.")
    print("Ensure you have:")
    print("  1. Tested thoroughly in paper trading")
    print("  2. Sufficient funds in your account")
    print("  3. Understood all risks involved")
    print("="*70)
    
    final_confirm = input("\nType 'START LIVE TRADING' to continue: ")
    if final_confirm != "START LIVE TRADING":
        print("❌ Cancelled")
        return
    
    trader = LiveTrader()
    
    try:
        trader.start()
    except KeyboardInterrupt:
        print("\n\n⚠️  Live trading stopped by user")
        print("="*70 + "\n")


if __name__ == "__main__":
    main()