
"""
Backtest API Routes
===================
API endpoints for backtest results.
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from database.models import BacktestResult, get_session

router = APIRouter(prefix="/api/backtest", tags=["backtest"])


@router.get("/")
async def get_latest_backtest():
    """Get latest backtest result"""
    session = get_session()
    
    try:
        result = session.query(BacktestResult).order_by(
            BacktestResult.run_date.desc()
        ).first()
        
        if not result:
            raise HTTPException(status_code=404, detail="No backtest results found")
        
        return {
            'backtest_id': result.backtest_id,
            'run_date': str(result.run_date),
            'start_date': result.start_date,
            'end_date': result.end_date,
            'initial_capital': result.initial_capital,
            'final_capital': result.final_capital,
            'total_trades': result.total_trades,
            'winning_trades': result.winning_trades,
            'losing_trades': result.losing_trades,
            'win_rate': result.win_rate,
            'total_pnl': result.total_pnl,
            'total_return_percent': result.total_return_percent,
            'max_drawdown': result.max_drawdown,
            'max_drawdown_percent': result.max_drawdown_percent,
            'sharpe_ratio': result.sharpe_ratio,
            'profit_factor': result.profit_factor,
            'avg_win': result.avg_win,
            'avg_loss': result.avg_loss,
            'best_trade': result.best_trade,
            'worst_trade': result.worst_trade
        }
        
    finally:
        session.close()


@router.get("/all")
async def get_all_backtests():
    """Get all backtest results"""
    session = get_session()
    
    try:
        results = session.query(BacktestResult).order_by(
            BacktestResult.run_date.desc()
        ).all()
        
        return [{
            'backtest_id': r.backtest_id,
            'run_date': str(r.run_date),
            'total_trades': r.total_trades,
            'win_rate': r.win_rate,
            'total_return_percent': r.total_return_percent
        } for r in results]
        
    finally:
        session.close()


@router.get("/{backtest_id}")
async def get_backtest_by_id(backtest_id: str):
    """Get specific backtest by ID"""
    session = get_session()
    
    try:
        result = session.query(BacktestResult).filter_by(
            backtest_id=backtest_id
        ).first()
        
        if not result:
            raise HTTPException(status_code=404, detail="Backtest not found")
        
        return {
            'backtest_id': result.backtest_id,
            'run_date': str(result.run_date),
            'start_date': result.start_date,
            'end_date': result.end_date,
            'initial_capital': result.initial_capital,
            'final_capital': result.final_capital,
            'total_trades': result.total_trades,
            'winning_trades': result.winning_trades,
            'losing_trades': result.losing_trades,
            'win_rate': result.win_rate,
            'total_pnl': result.total_pnl,
            'total_return_percent': result.total_return_percent,
            'max_drawdown': result.max_drawdown,
            'max_drawdown_percent': result.max_drawdown_percent,
            'sharpe_ratio': result.sharpe_ratio,
            'profit_factor': result.profit_factor,
            'avg_win': result.avg_win,
            'avg_loss': result.avg_loss,
            'avg_win_loss_ratio': result.avg_win_loss_ratio,
            'best_trade': result.best_trade,
            'worst_trade': result.worst_trade,
            'notes': result.notes
        }
        
    finally:
        session.close()

