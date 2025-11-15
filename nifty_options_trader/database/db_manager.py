"""
Database Manager
================
Helper functions for database operations.
"""

from sqlalchemy.orm import Session
from datetime import datetime, date
from typing import List, Optional
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from database.models import Trade, Position, SystemLog, BacktestResult, get_session


class DatabaseManager:
    """Manage database operations"""
    
    def __init__(self):
        self.session = get_session()
    
    def save_trade(self, trade_data: dict) -> Trade:
        """Save trade to database"""
        trade = Trade(**trade_data)
        self.session.add(trade)
        self.session.commit()
        return trade
    
    def update_trade(self, trade_id: str, updates: dict) -> Optional[Trade]:
        """Update existing trade"""
        trade = self.session.query(Trade).filter_by(trade_id=trade_id).first()
        if trade:
            for key, value in updates.items():
                setattr(trade, key, value)
            self.session.commit()
        return trade
    
    def get_today_trades(self) -> List[Trade]:
        """Get all trades from today"""
        today = date.today()
        trades = self.session.query(Trade).filter(
            Trade.date >= datetime.combine(today, datetime.min.time())
        ).all()
        return trades
    
    def get_trades_by_date_range(self, start_date: str, end_date: str) -> List[Trade]:
        """Get trades within date range"""
        trades = self.session.query(Trade).filter(
            Trade.date >= start_date,
            Trade.date <= end_date
        ).all()
        return trades
    
    def get_open_positions(self) -> List[Position]:
        """Get all open positions"""
        positions = self.session.query(Position).filter_by(is_open=True).all()
        return positions
    
    def close_position(self, trade_id: str):
        """Close a position"""
        position = self.session.query(Position).filter_by(trade_id=trade_id).first()
        if position:
            position.is_open = False
            self.session.commit()
    
    def log_event(self, level: str, module: str, message: str, details: str = None):
        """Log system event"""
        log = SystemLog(
            level=level,
            module=module,
            message=message,
            details=details
        )
        self.session.add(log)
        self.session.commit()
    
    def get_latest_backtest(self) -> Optional[BacktestResult]:
        """Get most recent backtest result"""
        result = self.session.query(BacktestResult).order_by(
            BacktestResult.run_date.desc()
        ).first()
        return result
    
    def calculate_total_pnl(self) -> float:
        """Calculate total P&L across all trades"""
        trades = self.session.query(Trade).all()
        total = sum(t.net_pnl for t in trades if t.net_pnl is not None)
        return total
    
    def get_win_rate(self) -> float:
        """Calculate overall win rate"""
        trades = self.session.query(Trade).filter(Trade.net_pnl.isnot(None)).all()
        if not trades:
            return 0.0
        
        winning = sum(1 for t in trades if t.net_pnl > 0)
        return (winning / len(trades)) * 100
    
    def close(self):
        """Close database session"""
        self.session.close()