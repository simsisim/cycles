import sys
from pathlib import Path
import os
import shutil
import pandas as pd
from datetime import date

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data.data_loader import DataLoader

def verify_history_loading():
    # Setup test cache
    test_cache = Path("data/cache_test_history")
    if test_cache.exists():
        shutil.rmtree(test_cache)
    test_cache.mkdir(parents=True)
    
    # Create a dummy history file
    dummy_file = test_cache / "YFI_TEST_1d_2023-01-01_2023-01-10.csv"
    df = pd.DataFrame({
        'open': [100]*10, 'high': [105]*10, 'low': [95]*10, 'close': [102]*10, 'volume': [1000]*10,
        'timestamp': pd.date_range(start='2023-01-01', periods=10).astype(int) // 10**9
    })
    df.to_csv(dummy_file)
    
    print(f"Created dummy history file: {dummy_file}")
    
    # Simulate loading from history (using DataLoader directly as dashboard logic is UI-bound)
    # The dashboard calls data_loader.load_from_csv(f)
    
    loader = DataLoader(cache_dir=str(test_cache))
    
    print("Simulating history load...")
    try:
        loaded_df = loader.load_from_csv(str(dummy_file))
        print(f"   Loaded {len(loaded_df)} rows.")
        
        if len(loaded_df) == 10:
            print("   SUCCESS: Data loaded correctly.")
        else:
            print("   FAILURE: Data length mismatch.")
            
    except Exception as e:
        print(f"Error: {e}")
        
    # Cleanup
    if test_cache.exists():
        shutil.rmtree(test_cache)

if __name__ == "__main__":
    verify_history_loading()
