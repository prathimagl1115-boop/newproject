"""
Download Historical Data
========================
Download 5+ years of Nifty historical data for backtesting.

Data sources:
1. Yahoo Finance (yfinance) - Free and easy
2. NSE India website - Official but may need scraping
3. Dhan API - If historical endpoint available

This script uses yfinance for simplicity.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR, BACKTEST_START_DATE


def download_nifty_data(start_date: str, end_date: str = None):
    """
    Download Nifty 50 historical data
    
    Args:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD), defaults to today
    """
    if end_date is None:
        end_date = datetime.now().strftime('%Y-%m-%d')
    
    print(f"\n{'='*60}")
    print(f"Downloading Nifty data from {start_date} to {end_date}")
    print(f"{'='*60}\n")
    
    try:
        # Download data from Yahoo Finance
        # ^NSEI is Nifty 50 ticker on Yahoo Finance
        nifty = yf.Ticker("^NSEI")
        
        # Download 5-minute data (limited to 60 days by yfinance)
        # For full historical data, we'll download daily and resample
        print("Downloading daily data...")
        df_daily = nifty.history(start=start_date, end=end_date, interval="1d")
        
        if df_daily.empty:
            print("❌ No data downloaded. Check date range and internet connection.")
            return
        
        # Save daily data
        daily_file = RAW_DATA_DIR / "nifty_daily.csv"
        df_daily.to_csv(daily_file)
        print(f"✓ Daily data saved: {daily_file}")
        print(f"  Records: {len(df_daily)}")
        
        # For recent data, download 5-minute intervals
        print("\nDownloading 5-minute data (last 60 days)...")
        recent_start = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')
        df_5min = nifty.history(start=recent_start, end=end_date, interval="5m")
        
        if not df_5min.empty:
            five_min_file = RAW_DATA_DIR / "nifty_5min_recent.csv"
            df_5min.to_csv(five_min_file)
            print(f"✓ 5-minute data saved: {five_min_file}")
            print(f"  Records: {len(df_5min)}")
        
        # Process data for backtesting
        print("\nProcessing data for backtesting...")
        process_data_for_backtest(df_daily, df_5min)
        
        print(f"\n{'='*60}")
        print("✓ DATA DOWNLOAD COMPLETED")
        print(f"{'='*60}\n")
        
        return df_daily, df_5min
        
    except Exception as e:
        print(f"\n❌ Error downloading data: {str(e)}")
        return None


def process_data_for_backtest(df_daily: pd.DataFrame, df_5min: pd.DataFrame):
    """
    Process downloaded data for backtesting
    
    For backtesting, we need:
    - Date, Time, Open, High, Low, Close
    - 5-minute candles for accurate strategy testing
    """
    
    # Process 5-minute data
    if df_5min is not None and not df_5min.empty:
        df = df_5min.copy()
        df = df.reset_index()
        df = df.rename(columns={
            'Datetime': 'timestamp',
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume'
        })
        
        # Keep only required columns
        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        
        # Filter market hours (9:15 AM - 3:30 PM IST)
        df['time'] = pd.to_datetime(df['timestamp']).dt.time
        df = df[
            (df['time'] >= pd.to_datetime('09:15').time()) &
            (df['time'] <= pd.to_datetime('15:30').time())
        ]
        
        # Save processed data
        processed_file = PROCESSED_DATA_DIR / "nifty_5min_processed.csv"
        df.to_csv(processed_file, index=False)
        print(f"✓ Processed 5-min data saved: {processed_file}")
        print(f"  Records: {len(df)}")
        
        # Show sample
        print("\nSample data:")
        print(df.head())


def main():
    """Main function to download all data"""
    
    print("\n" + "="*60)
    print("NIFTY HISTORICAL DATA DOWNLOADER")
    print("="*60)
    
    # Create directories
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    # Download data
    start_date = BACKTEST_START_DATE  # From config (2018-01-01 for 5+ years)
    download_nifty_data(start_date)


if __name__ == "__main__":
    main()