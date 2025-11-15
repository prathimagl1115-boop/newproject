"""
Historical Data Fetcher
=======================
Fetch and process historical market data for backtesting.
"""

import yfinance as yf
import pandas as pd
import requests
from datetime import datetime, timedelta
from typing import Optional
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR


class HistoricalDataFetcher:
    """Fetch historical data from various sources"""
    
    def __init__(self):
        self.raw_dir = RAW_DATA_DIR
        self.processed_dir = PROCESSED_DATA_DIR
        
    def fetch_nifty_yfinance(
        self,
        start_date: str,
        end_date: str = None,
        interval: str = "1d"
    ) -> Optional[pd.DataFrame]:
        """
        Fetch Nifty data from Yahoo Finance
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD), defaults to today
            interval: Data interval (1m, 5m, 15m, 1h, 1d)
        
        Returns:
            DataFrame with OHLCV data or None
        """
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        print(f"\nFetching Nifty data from Yahoo Finance...")
        print(f"Period: {start_date} to {end_date}")
        print(f"Interval: {interval}")
        
        try:
            # ^NSEI is Nifty 50 on Yahoo Finance
            nifty = yf.Ticker("^NSEI")
            df = nifty.history(start=start_date, end=end_date, interval=interval)
            
            if df.empty:
                print("✗ No data fetched")
                return None
            
            # Reset index to get datetime as column
            df = df.reset_index()
            
            # Rename columns
            df = df.rename(columns={
                'Date': 'timestamp' if interval == '1d' else 'timestamp',
                'Datetime': 'timestamp',
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })
            
            # Keep only required columns
            df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
            
            print(f"✓ Fetched {len(df)} records")
            
            return df
            
        except Exception as e:
            print(f"✗ Error fetching data: {str(e)}")
            return None
    
    def fetch_intraday_data(self, days: int = 60) -> Optional[pd.DataFrame]:
        """
        Fetch intraday 5-minute data (limited to last 60 days by yfinance)
        
        Args:
            days: Number of days to fetch (max 60)
        
        Returns:
            DataFrame with 5-minute data
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')
        
        return self.fetch_nifty_yfinance(start_str, end_str, interval="5m")
    
    def filter_market_hours(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Filter data to market hours only (9:15 AM - 3:30 PM IST)
        
        Args:
            df: DataFrame with timestamp column
        
        Returns:
            Filtered DataFrame
        """
        df['time'] = pd.to_datetime(df['timestamp']).dt.time
        
        market_open = pd.to_datetime('09:15').time()
        market_close = pd.to_datetime('15:30').time()
        
        df_filtered = df[
            (df['time'] >= market_open) & 
            (df['time'] <= market_close)
        ].copy()
        
        df_filtered = df_filtered.drop('time', axis=1)
        
        print(f"Filtered to market hours: {len(df_filtered)} records")
        
        return df_filtered
    
    def resample_data(
        self,
        df: pd.DataFrame,
        interval: str = '5T'
    ) -> pd.DataFrame:
        """
        Resample data to different timeframe
        
        Args:
            df: DataFrame with OHLC data
            interval: Pandas resample interval (e.g., '5T' for 5 minutes)
        
        Returns:
            Resampled DataFrame
        """
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.set_index('timestamp')
        
        resampled = df.resample(interval).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()
        
        return resampled.reset_index()
    
    def save_to_csv(self, df: pd.DataFrame, filename: str, processed: bool = True):
        """
        Save DataFrame to CSV
        
        Args:
            df: DataFrame to save
            filename: Filename
            processed: Save to processed or raw directory
        """
        dir_path = self.processed_dir if processed else self.raw_dir
        filepath = dir_path / filename
        
        df.to_csv(filepath, index=False)
        print(f"✓ Data saved to: {filepath}")
    
    def load_from_csv(self, filename: str, processed: bool = True) -> pd.DataFrame:
        """
        Load DataFrame from CSV
        
        Args:
            filename: Filename
            processed: Load from processed or raw directory
        
        Returns:
            DataFrame
        """
        dir_path = self.processed_dir if processed else self.raw_dir
        filepath = dir_path / filename
        
        df = pd.read_csv(filepath)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        print(f"✓ Data loaded from: {filepath} ({len(df)} records)")
        return df
    
    def get_date_range(self, df: pd.DataFrame) -> tuple:
        """Get date range of DataFrame"""
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df['timestamp'].min(), df['timestamp'].max()


# Test function
def test_historical_data():
    """Test historical data fetcher"""
    print("\n" + "="*60)
    print("TESTING HISTORICAL DATA FETCHER")
    print("="*60)
    
    fetcher = HistoricalDataFetcher()
    
    # Fetch recent daily data
    print("\nTest 1: Fetch daily data")
    df_daily = fetcher.fetch_nifty_yfinance("2024-01-01", interval="1d")
    
    if df_daily is not None:
        print(f"Records: {len(df_daily)}")
        print("\nSample data:")
        print(df_daily.head())
        
        # Save data
        fetcher.save_to_csv(df_daily, "nifty_daily_test.csv")
    
    # Fetch intraday data
    print("\n" + "-"*60)
    print("Test 2: Fetch intraday data")
    df_intraday = fetcher.fetch_intraday_data(days=7)
    
    if df_intraday is not None:
        print(f"Records before filtering: {len(df_intraday)}")
        
        # Filter to market hours
        df_filtered = fetcher.filter_market_hours(df_intraday)
        print(f"Records after filtering: {len(df_filtered)}")
        
        # Save
        fetcher.save_to_csv(df_filtered, "nifty_5min_test.csv")
    
    print("\n" + "="*60)
    print("HISTORICAL DATA TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_historical_data()