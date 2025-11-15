"""
Configuration Settings
======================
Central configuration management for the entire trading system.
Loads environment variables and provides typed access to settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from datetime import time
import pytz

# Load environment variables
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Dhan API Settings
DHAN_CLIENT_ID = os.getenv("DHAN_CLIENT_ID", "2510298523")
DHAN_ACCESS_TOKEN = os.getenv("DHAN_ACCESS_TOKEN", "")

# Trading Mode
MODE = os.getenv("MODE", "sandbox")  # 'sandbox' or 'live'
IS_LIVE = MODE == "live"

# Dhan API URLs
DHAN_SANDBOX_URL = "https://api.dhan.co"
DHAN_LIVE_URL = "https://api.dhan.co"
DHAN_BASE_URL = DHAN_LIVE_URL if IS_LIVE else DHAN_SANDBOX_URL

# Capital & Risk Management
CAPITAL = float(os.getenv("CAPITAL", "100000"))
RISK_PERCENT = float(os.getenv("RISK_PERCENT", "4"))
REWARD_PERCENT = float(os.getenv("REWARD_PERCENT", "8"))
RISK_REWARD_RATIO = REWARD_PERCENT / RISK_PERCENT  # 2:1

# Strategy Settings
INDEX = os.getenv("INDEX", "NIFTY")
EXPIRY_TYPE = os.getenv("EXPIRY_TYPE", "weekly")
MAX_TRADES_PER_DAY = int(os.getenv("MAX_TRADES_PER_DAY", "1"))

# Time Settings
TIMEZONE = pytz.timezone(os.getenv("TIMEZONE", "Asia/Kolkata"))
STRATEGY_START_TIME = time(9, 15)  # 9:15 AM
FIRST_CANDLE_END = time(9, 30)     # 9:30 AM
RANGE_CANDLE_END = time(9, 45)     # 9:45 AM
MARKET_CLOSE = time(15, 30)        # 3:30 PM

# Database
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/database/trades.db")

# Directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
OPTIONS_DATA_DIR = DATA_DIR / "options_chain"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
for dir_path in [DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, OPTIONS_DATA_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / "trading.log"

# Slippage & Commissions
SLIPPAGE = float(os.getenv("SLIPPAGE", "0.1"))  # 0.1%
COMMISSION = float(os.getenv("COMMISSION", "0.05"))  # 0.05%

# Dhan Security IDs (example - you'll need actual IDs)
NIFTY_SECURITY_ID = "13"  # Nifty 50 index
NIFTY_FUT_SECURITY_ID = "25"  # Nifty futures

# Options Configuration
OPTION_TYPE_CALL = "CALL"
OPTION_TYPE_PUT = "PUT"

# Order Configuration
ORDER_TYPE_MARKET = "MARKET"
ORDER_TYPE_LIMIT = "LIMIT"
PRODUCT_TYPE = "INTRADAY"  # or 'MARGIN'
VALIDITY = "DAY"

# Backtesting Settings
BACKTEST_START_DATE = "2018-01-01"  # 5+ years
BACKTEST_END_DATE = None  # None = till latest data

# API Settings
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Data Sources
NSE_HISTORICAL_URL = "https://www.nseindia.com"
YFINANCE_TICKER = "^NSEI"  # For Nifty data

# Validate critical settings
def validate_settings():
    """Validate that all critical settings are properly configured"""
    errors = []
    
    if not DHAN_CLIENT_ID:
        errors.append("DHAN_CLIENT_ID is not set")
    
    if not DHAN_ACCESS_TOKEN:
        errors.append("DHAN_ACCESS_TOKEN is not set")
    
    if CAPITAL <= 0:
        errors.append(f"CAPITAL must be positive, got {CAPITAL}")
    
    if not (0 < RISK_PERCENT < 100):
        errors.append(f"RISK_PERCENT must be between 0 and 100, got {RISK_PERCENT}")
    
    if REWARD_PERCENT <= RISK_PERCENT:
        errors.append(f"REWARD_PERCENT ({REWARD_PERCENT}) must be greater than RISK_PERCENT ({RISK_PERCENT})")
    
    if errors:
        raise ValueError(f"Configuration errors:\n" + "\n".join(f"- {e}" for e in errors))
    
    return True

# Print configuration summary
def print_config_summary():
    """Print configuration summary for verification"""
    print("\n" + "="*50)
    print("TRADING SYSTEM CONFIGURATION")
    print("="*50)
    print(f"Mode: {MODE.upper()}")
    print(f"Capital: ₹{CAPITAL:,.0f}")
    print(f"Risk per trade: {RISK_PERCENT}% (₹{CAPITAL * RISK_PERCENT / 100:,.0f})")
    print(f"Target per trade: {REWARD_PERCENT}% (₹{CAPITAL * REWARD_PERCENT / 100:,.0f})")
    print(f"Risk:Reward Ratio: 1:{RISK_REWARD_RATIO}")
    print(f"Index: {INDEX}")
    print(f"Expiry: {EXPIRY_TYPE}")
    print(f"Max trades/day: {MAX_TRADES_PER_DAY}")
    print(f"Strategy Time: {STRATEGY_START_TIME} - {RANGE_CANDLE_END}")
    print(f"Database: {DATABASE_URL}")
    print(f"Logs: {LOG_FILE}")
    print("="*50 + "\n")

if __name__ == "__main__":
    validate_settings()
    print_config_summary()