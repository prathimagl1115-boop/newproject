"""
Convert Daily Data to 5-Minute Candles
=======================================
Convert daily OHLC data to synthetic 5-minute candles for backtesting.

Since we don't have intraday data, we'll create synthetic 5-min candles
by dividing each day into trading periods (9:15 AM - 3:30 PM = 390 minutes = 78 candles).
"""

import pandas as pd
import numpy as np
from datetime import datetime, time, timedelta
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR


def create_synthetic_5min_candles(daily_row, num_candles=78):
    """
    Create synthetic 5-minute candles from a daily candle.
    
    Args:
        daily_row: Row from daily OHLC DataFrame
        num_candles: Number of 5-min candles in a trading day (78 = 9:15-15:30)
    
    Returns:
        List of 5-minute candle dictionaries
    """
    date = pd.to_datetime(daily_row['Date']).date()
    
    open_price = daily_row['Open']
    high_price = daily_row['High']
    low_price = daily_row['Low']
    close_price = daily_row['Close']
    volume = daily_row['Volume']
    
    candles = []
    
    # Trading hours: 9:15 AM to 3:30 PM (390 minutes = 78 x 5-min candles)
    start_time = datetime.combine(date, time(9, 15))
    
    for i in range(num_candles):
        candle_time = start_time + timedelta(minutes=5 * i)
        
        # Distribute price movement across candles
        # Simple linear distribution: prices move gradually from open to close
        progress = i / num_candles
        
        # Generate synthetic OHLC for this candle
        candle_open = open_price + (close_price - open_price) * progress
        candle_close = open_price + (close_price - open_price) * (progress + 1/num_candles)
        
        # High and low with some volatility (±1% of daily range)
        daily_range = high_price - low_price
        candle_high = max(candle_open, candle_close) + daily_range * 0.005
        candle_low = min(candle_open, candle_close) - daily_range * 0.005
        
        # Ensure high >= low and respect daily bounds
        candle_high = min(high_price, max(candle_high, candle_close, candle_open))
        candle_low = max(low_price, min(candle_low, candle_close, candle_open))
        
        # Volume distributed evenly
        candle_volume = volume / num_candles
        
        candles.append({
            'timestamp': candle_time,
            'open': round(candle_open, 2),
            'high': round(candle_high, 2),
            'low': round(candle_low, 2),
            'close': round(candle_close, 2),
            'volume': int(candle_volume)
        })
    
    return candles


def process_daily_to_5min(daily_file_path, output_file_path):
    """
    Convert daily CSV to 5-minute synthetic candles.
    
    Args:
        daily_file_path: Path to daily data CSV
        output_file_path: Path to save 5-min processed CSV
    """
    print(f"\n{'='*70}")
    print("CONVERTING DAILY DATA TO 5-MINUTE SYNTHETIC CANDLES")
    print(f"{'='*70}\n")
    
    # Load daily data
    print(f"Loading daily data from: {daily_file_path}")
    df_daily = pd.read_csv(daily_file_path)
    df_daily['Date'] = pd.to_datetime(df_daily['Date'])
    
    print(f"✓ Loaded {len(df_daily)} daily records")
    print(f"  Date range: {df_daily['Date'].min().date()} to {df_daily['Date'].max().date()}\n")
    
    # Create 5-minute candles
    all_candles = []
    
    print("Creating synthetic 5-minute candles...")
    for idx, row in df_daily.iterrows():
        candles = create_synthetic_5min_candles(row, num_candles=78)
        all_candles.extend(candles)
        
        if (idx + 1) % 100 == 0:
            print(f"  Processed {idx + 1} days ({len(all_candles)} 5-min candles)")
    
    # Create DataFrame
    df_5min = pd.DataFrame(all_candles)
    df_5min['timestamp'] = pd.to_datetime(df_5min['timestamp'])
    
    print(f"\n✓ Created {len(df_5min)} synthetic 5-minute candles")
    print(f"  Date range: {df_5min['timestamp'].min()} to {df_5min['timestamp'].max()}\n")
    
    # Save to CSV
    print(f"Saving to: {output_file_path}")
    df_5min.to_csv(output_file_path, index=False)
    print(f"✓ Data saved successfully\n")
    
    # Show sample
    print("Sample data:")
    print(df_5min.head(10))
    print(f"\n...{len(df_5min) - 10} more rows...\n")
    
    print(f"{'='*70}")
    print("CONVERSION COMPLETE")
    print(f"{'='*70}\n")
    
    return df_5min


def main():
    """Main function"""
    
    # Paths
    daily_file = RAW_DATA_DIR / "nifty_daily.csv"
    processed_file = PROCESSED_DATA_DIR / "nifty_5min_processed.csv"
    
    # Check if daily file exists
    if not daily_file.exists():
        print(f"\n❌ Daily data file not found: {daily_file}")
        return
    
    # Create directories
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    # Process
    df_5min = process_daily_to_5min(daily_file, processed_file)


if __name__ == "__main__":
    main()
