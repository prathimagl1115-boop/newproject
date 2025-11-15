"""
Paper Trading System
====================
Real-time paper trading using Dhan sandbox API.

Flow:
1. Connect to Dhan sandbox at market open
2. Monitor Nifty from 9:15 AM
3. Identify range at 9:45 AM
4. Check for breakout and generate signal
5. Simulate order placement
6. Track P&L in database
7. Exit at target/SL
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
    CAPITAL, STRATEGY_START_TIME, RANGE_CANDLE_END, NIFTY_SECURITY_ID,
    TIMEZONE
)
import pandas as pd
import uuid


class PaperTrader:
    """Paper trading system"""
    
    def __init__(self):
        self.dhan = DhanAPI()
        self.strategy = BreakoutStrategy(CAPITAL)
        self.session = get_session()
        self.is_trading_day = False
        self.today_candles = []
        self.trade_taken = False
        self.current_position = None
        
    def start(self):
        """Start paper trading system"""
        
        print("\n" + "="*70)
        print("PAPER TRADING SYSTEM STARTED")
        print("="*70)
        print(f"Mode: PAPER TRADING (Sandbox)")
        print(f"Capital: ₹{CAPITAL:,.0f}")
        print(f"Strategy: Opening Range Breakout (9:15-9:45)")
        print("="*70 + "\n")
        
        # Authenticate
        if not self.dhan.authenticate():
            print("❌ Authentication failed. Exiting...")
            return
        
        # Schedule tasks
        schedule.every().day.at("09:14").do(self.prepare_for_trading)
        schedule.every(1).minutes.do(self.check_market)
        schedule.every().day.at("15:31").do(self.end_of_day)
        
        print("✓ Scheduler initialized")
        print("  - Market monitoring every 1 minute")
        print("  - Strategy active: 9:15 AM - 3:30 PM\n")
        
        # Main loop
        while True:
            schedule.run_pending()
            time.sleep(30)  # Check every 30 seconds
    
    def prepare_for_trading(self):
        """Prepare for trading day"""
        self.is_trading_day = True
        self.today_candles = []
        self.trade_taken = False
        self.strategy.reset_daily()
        
        print(f"\n🔔 [{datetime.now().strftime('%H:%M:%S')}] Preparing for trading day...")
    
    def check_market(self):
        """Check market and execute strategy"""
        
        if not self.is_trading_day:
            return
        
        now = datetime.now(TIMEZONE).time()
        
        # Only trade during market hours
        if now < STRATEGY_START_TIME or now > dt_time(15, 30):
            return
        
        try:
            # Fetch current Nifty price
            ltp = self.dhan.get_ltp(NIFTY_SECURITY_ID, "NSE_EQ")
            
            if ltp is None:
                print(f"⚠️  [{datetime.now().strftime('%H:%M:%S')}] Could not fetch Nifty price")
                return
            
            # Store candle data
            self.today_candles.append({
                'timestamp': datetime.now(),
                'price': ltp,
                'time': now
            })
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Nifty: {ltp:.2f}")
            
            # After 9:45, check for breakout
            if now >= RANGE_CANDLE_END and not self.trade_taken:
                self.check_for_entry(ltp, now)
            
            # Monitor position
            if self.current_position:
                self.monitor_position(ltp)
                
        except Exception as e:
            print(f"❌ Error in market check: {str(e)}")
    
    def check_for_entry(self, current_price: float, current_time: dt_time):
        """Check for entry signal"""
        
        # Create DataFrame from today's candles
        if len(self.today_candles) < 6:  # Need at least 30 min data
            return
        
        df = pd.DataFrame(self.today_candles)
        df['open'] = df['price']
        df['high'] = df['price']
        df['low'] = df['price']
        df['close'] = df['price']
        
        # Get signal
        signal = self.strategy.get_entry_signal(
            df, current_price, datetime.now(), current_price
        )
        
        if signal:
            self.execute_paper_trade(signal)
    
    def execute_paper_trade(self, signal: dict):
        """Execute paper trade"""
        
        print(f"\n{'='*70}")
        print(f"🚀 EXECUTING PAPER TRADE")
        print(f"{'='*70}")
        
        # Simulate option price
        option_price = 100  # Simplified
        
        # Calculate position size
        quantity, risk, reward = self.strategy.calculate_position_size(option_price)
        
        # Calculate targets
        sl, target = self.strategy.calculate_targets(option_price, risk, reward, quantity)
        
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
            is_live=False,
            is_paper=True,
            order_status="FILLED"
        )
        
        self.session.add(trade)
        self.session.commit()
        
        self.current_position = trade
        self.trade_taken = True
        
        print(f"✓ Paper trade executed successfully")
        print(f"  Trade ID: {trade.trade_id}")
        print(f"  Entry: ₹{option_price}")
        print(f"  SL: ₹{sl:.2f}")
        print(f"  Target: ₹{target:.2f}")
        print(f"{'='*70}\n")
    
    def monitor_position(self, current_nifty_price: float):
        """Monitor open position"""
        
        if not self.current_position:
            return
        
        # Simulate option price based on Nifty movement
        # Simplified calculation
        entry_spot = self.current_position.breakout_price
        spot_change_pct = ((current_nifty_price - entry_spot) / entry_spot) * 100
        
        if self.current_position.option_type == 'CALL':
            current_option_price = self.current_position.entry_price * (1 + spot_change_pct * 0.005)
        else:
            current_option_price = self.current_position.entry_price * (1 - spot_change_pct * 0.005)
        
        current_option_price = max(current_option_price, 0.05)
        
        # Check SL
        if current_option_price <= self.current_position.stop_loss:
            self.exit_position(current_option_price, "STOPLOSS")
        
        # Check Target
        elif current_option_price >= self.current_position.target:
            self.exit_position(current_option_price, "TARGET")
    
    def exit_position(self, exit_price: float, reason: str):
        """Exit position"""
        
        print(f"\n{'='*70}")
        print(f"🏁 EXITING POSITION - {reason}")
        print(f"{'='*70}")
        
        trade = self.current_position
        trade.exit_time = datetime.now()
        trade.exit_price = exit_price
        trade.exit_reason = reason
        
        # Calculate P&L
        pnl = (exit_price - trade.entry_price) * trade.quantity
        trade.gross_pnl = pnl
        trade.commission = pnl * 0.0005  # 0.05% commission
        trade.net_pnl = pnl - trade.commission
        trade.pnl_percent = (pnl / (trade.entry_price * trade.quantity)) * 100
        
        self.session.commit()
        
        print(f"✓ Position closed")
        print(f"  Entry: ₹{trade.entry_price:.2f}")
        print(f"  Exit: ₹{exit_price:.2f}")
        print(f"  P&L: ₹{trade.net_pnl:,.2f} ({trade.pnl_percent:.2f}%)")
        print(f"  Reason: {reason}")
        print(f"{'='*70}\n")
        
        self.current_position = None
    
    def end_of_day(self):
        """End of day cleanup"""
        
        # Close any open positions
        if self.current_position:
            print("\n⚠️  Closing position at EOD")
            self.exit_position(self.current_position.entry_price, "EOD")
        
        self.is_trading_day = False
        print(f"\n✓ Trading day ended at {datetime.now().strftime('%H:%M:%S')}\n")


def main():
    """Main function to start paper trading"""
    trader = PaperTrader()
    
    try:
        trader.start()
    except KeyboardInterrupt:
        print("\n\n⚠️  Paper trading stopped by user")
        print("="*70 + "\n")


if __name__ == "__main__":
    main()