"""
Detrending methods for cycle analysis.
Implements multiple detrending algorithms including HP-filter, linear, and polynomial.
"""

import numpy as np
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve
from typing import Tuple, Dict, Any, Optional


class Detrending:
    """Various detrending methods for financial time series."""
    
    @staticmethod
    def linear_detrend(data: np.ndarray) -> np.ndarray:
        """
        Simple linear detrending.
        
        Args:
            data: Input time series
            
        Returns:
            Detrended data
        """
        return signal.detrend(data, type='linear')
    
    @staticmethod
    def polynomial_detrend(data: np.ndarray, degree: int = 2) -> np.ndarray:
        """
        Polynomial detrending.
        
        Args:
            data: Input time series
            degree: Polynomial degree (default: 2 for quadratic)
            
        Returns:
            Detrended data
        """
        x = np.arange(len(data))
        coeffs = np.polyfit(x, data, degree)
        trend = np.polyval(coeffs, x)
        return data - trend
    
    @staticmethod
    def hp_filter(data: np.ndarray, lambda_param: float = 1600) -> Tuple[np.ndarray, np.ndarray]:
        """
        Hodrick-Prescott filter for trend-cycle decomposition.
        
        The HP filter minimizes:
        sum((y_t - trend_t)^2) + lambda * sum((trend_{t+1} - 2*trend_t + trend_{t-1})^2)
        
        Args:
            data: Input time series
            lambda_param: Smoothing parameter
                - 100: Annual data
                - 1600: Quarterly data (default, Hodrick-Prescott recommendation)
                - 14400: Monthly data
                - 6.25: Daily financial data (Ravn-Uhlig recommendation)
                
        Returns:
            Tuple of (detrended_data, trend)
        """
        n = len(data)
        
        # Construct second difference matrix
        I = sparse.eye(n)
        D2 = sparse.diags([1, -2, 1], [0, 1, 2], shape=(n-2, n))
        
        # Solve: (I + lambda * D2' * D2) * trend = data
        A = I + lambda_param * D2.T @ D2
        trend = spsolve(A, data)
        
        # Detrended data (cycle component)
        cycle = data - trend
        
        return cycle, trend
    
    @staticmethod
    def zero_lag_ma(data: np.ndarray, period: int = 50) -> Tuple[np.ndarray, np.ndarray]:
        """
        Zero-lag moving average detrending.
        Uses a centered moving average to avoid phase shift.
        
        Args:
            data: Input time series
            period: Moving average period
            
        Returns:
            Tuple of (detrended_data, trend)
        """
        # Use centered moving average
        half_period = period // 2
        
        # Calculate moving average
        kernel = np.ones(period) / period
        ma = np.convolve(data, kernel, mode='same')
        
        # Fix edges using exponential smoothing
        for i in range(half_period):
            ma[i] = np.mean(data[:i+half_period+1])
            ma[-(i+1)] = np.mean(data[-(i+half_period+1):])
        
        trend = ma
        cycle = data - trend
        
        return cycle, trend
    
    @staticmethod
    def adaptive_detrend(data: np.ndarray, 
                        method: str = 'hp',
                        **kwargs) -> Tuple[np.ndarray, np.ndarray]:
        """
        Adaptive detrending that chooses appropriate method and parameters.
        
        Args:
            data: Input time series
            method: Detrending method ('hp', 'linear', 'poly', 'ma')
            **kwargs: Additional parameters for specific methods
            
        Returns:
            Tuple of (detrended_data, trend)
        """
        n = len(data)
        
        # Determine appropriate lambda for HP filter based on data length
        if method == 'hp':
            if 'lambda_param' not in kwargs:
                # Adaptive lambda based on data frequency
                if n < 100:
                    kwargs['lambda_param'] = 100  # Short series
                elif n < 500:
                    kwargs['lambda_param'] = 1600  # Medium series (quarterly equiv)
                else:
                    kwargs['lambda_param'] = 14400  # Long series (monthly equiv)
            
            return Detrending.hp_filter(data, **kwargs)
        
        elif method == 'linear':
            detrended = Detrending.linear_detrend(data)
            trend = data - detrended
            return detrended, trend
        
        elif method == 'poly':
            degree = kwargs.get('degree', 2)
            detrended = Detrending.polynomial_detrend(data, degree)
            trend = data - detrended
            return detrended, trend
        
        elif method == 'ma':
            period = kwargs.get('period', min(50, n // 10))
            return Detrending.zero_lag_ma(data, period)
        
        else:
            raise ValueError(f"Unknown detrending method: {method}")
    
    @staticmethod
    def validate_detrending(original: np.ndarray,
                          detrended: np.ndarray,
                          trend: np.ndarray) -> Dict[str, Any]:
        """
        Validate detrending quality with REALISTIC thresholds for financial data.
        
        Args:
            original: Original data
            detrended: Detrended data
            trend: Extracted trend
            
        Returns:
            Dictionary with validation metrics
        """
        # Reconstruction check
        reconstructed = detrended + trend
        reconstruction_error = np.mean(np.abs(original - reconstructed))
        
        # Detrended statistics
        detrended_mean = np.abs(np.mean(detrended))
        detrended_std = np.std(detrended)
        original_std = np.std(original)
        
        # Stationarity check
        mid = len(detrended) // 2
        mean_first_half = np.mean(detrended[:mid])
        mean_second_half = np.mean(detrended[mid:])
        mean_difference = np.abs(mean_first_half - mean_second_half)
        
        # Variance reduction
        variance_reduction = 1.0 - (detrended_std / original_std)
        
        # REALISTIC thresholds for financial data
        price_range = np.ptp(original)  # peak-to-peak
        
        # Allow reconstruction error up to 1% of price range
        reconstruction_ok = reconstruction_error < (price_range * 0.01)
        
        # Allow detrended mean up to 0.5% of detrended std (nearly zero is unrealistic)
        mean_ok = detrended_mean < (detrended_std * 0.005)
        
        # Require at least 5% variance reduction (trend should remove SOME variance)
        variance_ok = variance_reduction > 0.05
        
        # Stationarity: mean difference should be small relative to std
        stationarity_ok = mean_difference < (detrended_std * 0.1)
        
        is_valid = reconstruction_ok and mean_ok and variance_ok and stationarity_ok
        
        return {
            'is_valid': is_valid,
            'reconstruction_error': reconstruction_error,
            'reconstruction_ok': reconstruction_ok,
            'detrended_mean': detrended_mean,
            'mean_ok': mean_ok,
            'detrended_std': detrended_std,
            'original_std': original_std,
            'variance_reduction': variance_reduction,
            'variance_ok': variance_ok,
            'stationarity_ok': stationarity_ok,
            'mean_difference': mean_difference
        }
    
    @staticmethod
    def denoise(detrended: np.ndarray,
               method: str = 'butterworth',
               cutoff_bars: int = 10,
               **kwargs) -> np.ndarray:
        """
        Gentle denoising to remove high-frequency noise after detrending.
        
        Removes bar-to-bar jitter (< cutoff_bars) while preserving 
        genuine cycles (>= min_cycle_length).
        
        Args:
            detrended: Detrended time series
            method: 'butterworth', 'ma', or 'reconstruct'
            cutoff_bars: Remove cycles shorter than this (default 10)
            **kwargs: Additional method-specific parameters
            
        Returns:
            Denoised time series
        """
        if method == 'butterworth':
            order = kwargs.get('order', 2)
            
            # Butterworth low-pass filter
            fs = 1.0  # 1 sample per bar
            cutoff_freq = 1.0 / cutoff_bars
            nyquist = fs / 2
            Wn = cutoff_freq / nyquist
            
            # Design filter (SOS format for stability)
            sos = signal.butter(order, Wn, btype='low', output='sos', fs=fs)
            
            # Apply zero-phase filter
            denoised = signal.sosfiltfilt(sos, detrended)
            
            return denoised
            
        elif method == 'ma':
            # Simple moving average
            window = kwargs.get('window', min(5, cutoff_bars // 2))
            from scipy.ndimage import uniform_filter1d
            return uniform_filter1d(detrended, size=window, mode='nearest')
            
        else:
            # No denoising
            return detrended

