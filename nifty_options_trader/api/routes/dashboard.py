
"""
Dashboard API Routes
====================
API endpoints for dashboard data.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from datetime import date, datetime
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from database.models import Trade, Position, BacktestResult, get_session
from config.settings import CAPITAL

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_dashboard_stats():
    """Get dashboard statistics"""
    session = get_session()
    
    try:
        # Today's trades
        today = date.today()
        today_trades = session.query(Trade).filter(
            Trade.date >= datetime.combine(today, datetime.min.time())
        ).all()
        
        # All trades
        all_trades = session.query(Trade).all()
        
        # Open positions
        open_positions = session.query(Position).filter_by(is_open=True).all()
        
        # Calculate stats
        today_pnl = sum(t.net_pnl for t in today_trades if t.net_pnl)
        total_pnl = sum(t.net_pnl for t in all_trades if t.net_pnl)
        
        total_trades = len(all_trades)
        winning_trades = len([t for t in all_trades if t.net_pnl and t.net_pnl > 0])
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        # Calculate drawdown
        capital = CAPITAL
        peak_capital = capital
        current_capital = capital + total_pnl
        
        for trade in sorted(all_trades, key=lambda x: x.date):
            if trade.net_pnl:
                capital += trade.net_pnl
                if capital > peak_capital:
                    peak_capital = capital
        
        drawdown = current_capital - peak_capital
        drawdown_pct = (drawdown / peak_capital * 100) if peak_capital > 0 else 0
        
        return {
            'capital': CAPITAL,
            'current_capital': current_capital,
            'today_pnl': today_pnl,
            'total_pnl': total_pnl,
            'today_trades': len(today_trades),
            'total_trades': total_trades,
            'win_rate': round(win_rate, 2),
            'open_positions': len(open_positions),
            'max_drawdown': abs(drawdown),
            'max_drawdown_pct': abs(drawdown_pct)
        }
        
    finally:
        session.close()


@router.get("/activity")
async def get_recent_activity():
    """Get recent trading activity"""
    session = get_session()
    
    try:
        recent_trades = session.query(Trade).order_by(
            Trade.date.desc()
        ).limit(10).all()
        
        activity = []
        for trade in recent_trades:
            status = trade.exit_reason if trade.exit_reason else "OPEN"
            pnl = trade.net_pnl if trade.net_pnl else 0
            
            activity.append({
                'time': str(trade.entry_time),
                'action': f"{trade.option_type} {trade.strike_price}",
                'status': status,
                'pnl': pnl
            })
        
        return activity
        
    finally:
        session.close()


@router.get("/performance")
async def get_performance_metrics():
    """Get detailed performance metrics"""
    session = get_session()
    
    try:
        all_trades = session.query(Trade).filter(
            Trade.net_pnl.isnot(None)
        ).all()
        
        if not all_trades:
            return {
                'total_trades': 0,
                'avg_pnl': 0,
                'best_trade': 0,
                'worst_trade': 0,
                'avg_win': 0,
                'avg_loss': 0
            }
        
        winning = [t for t in all_trades if t.net_pnl > 0]
        losing = [t for t in all_trades if t.net_pnl <= 0]
        
        avg_win = sum(t.net_pnl for t in winning) / len(winning) if winning else 0
        avg_loss = sum(t.net_pnl for t in losing) / len(losing) if losing else 0
        
        return {
            'total_trades': len(all_trades),
            'winning_trades': len(winning),
            'losing_trades': len(losing),
            'avg_pnl': sum(t.net_pnl for t in all_trades) / len(all_trades),
            'best_trade': max(t.net_pnl for t in all_trades),
            'worst_trade': min(t.net_pnl for t in all_trades),
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': abs(sum(t.net_pnl for t in winning) / sum(t.net_pnl for t in losing)) if losing and sum(t.net_pnl for t in losing) != 0 else 0
        }
        
    finally:
        session.close()


@router.get("/chart-data")
async def get_chart_data():
    """Get data for equity curve chart"""
    session = get_session()
    
    try:
        trades = session.query(Trade).order_by(Trade.date).all()
        
        capital = CAPITAL
        equity_curve = [{'date': 'Start', 'capital': capital}]
        
        for trade in trades:
            if trade.net_pnl:
                capital += trade.net_pnl
                equity_curve.append({
                    'date': str(trade.date.date()),
                    'capital': capital
                })
        
        return equity_curve
        
    finally:
        session.close()