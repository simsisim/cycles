"""
Data loader for cycle analysis dashboard.
Supports multiple data sources: Yahoo Finance, CSV files, and existing market_data directory.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, List
from datetime import datetime
import yfinance as yf
import os


class DataLoader:
    """Handles data loading from multiple sources."""
    
    def __init__(self, market_data_path: str = None, cache_dir: str = "data/cache"):
        """
        Initialize data loader.
        
        Args:
            market_data_path: Path to existing market data directory
            cache_dir: Directory for caching downloaded data
        """
        self.market_data_path = Path(market_data_path) if market_data_path else None
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def load_symbol_data(self, symbol: str, source: str = "auto", start_date=None) -> Tuple[pd.DataFrame, str]:
        """
        Load data for a symbol from appropriate source.
        
        Args:
            symbol: Symbol ticker (e.g., "AAPL:yfi" or "AAPL")
            source: Data source ("auto", "yahoo", "csv", "market_data")
            start_date: Optional start date for historical data (datetime.date object)
            
        Returns:
            Tuple of (DataFrame with OHLCV data, actual_source_used)
        """
        # Parse symbol for special suffixes
        if ":yfi" in symbol.lower():
            clean_symbol = symbol.split(":")[0]
            source = "yahoo"
        else:
            clean_symbol = symbol
        
        # Auto-determine source if needed
        if source == "auto":
            source = self._determine_source(clean_symbol)
        
        # Load from appropriate source
        if source == "yahoo":
            df = self._load_from_yahoo(clean_symbol, start_date=start_date)
            return df, "Yahoo Finance"
        elif source == "market_data":
            df = self._load_from_market_data(clean_symbol, start_date=start_date)
            return df, "Market Data"
        else:
            raise ValueError(f"Unknown data source: {source}")
    
    def _determine_source(self, symbol: str) -> str:
        """
        Automatically determine the best data source.
        
        Args:
            symbol: Symbol ticker
            
        Returns:
            Source name ("yahoo" or "market_data")
        """
        # If symbol has :yfi tag, use Yahoo Finance
        if ":yfi" in symbol:
            return "yahoo"
        
        # Check if symbol exists in market_data directory
        clean_symbol = symbol.replace(":yfi", "").strip().upper()
        if self.market_data_path and self._check_market_data_exists(clean_symbol):
            return "market_data"
        
        # Default to Yahoo Finance
        return "yahoo"
    
    def _check_market_data_exists(self, symbol: str) -> bool:
        """Check if symbol exists in market_data directory."""
        if not self.market_data_path or not self.market_data_path.exists():
            return False
        
        # Look for CSV files matching the symbol
        possible_files = [
            self.market_data_path / f"{symbol}.csv",
            self.market_data_path / f"{symbol}_data.csv",
            self.market_data_path / symbol / "data.csv",
        ]
        
        return any(f.exists() for f in possible_files)
    
    def _load_from_yahoo(self, symbol: str, start_date=None) -> pd.DataFrame:
        """
        Load data from Yahoo Finance.
        
        Args:
            symbol: Clean symbol ticker
            start_date: Optional start date (datetime.date object)
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            # Check cache first (only if no custom start_date)
            cache_file = self.cache_dir / f"{symbol}_yfinance.csv"
            
            if cache_file.exists() and start_date is None:
                # Check if cache is recent (less than 1 day old)
                cache_age = datetime.now().timestamp() - cache_file.stat().st_mtime
                if cache_age < 86400:  # 24 hours
                    df = pd.read_csv(cache_file, index_col=0, parse_dates=True)
                    return df
            
            # Download from Yahoo Finance
            ticker = yf.Ticker(symbol)
            
            # Use start date if provided, otherwise use max period
            if start_date:
                from datetime import date
                if isinstance(start_date, date):
                    start_str = start_date.strftime('%Y-%m-%d')
                    df = ticker.history(start=start_str)
                else:
                    df = ticker.history(period="max")
            else:
                df = ticker.history(period="max")
            
            if df.empty:
                raise ValueError(f"No data found for symbol: {symbol}")
            
            # Standardize column names
            df = self._standardize_dataframe(df)
            
            # Cache the data (only if using default period)
            if start_date is None:
                df.to_csv(cache_file)
            
            return df
            
        except Exception as e:
            raise ValueError(f"Failed to load data from Yahoo Finance for {symbol}: {str(e)}")
    
    def _load_from_market_data(self, symbol: str, start_date=None) -> pd.DataFrame:
        """
        Load data from market_data directory.
        
        Args:
            symbol: Symbol ticker
            start_date: Optional start date to filter data (datetime.date object)
            
        Returns:
            DataFrame with OHLCV data
        """
        if not self.market_data_path:
            raise ValueError("Market data path not configured")
        
        # Look for CSV file
        data_file = self.market_data_path / f"{symbol}.csv"
        
        if not data_file.exists():
            raise ValueError(f"Data file not found in market_data: {symbol}.csv")
        
        try:
            df = pd.read_csv(data_file, index_col=0, parse_dates=True)
            
            # Standardize format
            df = self._standardize_dataframe(df)
            
            # Filter by start_date if provided
            if start_date:
                from datetime import datetime as dt
                start_timestamp = dt.combine(start_date, dt.min.time()).timestamp()
                df = df[df['timestamp'] >= start_timestamp]
            
            return df
            
        except Exception as e:
            raise ValueError(f"Failed to load data from market_data for {symbol}: {str(e)}")
    
    def load_from_csv(self, file_path: str) -> pd.DataFrame:
        """
        Load data from custom CSV file.

        Args:
            file_path: Path to CSV file

        Returns:
            DataFrame with OHLCV data

        Note:
            Supports multiple formats:
            1. Standard: 'time' and 'close' columns
            2. Simple X,Y format: sequential index and values
        """
        df = pd.read_csv(file_path)

        # Normalize column names
        df.columns = df.columns.str.lower().str.strip()

        # Check for simple X,Y format (common in synthetic/research datasets)
        if 'x' in df.columns and 'y' in df.columns:
            # X,Y format: X is sequential index, Y is the value
            df = df.rename(columns={'y': 'close'})

            # Create synthetic timestamp from X (sequential bars)
            # Start from a base date (2020-01-01) and add X days
            base_timestamp = pd.Timestamp('2020-01-01').timestamp()
            df['timestamp'] = base_timestamp + df['x'] * 86400  # 86400 seconds per day

            # Add optional columns
            df['open'] = None
            df['high'] = None
            df['low'] = None
            df['volume'] = None

            # Select columns in standard order
            result = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].copy()
            return result

        # Standard format validation
        if 'close' not in df.columns:
            raise ValueError("CSV must contain 'close' column (or X,Y format)")

        df = self._standardize_dataframe(df)

        return df
    
    def _standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Standardize DataFrame format.
        
        Args:
            df: Input DataFrame
            
        Returns:
            Standardized DataFrame with columns: timestamp, open, high, low, close, volume
        """
        # Create a copy
        df = df.copy()
        
        # Normalize column names (lowercase)
        df.columns = df.columns.str.lower().str.strip()
        
        # Handle different time column names
        time_columns = ['time', 'date', 'datetime', 'timestamp']
        time_col = None
        for col in time_columns:
            if col in df.columns:
                time_col = col
                break
        
        # Convert index to timestamp if it's datetime
        if isinstance(df.index, pd.DatetimeIndex):
            df['timestamp'] = df.index.astype(np.int64) // 10**9  # Convert to Unix timestamp
        elif time_col:
            # Check if it's sequential bar indices (0, 1, 2, ...) rather than real timestamps
            # This is common in synthetic/research datasets
            if df[time_col].dtype in [np.int64, np.int32, np.float64]:
                # Check if values are small sequential numbers (likely bar indices)
                min_val = df[time_col].min()
                max_val = df[time_col].max()

                # If values start near 0 and are sequential, treat as bar indices
                if min_val >= 0 and max_val < 100000:  # Arbitrary threshold
                    # Create synthetic timestamps: start from 2020-01-01, add one day per bar
                    base_timestamp = pd.Timestamp('2020-01-01').timestamp()
                    df['timestamp'] = base_timestamp + df[time_col].astype(int) * 86400  # 86400 sec/day
                else:
                    # Large integers - treat as Unix timestamps
                    df['timestamp'] = df[time_col].astype(np.int64)
            else:
                # Parse as datetime string
                df['timestamp'] = pd.to_datetime(df[time_col])
                df['timestamp'] = df['timestamp'].astype(np.int64) // 10**9
        else:
            raise ValueError("No time/date column found in data")
        
        # Ensure required columns exist
        required_cols = ['close']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Required column '{col}' not found in data")
        
        # Optional columns (set to None if missing)
        optional_cols = ['open', 'high', 'low', 'volume']
        for col in optional_cols:
            if col not in df.columns:
                df[col] = None
        
        # Select and order columns
        result = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].copy()
        
        # Sort by timestamp
        result = result.sort_values('timestamp')
        
        # Remove duplicates
        result = result.drop_duplicates(subset=['timestamp'], keep='last')
        
        # Reset index
        result = result.reset_index(drop=True)
        
        return result
    
    def get_available_symbols(self) -> List[str]:
        """
        Get list of available symbols from market_data directory.
        
        Returns:
            List of symbol tickers
        """
        if not self.market_data_path or not self.market_data_path.exists():
            return []
        
        symbols = []
        
        # Look for CSV files
        for file in self.market_data_path.glob("*.csv"):
            # Remove .csv extension and _data suffix
            symbol = file.stem.replace("_data", "")
            symbols.append(symbol)
        
        # Look for subdirectories with data.csv
        for directory in self.market_data_path.iterdir():
            if directory.is_dir():
                data_file = directory / "data.csv"
                if data_file.exists():
                    symbols.append(directory.name)
        
        return sorted(list(set(symbols)))
