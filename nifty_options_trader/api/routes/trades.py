"""
Trades API Routes
=================
API endpoints for trade operations.
"""

from fastapi import APIRouter, HTTPException
from typing import List
from datetime import date, datetime
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from database.models import Trade, get_session
from pydantic import BaseModel

router = APIRouter(prefix="/api/trades", tags=["trades"])


class TradeResponse(BaseModel):
    """Trade response model"""
    trade_id: str
    date: str
    option_type: str
    strike_price: float
    entry_price: float
    exit_price: float = None
    entry_time: str
    exit_time: str = None
    quantity: int
    net_pnl: float = None
    exit_reason: str = None
    breakout_direction: str
    is_live: bool


@router.get("/", response_model=List[TradeResponse])
async def get_all_trades(limit: int = 100):
    """Get all trades with limit"""
    session = get_session()
    
    try:
        trades = session.query(Trade).order_by(
            Trade.date.desc()
        ).limit(limit).all()
        
        return [trade_to_response(t) for t in trades]
        
    finally:
        session.close()


@router.get("/today", response_model=List[TradeResponse])
async def get_today_trades():
    """Get today's trades"""
    session = get_session()
    
    try:
        today = date.today()
        trades = session.query(Trade).filter(
            Trade.date >= datetime.combine(today, datetime.min.time())
        ).all()
        
        return [trade_to_response(t) for t in trades]
        
    finally:
        session.close()


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade(trade_id: str):
    """Get specific trade by ID"""
    session = get_session()
    
    try:
        trade = session.query(Trade).filter_by(trade_id=trade_id).first()
        
        if not trade:
            raise HTTPException(status_code=404, detail="Trade not found")
        
        return trade_to_response(trade)
        
    finally:
        session.close()


@router.get("/date/{trade_date}")
async def get_trades_by_date(trade_date: str):
    """Get trades for specific date (YYYY-MM-DD)"""
    session = get_session()
    
    try:
        target_date = datetime.strptime(trade_date, '%Y-%m-%d').date()
        trades = session.query(Trade).filter(
            Trade.date >= datetime.combine(target_date, datetime.min.time()),
            Trade.date < datetime.combine(target_date, datetime.max.time())
        ).all()
        
        return [trade_to_response(t) for t in trades]
        
    finally:
        session.close()


@router.get("/stats/summary")
async def get_trade_stats():
    """Get overall trading statistics"""
    session = get_session()
    
    try:
        all_trades = session.query(Trade).all()
        
        if not all_trades:
            return {
                'total_trades': 0,
                'total_pnl': 0,
                'win_rate': 0,
                'avg_pnl': 0
            }
        
        total_trades = len(all_trades)
        winning_trades = len([t for t in all_trades if t.net_pnl and t.net_pnl > 0])
        
        total_pnl = sum(t.net_pnl for t in all_trades if t.net_pnl)
        avg_pnl = total_pnl / total_trades if total_trades > 0 else 0
        
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': total_trades - winning_trades,
            'win_rate': round(win_rate, 2),
            'total_pnl': round(total_pnl, 2),
            'avg_pnl': round(avg_pnl, 2)
        }
        
    finally:
        session.close()


def trade_to_response(trade: Trade) -> dict:
    """Convert Trade model to response dict"""
    return {
        'trade_id': trade.trade_id,
        'date': str(trade.date),
        'option_type': trade.option_type,
        'strike_price': trade.strike_price,
        'entry_price': trade.entry_price,
        'exit_price': trade.exit_price,
        'entry_time': str(trade.entry_time),
        'exit_time': str(trade.exit_time) if trade.exit_time else None,
        'quantity': trade.quantity,
        'net_pnl': trade.net_pnl,
        'exit_reason': trade.exit_reason,
        'breakout_direction': trade.breakout_direction,
        'is_live': trade.is_live
    }
