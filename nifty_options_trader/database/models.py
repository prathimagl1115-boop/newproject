"""
Database Models
===============
SQLAlchemy models for storing trades, positions, and system logs.
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from config.settings import DATABASE_URL

Base = declarative_base()

class Trade(Base):
    """Store all trade information"""
    __tablename__ = "trades"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Trade Identification
    trade_id = Column(String(50), unique=True, nullable=False)
    date = Column(DateTime, nullable=False, default=datetime.now)
    
    # Strategy Details
    strategy_name = Column(String(50), default="BreakoutStrategy")
    index_name = Column(String(20), default="NIFTY")
    
    # Range Details
    range_high = Column(Float, nullable=False)
    range_low = Column(Float, nullable=False)
    breakout_price = Column(Float, nullable=False)
    breakout_direction = Column(String(10), nullable=False)  # 'UP' or 'DOWN'
    
    # Option Details
    option_type = Column(String(10), nullable=False)  # 'CALL' or 'PUT'
    strike_price = Column(Float, nullable=False)
    expiry_date = Column(String(20), nullable=False)
    option_symbol = Column(String(50), nullable=False)
    
    # Entry Details
    entry_time = Column(DateTime, nullable=False)
    entry_price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)  # Lot size
    
    # Exit Details
    exit_time = Column(DateTime, nullable=True)
    exit_price = Column(Float, nullable=True)
    exit_reason = Column(String(20), nullable=True)  # 'TARGET', 'STOPLOSS', 'EOD'
    
    # Risk Management
    stop_loss = Column(Float, nullable=False)
    target = Column(Float, nullable=False)
    risk_amount = Column(Float, nullable=False)  # 4% of capital
    reward_amount = Column(Float, nullable=False)  # 8% of capital
    
    # P&L
    gross_pnl = Column(Float, nullable=True)
    commission = Column(Float, nullable=True)
    net_pnl = Column(Float, nullable=True)
    pnl_percent = Column(Float, nullable=True)
    
    # Order Details
    order_id = Column(String(50), nullable=True)
    order_status = Column(String(20), nullable=True)  # 'PENDING', 'FILLED', 'REJECTED'
    
    # Mode
    is_live = Column(Boolean, default=False)
    is_paper = Column(Boolean, default=True)
    
    # Notes
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f"<Trade(id={self.trade_id}, {self.option_type} {self.strike_price}, PnL={self.net_pnl})>"


class Position(Base):
    """Store current open positions"""
    __tablename__ = "positions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trade_id = Column(String(50), unique=True, nullable=False)
    
    option_symbol = Column(String(50), nullable=False)
    option_type = Column(String(10), nullable=False)
    strike_price = Column(Float, nullable=False)
    
    entry_price = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    
    stop_loss = Column(Float, nullable=False)
    target = Column(Float, nullable=False)
    
    unrealized_pnl = Column(Float, nullable=False)
    
    is_open = Column(Boolean, default=True)
    opened_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f"<Position({self.option_symbol}, PnL={self.unrealized_pnl})>"


class SystemLog(Base):
    """Store system logs and events"""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now)
    level = Column(String(10), nullable=False)  # 'INFO', 'WARNING', 'ERROR'
    module = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    details = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<SystemLog({self.level}: {self.message})>"


class BacktestResult(Base):
    """Store backtest results"""
    __tablename__ = "backtest_results"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    backtest_id = Column(String(50), unique=True, nullable=False)
    run_date = Column(DateTime, default=datetime.now)
    
    # Backtest Parameters
    start_date = Column(String(20), nullable=False)
    end_date = Column(String(20), nullable=False)
    initial_capital = Column(Float, nullable=False)
    
    # Results
    total_trades = Column(Integer, nullable=False)
    winning_trades = Column(Integer, nullable=False)
    losing_trades = Column(Integer, nullable=False)
    win_rate = Column(Float, nullable=False)
    
    total_pnl = Column(Float, nullable=False)
    total_return_percent = Column(Float, nullable=False)
    
    max_drawdown = Column(Float, nullable=False)
    max_drawdown_percent = Column(Float, nullable=False)
    
    sharpe_ratio = Column(Float, nullable=True)
    profit_factor = Column(Float, nullable=True)
    
    avg_win = Column(Float, nullable=False)
    avg_loss = Column(Float, nullable=False)
    avg_win_loss_ratio = Column(Float, nullable=False)
    
    best_trade = Column(Float, nullable=False)
    worst_trade = Column(Float, nullable=False)
    
    # Additional metrics
    total_commissions = Column(Float, nullable=False)
    final_capital = Column(Float, nullable=False)
    
    notes = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<BacktestResult(id={self.backtest_id}, trades={self.total_trades}, win_rate={self.win_rate:.2f}%)>"


# Database initialization
def init_database():
    """Initialize database and create all tables"""
    engine = create_engine(DATABASE_URL.replace('sqlite:///', 'sqlite:///'))
    Base.metadata.create_all(engine)
    print(f"Database initialized at: {DATABASE_URL}")
    return engine

def get_session():
    """Get database session"""
    engine = create_engine(DATABASE_URL.replace('sqlite:///', 'sqlite:///'))
    Session = sessionmaker(bind=engine)
    return Session()

if __name__ == "__main__":
    # Initialize database when run directly
    init_database()
    print("All tables created successfully!")