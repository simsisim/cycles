"""
Data validator for cycle analysis.
Validates data quality and prepares it for analysis.
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional


class DataValidator:
    """Validates and prepares data for cycle analysis."""
    
    @staticmethod
    def validate_data(df: pd.DataFrame, min_bars: int = 100) -> Tuple[bool, str]:
        """
        Validate data quality for cycle analysis.
        
        Args:
            df: DataFrame with price data
            min_bars: Minimum number of bars required
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check minimum bars
        if len(df) < min_bars:
            return False, f"Insufficient data: {len(df)} bars (minimum: {min_bars})"
        
        # Check for required columns
        if 'close' not in df.columns:
            return False, "Missing 'close' column"
        
        if 'timestamp' not in df.columns:
            return False, "Missing 'timestamp' column"
        
        # Check for null values in close prices
        null_count = df['close'].isnull().sum()
        if null_count > 0:
            return False, f"Found {null_count} null values in close prices"
        
        # Check for zero or negative prices
        invalid_prices = (df['close'] <= 0).sum()
        if invalid_prices > 0:
            return False, f"Found {invalid_prices} zero or negative prices"
        
        # Check for duplicates
        duplicates = df['timestamp'].duplicated().sum()
        if duplicates > 0:
            return False, f"Found {duplicates} duplicate timestamps"
        
        return True, "Data is valid"
    
    @staticmethod
    def prepare_for_analysis(df: pd.DataFrame, num_bars: int = 850) -> pd.DataFrame:
        """
        Prepare data for cycle analysis.
        
        Args:
            df: DataFrame with price data
            num_bars: Number of most recent bars to use
            
        Returns:
            Prepared DataFrame
        """
        # Sort by timestamp (most recent last)
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        # Take the most recent num_bars
        if len(df) > num_bars:
            df = df.tail(num_bars).reset_index(drop=True)
        
        # Remove any remaining nulls
        df = df.dropna(subset=['close'])
        
        return df
    
    @staticmethod
    def get_data_info(df: pd.DataFrame) -> dict:
        """
        Get information about the dataset.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            Dictionary with data statistics
        """
        return {
            'total_bars': len(df),
            'start_date': pd.to_datetime(df['timestamp'].min(), unit='s'),
            'end_date': pd.to_datetime(df['timestamp'].max(), unit='s'),
            'price_range': (df['close'].min(), df['close'].max()),
            'avg_price': df['close'].mean(),
            'has_volume': df['volume'].notna().any() if 'volume' in df.columns else False,
            'has_ohlc': all(col in df.columns for col in ['open', 'high', 'low']),
        }
