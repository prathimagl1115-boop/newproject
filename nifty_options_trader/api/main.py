"""
FastAPI Dashboard
=================
Web-based dashboard to monitor trades, P&L, and system status.

Endpoints:
- GET / : Dashboard homepage
- GET /api/trades : Get all trades
- GET /api/trades/today : Get today's trades
- GET /api/backtest : Get backtest results
- GET /api/positions : Get current positions
- POST /api/strategy/reset : Reset strategy for new day
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from datetime import datetime, date
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from database.models import Trade, Position, BacktestResult, get_session
from config.settings import CAPITAL, RISK_PERCENT, REWARD_PERCENT

app = FastAPI(title="Nifty Options Trading Dashboard")

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    """Main dashboard page"""
    
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Nifty Options Trading Dashboard</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
                background: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            h1 {
                color: #333;
                border-bottom: 3px solid #4CAF50;
                padding-bottom: 10px;
            }
            .stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin: 20px 0;
            }
            .stat-card {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }
            .stat-card h3 {
                margin: 0;
                font-size: 14px;
                opacity: 0.9;
            }
            .stat-card p {
                margin: 10px 0 0 0;
                font-size: 24px;
                font-weight: bold;
            }
            .profit { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
            .loss { background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%); }
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
            }
            th, td {
                padding: 12px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }
            th {
                background-color: #4CAF50;
                color: white;
            }
            tr:hover {
                background-color: #f5f5f5;
            }
            .button {
                background-color: #4CAF50;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
                margin: 5px;
            }
            .button:hover {
                background-color: #45a049;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🚀 Nifty Options Trading Dashboard</h1>
            
            <div class="stats">
                <div class="stat-card">
                    <h3>Capital</h3>
                    <p id="capital">₹0</p>
                </div>
                <div class="stat-card profit">
                    <h3>Today's P&L</h3>
                    <p id="today-pnl">₹0</p>
                </div>
                <div class="stat-card">
                    <h3>Total Trades</h3>
                    <p id="total-trades">0</p>
                </div>
                <div class="stat-card">
                    <h3>Win Rate</h3>
                    <p id="win-rate">0%</p>
                </div>
            </div>
            
            <h2>Today's Trades</h2>
            <table id="trades-table">
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Option</th>
                        <th>Entry</th>
                        <th>Exit</th>
                        <th>P&L</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody id="trades-body">
                    <tr><td colspan="6">Loading...</td></tr>
                </tbody>
            </table>
            
            <div>
                <button class="button" onclick="refreshData()">Refresh</button>
                <button class="button" onclick="viewBacktest()">View Backtest</button>
            </div>
        </div>
        
        <script>
            async function loadData() {
                try {
                    const response = await fetch('/api/trades/today');
                    const trades = await response.json();
                    
                    // Update stats
                    document.getElementById('capital').textContent = '₹100,000';
                    document.getElementById('total-trades').textContent = trades.length;
                    
                    let totalPnL = 0;
                    let wins = 0;
                    
                    // Update trades table
                    const tbody = document.getElementById('trades-body');
                    tbody.innerHTML = '';
                    
                    if (trades.length === 0) {
                        tbody.innerHTML = '<tr><td colspan="6">No trades today</td></tr>';
                    } else {
                        trades.forEach(trade => {
                            const pnl = trade.net_pnl || 0;
                            totalPnL += pnl;
                            if (pnl > 0) wins++;
                            
                            const row = `
                                <tr>
                                    <td>${new Date(trade.entry_time).toLocaleTimeString()}</td>
                                    <td>${trade.option_type} ${trade.strike_price}</td>
                                    <td>₹${trade.entry_price}</td>
                                    <td>₹${trade.exit_price || '-'}</td>
                                    <td style="color: ${pnl >= 0 ? 'green' : 'red'}">₹${pnl.toFixed(2)}</td>
                                    <td>${trade.exit_reason || 'OPEN'}</td>
                                </tr>
                            `;
                            tbody.innerHTML += row;
                        });
                    }
                    
                    document.getElementById('today-pnl').textContent = `₹${totalPnL.toFixed(2)}`;
                    const winRate = trades.length > 0 ? (wins / trades.length * 100).toFixed(1) : 0;
                    document.getElementById('win-rate').textContent = `${winRate}%`;
                    
                } catch (error) {
                    console.error('Error loading data:', error);
                }
            }
            
            function refreshData() {
                loadData();
            }
            
            function viewBacktest() {
                window.location.href = '/api/backtest';
            }
            
            // Load data on page load
            loadData();
            
            // Auto-refresh every 30 seconds
            setInterval(loadData, 30000);
        </script>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)


@app.get("/api/trades")
async def get_all_trades():
    """Get all trades from database"""
    session = get_session()
    trades = session.query(Trade).order_by(Trade.date.desc()).limit(100).all()
    session.close()
    
    return JSONResponse([{
        'trade_id': t.trade_id,
        'date': str(t.date),
        'option_type': t.option_type,
        'strike_price': t.strike_price,
        'entry_price': t.entry_price,
        'exit_price': t.exit_price,
        'entry_time': str(t.entry_time),
        'exit_time': str(t.exit_time) if t.exit_time else None,
        'net_pnl': t.net_pnl,
        'exit_reason': t.exit_reason,
        'is_live': t.is_live
    } for t in trades])


@app.get("/api/trades/today")
async def get_today_trades():
    """Get today's trades"""
    session = get_session()
    today = date.today()
    trades = session.query(Trade).filter(
        Trade.date >= datetime.combine(today, datetime.min.time())
    ).all()
    session.close()
    
    return JSONResponse([{
        'trade_id': t.trade_id,
        'option_type': t.option_type,
        'strike_price': t.strike_price,
        'entry_price': t.entry_price,
        'exit_price': t.exit_price,
        'entry_time': str(t.entry_time),
        'exit_time': str(t.exit_time) if t.exit_time else None,
        'net_pnl': t.net_pnl,
        'exit_reason': t.exit_reason
    } for t in trades])


@app.get("/api/backtest")
async def get_backtest_results():
    """Get latest backtest results"""
    session = get_session()
    result = session.query(BacktestResult).order_by(BacktestResult.run_date.desc()).first()
    session.close()
    
    if not result:
        raise HTTPException(status_code=404, detail="No backtest results found")
    
    return JSONResponse({
        'backtest_id': result.backtest_id,
        'run_date': str(result.run_date),
        'start_date': result.start_date,
        'end_date': result.end_date,
        'total_trades': result.total_trades,
        'winning_trades': result.winning_trades,
        'losing_trades': result.losing_trades,
        'win_rate': result.win_rate,
        'total_pnl': result.total_pnl,
        'total_return_percent': result.total_return_percent,
        'max_drawdown_percent': result.max_drawdown_percent,
        'avg_win': result.avg_win,
        'avg_loss': result.avg_loss,
        'best_trade': result.best_trade,
        'worst_trade': result.worst_trade
    })


@app.get("/api/positions")
async def get_positions():
    """Get current open positions"""
    session = get_session()
    positions = session.query(Position).filter(Position.is_open == True).all()
    session.close()
    
    return JSONResponse([{
        'trade_id': p.trade_id,
        'option_symbol': p.option_symbol,
        'entry_price': p.entry_price,
        'current_price': p.current_price,
        'quantity': p.quantity,
        'unrealized_pnl': p.unrealized_pnl,
        'stop_loss': p.stop_loss,
        'target': p.target
    } for p in positions])


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": str(datetime.now())}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)