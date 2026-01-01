import sys
from pathlib import Path
import os
import time
from datetime import date

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data.data_loader import DataLoader

def verify_cache_refinement():
    loader = DataLoader(cache_dir="data/cache")
    symbol = "NVDA:yfi"
    start_date = date(2023, 1, 1)
    interval = "1d"
    
    print(f"1. Loading {symbol} ({interval}) from {start_date}...")
    try:
        df, source, cache_file = loader.load_symbol_data(symbol, start_date=start_date, interval=interval)
        print(f"   Loaded {len(df)} rows.")
        print(f"   Returned cache file: {cache_file}")
        
        # Verify filename pattern
        if "_2023-01-01_" in cache_file and cache_file.endswith(".csv"):
            print("   SUCCESS: Filename contains start date.")
            # Check for end date (rough check, it should be a date string)
            parts = cache_file.replace(".csv", "").split("_")
            end_date_str = parts[-1]
            print(f"   End Date in filename: {end_date_str}")
        else:
            print("   FAILURE: Filename pattern mismatch.")

        # Check file existence
        full_path = Path("data/cache") / cache_file
        if full_path.exists():
            print(f"   SUCCESS: File exists at {full_path}")
            first_mtime = full_path.stat().st_mtime
        else:
            print("   FAILURE: File not found on disk.")
            return

        # 2. Simulate Overwrite (Load again)
        print("\n2. Loading again (Simulating Overwrite)...")
        time.sleep(1.1) # Ensure mtime changes if written
        
        # We need to force download to test overwrite, but DataLoader prefers cache if recent.
        # However, the user asked for overwrite if same day.
        # My implementation CHECKS cache first.
        # If I want to test overwrite, I should delete the file or wait > 24h (simulated).
        # But wait, the user said: "What happens if I load ... twice ... what file will be keept?"
        # And I proposed: "Overwrite (Keep Latest)".
        # But my implementation currently RETURNS the cached file if < 24h old.
        # So it WON'T overwrite if called immediately. It will just return the existing file.
        # This is actually "Keep First" for the day, which might be fine unless data changed intraday.
        # If the user WANTS to force overwrite, they might need a "Force Refresh" button, or I should relax the cache check.
        # Let's verify what it DOES right now.
        
        df2, source2, cache_file2 = loader.load_symbol_data(symbol, start_date=start_date, interval=interval)
        print(f"   Loaded again. Source: {source2}")
        
        full_path2 = Path("data/cache") / cache_file2
        second_mtime = full_path2.stat().st_mtime
        
        if second_mtime == first_mtime:
            print("   Result: Used existing cache (No overwrite).")
        else:
            print("   Result: Overwritten.")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    verify_cache_refinement()
