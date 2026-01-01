import sys
from pathlib import Path
import os
import shutil
from datetime import date

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data.data_loader import DataLoader

def verify_refinements():
    # Setup test cache
    test_cache = Path("data/cache_test_refine")
    if test_cache.exists():
        shutil.rmtree(test_cache)
    test_cache.mkdir(parents=True)
    
    loader = DataLoader(cache_dir=str(test_cache))
    symbol = "NVDA:yfi"
    start_date = date(2023, 1, 1)
    
    print(f"1. Loading {symbol}...")
    try:
        df, source, cache_file = loader.load_symbol_data(symbol, start_date=start_date)
        print(f"   Loaded {len(df)} rows.")
        print(f"   Cache file: {cache_file}")
        
        # Verify NO old cache file exists
        old_cache = test_cache / f"{symbol.split(':')[0]}_yfinance.csv"
        if old_cache.exists():
            print(f"   FAILURE: Old cache file created: {old_cache}")
        else:
            print("   SUCCESS: No old cache file created.")
            
        # Verify NEW cache file exists
        new_cache = test_cache / cache_file
        if new_cache.exists():
            print(f"   SUCCESS: New cache file created: {new_cache}")
        else:
            print(f"   FAILURE: New cache file not found: {new_cache}")

    except Exception as e:
        print(f"Error: {e}")
        
    # Cleanup
    if test_cache.exists():
        shutil.rmtree(test_cache)

if __name__ == "__main__":
    verify_refinements()
