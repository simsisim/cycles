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
    def get_bar_lambda(n_bars: int) -> float:
        """
        Adaptive λ for bar-based trading data (200-2000 bars).

        Returns appropriate smoothing parameter based on data length.

        Args:
            n_bars: Number of bars in the dataset

        Returns:
            Lambda parameter for HP filter
        """
        if n_bars <= 200:
            return 100.0       # Short: annual-like
        elif n_bars <= 500:
            return 1600.0      # Medium series (video's 400 bars)
        elif n_bars <= 1000:
            return 14400.0     # Monthly-like
        else:
            return 25000.0     # Long series (more aggressive smoothing)

    @staticmethod
    def calculate_lambda_from_cutoff(cutoff_period: float) -> float:
        """
        Calculate HP filter lambda for a specific cutoff period.
        
        Formula: lambda = [2 * sin(pi / cutoff)]^-4
        This ensures 50% frequency response gain at the specified period.
        
        Args:
            cutoff_period: Period in bars where 50% of amplitude is passed
            
        Returns:
            Lambda parameter
        """
        if cutoff_period < 2:
            return 1.0
        
        # Standard transfer function inversion
        # H(w) = 1 / [1 + lambda * (2 - 2cos(w))^2] = 0.5
        # lambda = 1 / [4 * (1 - cos(w))^2]
        # Using half-angle identity: 1 - cos(w) = 2*sin^2(w/2)
        # lambda = [2 * sin(w/2)]^-4 where w = 2*pi/cutoff
        
        w = 2 * np.pi / cutoff_period
        lambda_val = (2 * np.sin(w / 2)) ** -4
        
        return float(lambda_val)

    @staticmethod
    def hp_filter(data: np.ndarray,
                  lambda_param: Optional[float] = None,
                  boosts: int = 1) -> Tuple[np.ndarray, np.ndarray]:
        """
        Boosted HP filter with adaptive λ (Phillips & Jin, 2019).

        The HP filter minimizes:
        sum((y_t - trend_t)^2) + lambda * sum((trend_{t+1} - 2*trend_t + trend_{t-1})^2)

        Boosting applies the filter iteratively to residuals, accumulating trends.
        This better extracts long-period cycles that standard HP misses.

        Args:
            data: Input time series
            lambda_param: Smoothing parameter (None = auto-adapt by n_bars)
                - 100: Annual data / short series
                - 1600: Quarterly data (default for 200-500 bars)
                - 14400: Monthly data / long series
                - 25000: Very long series
            boosts: Number of boosting iterations (1=standard HP, 4-8=boosted for long cycles)

        Returns:
            Tuple of (detrended_data, trend)

        Reference:
            Phillips & Jin (2019) "Business Cycles, Trend Elimination, and the HP Filter"
            Video reference: ~ts:602 (boosted HP for long cycles)
        """
        n = len(data)

        # Adaptive lambda if not specified
        if lambda_param is None:
            lambda_param = Detrending.get_bar_lambda(n)

        # Construct second difference matrix (unchanged from standard HP)
        I = sparse.eye(n)
        D2 = sparse.diags([1, -2, 1], [0, 1, 2], shape=(n-2, n))
        A = I + lambda_param * D2.T @ D2

        # BOOSTING LOOP: Iteratively extract trends from residuals
        # Iteration 1: trend₁ from data
        # Iteration 2: trend₂ from residual₁ = data - trend₁
        # ...
        # Final trend = Σ trend_i (accumulated)
        # Final cycle = last residual
        accumulated_trend = 0
        residual = data

        for i in range(boosts):
            # Extract partial trend from current residual
            partial_trend = spsolve(A, residual)

            # Update residual (what remains after removing this trend component)
            residual = residual - partial_trend

            # Accumulate trends
            accumulated_trend = accumulated_trend + partial_trend

        trend = accumulated_trend
        cycle = residual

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
    def hamilton_filter(data: np.ndarray, h: int = 8, p: int = 4) -> Tuple[np.ndarray, np.ndarray]:
        """
        Hamilton's regression-based trend-cycle decomposition.

        As proposed in "Why You Should Never Use the Hodrick-Prescott Filter"
        (Hamilton, 2018, Review of Economics and Statistics).

        The method regresses y[t] on y[t-h], y[t-h-1], ..., y[t-h-p+1]
        and treats the residuals as the cyclical component.

        Advantages over HP filter:
        - No spurious dynamics
        - No end-of-sample problems
        - No arbitrary smoothing parameter
        - Preserves ALL cycle lengths in the data

        Args:
            data: Input time series
            h: Forecast horizon (default: 8 for quarterly data, ~2 years)
               For daily/bar data detecting 200-500 bar cycles, use h=50-100
            p: Number of lags to include (default: 4)

        Returns:
            Tuple of (detrended_data, trend)
        """
        n = len(data)

        # Need at least h+p observations
        if n < h + p:
            raise ValueError(f"Data length ({n}) too short for Hamilton filter with h={h}, p={p}")

        # Build regression dataset for all valid observations
        # For each observation t where we have h+p prior observations
        y_values = []
        X_values = []
        valid_indices = []

        for t in range(h + p, n):
            # y[t] is the value we're predicting
            y_values.append(data[t])

            # X contains y[t-h], y[t-h-1], ..., y[t-h-p+1]
            X_row = [data[t - h - i] for i in range(p)]
            X_values.append(X_row)
            valid_indices.append(t)

        # Convert to arrays
        y_reg = np.array(y_values)
        X_reg = np.array(X_values)

        # Add constant term
        X_reg = np.column_stack([np.ones(len(y_reg)), X_reg])

        # OLS regression to estimate coefficients
        try:
            beta = np.linalg.lstsq(X_reg, y_reg, rcond=None)[0]
        except:
            # Fallback to linear detrend if regression fails
            from scipy import signal
            detrended = signal.detrend(data, type='linear')
            trend = data - detrended
            return detrended, trend

        # Predict trend for all valid observations
        trend = np.zeros(n)
        cycle = np.zeros(n)

        for i, t in enumerate(valid_indices):
            X_current = np.array([1] + [data[t - h - j] for j in range(p)])
            trend[t] = X_current @ beta
            cycle[t] = data[t] - trend[t]

        # Fill initial values (t < h+p) with linear detrend
        initial_end = h + p
        if initial_end > 0:
            from scipy import signal
            initial_detrended = signal.detrend(data[:initial_end], type='linear')
            initial_trend = data[:initial_end] - initial_detrended

            cycle[:initial_end] = initial_detrended
            trend[:initial_end] = initial_trend

        return cycle, trend
    
    @staticmethod
    def adaptive_detrend(data: np.ndarray,
                        method: str = 'hp',
                        **kwargs) -> Tuple[np.ndarray, np.ndarray]:
        """
        Adaptive detrending that chooses appropriate method and parameters.

        Args:
            data: Input time series
            method: Detrending method ('none', 'hp', 'linear', 'poly', 'ma', 'hamilton')
            **kwargs: Additional parameters for specific methods

        Returns:
            Tuple of (detrended_data, trend)
        """
        n = len(data)

        # No detrending - return data as-is with zero trend
        if method == 'none':
            detrended = data.copy()
            trend = np.zeros(n)
            return detrended, trend

        # HP filter with adaptive lambda and boosting
        if method == 'hp':
            # Use adaptive lambda if not specified
            if 'lambda_param' not in kwargs:
                kwargs['lambda_param'] = None  # Will auto-adapt in hp_filter

            # Use adaptive boosting based on data length
            # More data = more potential for long cycles = more boosting needed
            if 'boosts' not in kwargs:
                if n <= 400:
                    kwargs['boosts'] = 2      # Short series: minimal boosting
                elif n <= 1000:
                    kwargs['boosts'] = 4      # Medium series: video logic
                else:
                    kwargs['boosts'] = 6      # Long series: aggressive boosting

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

        elif method == 'hamilton':
            # Hamilton filter with adaptive parameters based on data length
            if 'h' not in kwargs:
                # Adaptive h: for detecting long cycles, use larger h
                if n < 200:
                    kwargs['h'] = 8  # Standard (quarterly equivalent)
                elif n < 1000:
                    kwargs['h'] = 50  # Medium-term cycles
                else:
                    kwargs['h'] = 100  # Long-term cycles

            if 'p' not in kwargs:
                kwargs['p'] = 4  # Standard lag count

            return Detrending.hamilton_filter(data, **kwargs)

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

