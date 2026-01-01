import sys
from pathlib import Path
import os
import shutil
from datetime import date
import time

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data.data_loader import DataLoader

def verify_feedback():
    # Setup test cache
    test_cache = Path("data/cache_test_feedback")
    if test_cache.exists():
        shutil.rmtree(test_cache)
    test_cache.mkdir(parents=True)
    
    loader = DataLoader(cache_dir=str(test_cache))
    symbol = "NVDA:yfi"
    start_date = date(2023, 1, 1)
    
    print(f"1. Loading {symbol} (Fresh Download)...")
    try:
        df, source, cache_file, from_cache = loader.load_symbol_data(symbol, start_date=start_date)
        print(f"   Loaded {len(df)} rows.")
        print(f"   From Cache: {from_cache}")
        
        if from_cache is False:
            print("   SUCCESS: Correctly identified as fresh download.")
        else:
            print("   FAILURE: Incorrectly identified as from cache.")

        # Verify file exists
        if (test_cache / cache_file).exists():
            print(f"   Cache file created: {cache_file}")
        
        print("\n2. Loading again (Should be from Cache)...")
        # Ensure file mtime is old enough? No, logic is < 24h is GOOD for cache.
        # So immediate reload should hit cache.
        
        df2, source2, cache_file2, from_cache2 = loader.load_symbol_data(symbol, start_date=start_date)
        print(f"   Loaded {len(df2)} rows.")
        print(f"   From Cache: {from_cache2}")
        
        if from_cache2 is True:
            print("   SUCCESS: Correctly identified as from cache.")
        else:
            print("   FAILURE: Incorrectly identified as fresh download.")
            
    except Exception as e:
        print(f"Error: {e}")
        
    # Cleanup
    if test_cache.exists():
        shutil.rmtree(test_cache)

if __name__ == "__main__":
    verify_feedback()
