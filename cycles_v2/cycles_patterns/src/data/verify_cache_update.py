import sys
from pathlib import Path
import os
import glob
from datetime import date

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data.data_loader import DataLoader

def verify_cache():
    # Use the actual cache dir used by the app
    loader = DataLoader(cache_dir="data/cache")
    symbol = "NVDA:yfi"
    start_date = date(2023, 1, 1)
    interval = "1wk"
    
    print(f"Loading {symbol} ({interval}) from {start_date}...")
    try:
        df, source = loader.load_symbol_data(symbol, start_date=start_date, interval=interval)
        print(f"Loaded {len(df)} rows.")
        
        # Check for file
        expected_filename = f"YFI_NVDA_{interval}_{start_date}.csv"
        cache_path = Path("data/cache") / expected_filename
        
        if cache_path.exists():
            print(f"SUCCESS: Cache file created: {cache_path}")
        else:
            print(f"FAILURE: Cache file not found: {cache_path}")
            # List files in cache to debug
            print("Files in cache:")
            if cache_path.parent.exists():
                for f in cache_path.parent.glob("*"):
                    print(f" - {f.name}")
            else:
                print("Cache directory does not exist.")

    except Exception as e:
        print(f"Error: {e}")

    # Simulate dashboard scanning
    print("\nSimulating Dashboard Scan...")
    # Use the hardcoded path from dashboard.py to be sure
    base_path = "/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns"
    cache_dir = os.path.join(base_path, "data", "cache")
    pattern_yfi = os.path.join(cache_dir, "YFI_*.csv")
    yfi_files = glob.glob(pattern_yfi)
    
    print(f"Found {len(yfi_files)} YFI cache files.")
    found = False
    for f in yfi_files:
        if expected_filename in os.path.basename(f):
            print(f" - Found expected file in scan: {os.path.basename(f)}")
            found = True
            break
    
    if not found:
        print("FAILURE: Expected file not found in scan.")

if __name__ == "__main__":
    verify_cache()
