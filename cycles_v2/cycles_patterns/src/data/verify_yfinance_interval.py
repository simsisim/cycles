import sys
from pathlib import Path
import pandas as pd
from datetime import date

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data.data_loader import DataLoader

def verify_intervals():
    loader = DataLoader(cache_dir="data/cache_test")
    symbol = "AAPL:yfi"
    start_date = date(2023, 1, 1)
    
    print(f"Testing data loading for {symbol} from {start_date}")
    
    # Test Daily
    print("\n--- Testing Daily (1d) ---")
    try:
        df_daily, source = loader.load_symbol_data(symbol, start_date=start_date, interval="1d")
        print(f"Source: {source}")
        print(f"Rows: {len(df_daily)}")
        print("First 3 rows:")
        print(df_daily.head(3)[['timestamp', 'close']])
        
        # Check frequency (approximate)
        if len(df_daily) > 2:
            diffs = df_daily['timestamp'].diff().dropna()
            avg_diff = diffs.mean()
            print(f"Avg time diff (seconds): {avg_diff:.1f} (Expected ~86400 for daily)")
    except Exception as e:
        print(f"FAILED: {e}")

    # Test Weekly
    print("\n--- Testing Weekly (1wk) ---")
    try:
        df_weekly, source = loader.load_symbol_data(symbol, start_date=start_date, interval="1wk")
        print(f"Source: {source}")
        print(f"Rows: {len(df_weekly)}")
        print("First 3 rows:")
        print(df_weekly.head(3)[['timestamp', 'close']])
        
        # Check frequency
        if len(df_weekly) > 2:
            diffs = df_weekly['timestamp'].diff().dropna()
            avg_diff = diffs.mean()
            print(f"Avg time diff (seconds): {avg_diff:.1f} (Expected ~604800 for weekly)")
    except Exception as e:
        print(f"FAILED: {e}")

if __name__ == "__main__":
    verify_intervals()
