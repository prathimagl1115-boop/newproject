# Nifty Options Breakout Trading System

Automated options trading system for Indian markets using opening range breakout strategy.

## Strategy Overview

**Opening Range Breakout (9:15-9:45 AM)**

1. Mark high and low of 9:15-9:30 and 9:30-9:45 candles (combined range)
2. After 9:45 AM, wait for breakout
3. **Upward breakout** → Buy ATM CALL option
4. **Downward breakout** → Buy ATM PUT option
5. Risk: 4% of capital | Reward: 8% of capital (1:2 RR)
6. Only 1 trade per day
7. Weekly expiry, closest ATM strike

## Features

✅ **Backtesting Engine** - Test on 5+ years historical data
✅ **Paper Trading** - Practice with sandbox API
✅ **Live Trading** - Automated real-money trading
✅ **FastAPI Dashboard** - Monitor trades in real-time
✅ **Database Tracking** - SQLite for all trade records
✅ **Risk Management** - Automatic position sizing

## Installation

### 1. Clone Repository
```bash
git clone <repository-url>
cd nifty_options_trader
```

### 2. Create Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
```bash
cp .env.example .env
# Edit .env with your credentials
```

### 5. Initialize Database
```bash
python database/models.py
```

## Usage

### Step 1: Download Historical Data
```bash
python scripts/download_historical_data.py
```

### Step 2: Run Backtest
```bash
python scripts/run_backtest.py
```

### Step 3: Paper Trading
```bash
python scripts/run_paper_trading.py
```

### Step 4: Start Dashboard
```bash
uvicorn api.main:app --reload
# Open http://localhost:8000
```

### Step 5: Live Trading (After Testing)
```bash
# Change MODE=live in .env
python scripts/run_live_trading.py
```

## Project Structure






# 🚀 QUICK START GUIDE

Get your trading system running in 15 minutes!

## Prerequisites
- Python 3.9+
- Dhan trading account
- VSCode (recommended)

---

## Step-by-Step Setup

### 1️⃣ Setup Project (2 minutes)
```bash
# Create project folder
mkdir nifty_options_trader
cd nifty_options_trader

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
source venv/bin/activate
```

### 2️⃣ Create All Files (3 minutes)

Copy all the files from the complete implementation into your project folder following the structure: