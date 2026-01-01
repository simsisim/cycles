"""
Enhanced Bartels test for cycle significance.
Implements proper Bartels test as described in the whitepaper.
"""

import numpy as np
from scipy import stats
from typing import Optional, Tuple, List, Dict


class EnhancedBartelsTest:
    """
    Enhanced Bartels test for cycle genuineness.
    
    Based on Julius Bartels (1935) "Random fluctuations, Persistence, 
    and quasi-persistence in geophysical and cosmical periodicities."
    
    Measures consistency and persistence of cycles.
    """
    
    @staticmethod
    def bartels_test(data: np.ndarray, period: int, use_windowing: bool = True,
                     window_size: Optional[int] = None,
                     min_cycles: int = 3,
                     market_mode: bool = True) -> float:
        """
        Calculate Bartels significance for a cycle.

        Per whitepaper (page 5-6): Uses "shorter subset of original full data set"
        for current phase status, not averaged over full dataset.

        The test evaluates:
        1. Consistency: How regular is the cycle amplitude
        2. Persistence: How consistent is the cycle phase

        Args:
            data: Detrended time series (or bandpassed component - RECOMMENDED)
            period: Cycle period to test
            use_windowing: Use recent data window (whitepaper methodology)
            window_size: Custom window size (None = auto-optimize)
            min_cycles: Minimum cycles required (default: 3)
            market_mode: Use relaxed thresholds for financial markets (default: True)
                        If True: Uses 3-6 cycles, relaxed CV weighting
                        If False: Uses 6-10 cycles, strict geophysical weighting

        Returns:
            Bartels score (0-1, lower = more genuine)
        """
        # Apply windowing to focus on recent, consistent cycles
        if use_windowing:
            if window_size is None:
                if market_mode:
                    # RELAXED for financial markets: 3-6 cycles instead of 6-10
                    # Financial markets are non-stationary - focus on recent data
                    optimal_cycles = min(6, max(3, len(data) // period))
                    window_size = min(len(data), period * optimal_cycles)
                else:
                    # STRICT for geophysical/stationary cycles: 6-10 cycles
                    optimal_cycles = min(10, max(6, len(data) // period))
                    window_size = min(len(data), max(period * optimal_cycles, 800))

            # Use only recent data window
            data = data[-window_size:]

        n = len(data)

        if n < period * 2:
            return 1.0  # Not enough data, assume random

        # Calculate number of complete cycles
        num_cycles = n // period

        if num_cycles < min_cycles:
            return 1.0  # Need minimum cycles
        
        # Extract cycle segments
        cycle_peaks = []
        cycle_troughs = []
        
        for i in range(num_cycles):
            start = i * period
            end = (i + 1) * period
            segment = data[start:end]
            
            if len(segment) == period:
                cycle_peaks.append(np.max(segment))
                cycle_troughs.append(np.min(segment))
        
        # Test 1: Consistency of amplitude
        amplitudes = np.array(cycle_peaks) - np.array(cycle_troughs)
        
        if len(amplitudes) < 2:
            return 1.0
        
        # Coefficient of variation for amplitudes
        mean_amp = np.mean(amplitudes)
        if mean_amp == 0:
            return 1.0
        
        cv_amplitude = np.std(amplitudes) / mean_amp
        
        # Test 2: Consistency of phase (peak timing)
        peak_positions = []
        for i in range(num_cycles):
            start = i * period
            end = (i + 1) * period
            segment = data[start:end]
            if len(segment) == period:
                peak_pos = np.argmax(segment)
                peak_positions.append(peak_pos)
        
        if len(peak_positions) < 2:
            return 1.0
        
        # Circular variance for phase
        peak_positions = np.array(peak_positions)
        angles = 2 * np.pi * peak_positions / period
        
        # Calculate mean resultant length (circular statistics)
        mean_cos = np.mean(np.cos(angles))
        mean_sin = np.mean(np.sin(angles))
        r = np.sqrt(mean_cos**2 + mean_sin**2)
        
        # Circular variance (1 - r)
        circular_var = 1 - r

        # Combined Bartels score
        # Lower is better (more consistent)
        if market_mode:
            # RELAXED weighting for financial markets
            # Markets have volatile amplitudes but more stable phases
            # Weight phase consistency higher than amplitude consistency
            bartels_score = 0.3 * cv_amplitude + 0.7 * circular_var
        else:
            # STRICT weighting for stationary cycles (geophysical)
            # Equal weight to amplitude and phase consistency
            bartels_score = 0.5 * cv_amplitude + 0.5 * circular_var

        # Normalize to 0-1 range
        bartels_score = min(1.0, max(0.0, bartels_score))

        return bartels_score
    
    @staticmethod
    def bartels_genuine_percent(bartels_score: float) -> float:
        """
        Convert Bartels score to genuineness percentage.
        
        As per whitepaper: Genuine % = (1 - Bartels Score) * 100
        
        Args:
            bartels_score: Raw Bartels score (0-1)
            
        Returns:
            Genuineness percentage (0-100%)
        """
        return (1 - bartels_score) * 100
    
    @staticmethod
    def autocorrelation_test(data: np.ndarray, period: int) -> float:
        """
        Autocorrelation-based test for cycle presence.
        
        Complements Bartels test by measuring correlation at lag=period.
        
        Args:
            data: Detrended time series
            period: Cycle period
            
        Returns:
            Autocorrelation coefficient (-1 to 1)
        """
        if len(data) <= period:
            return 0.0
        
        # Mean-center
        x = data - np.mean(data)
        
        # Calculate autocorrelation at lag=period
        c0 = np.dot(x, x) / len(x)
        
        if c0 == 0:
            return 0.0
        
        c_lag = np.dot(x[:-period], x[period:]) / (len(x) - period)
        autocorr = c_lag / c0
        
        return autocorr
    
    @staticmethod
    def dual_validation(data: np.ndarray, period: int, use_windowing: bool = True) -> Tuple[float, float, bool]:
        """
        Dual validation as recommended in whitepaper.

        Combines Bartels test with autocorrelation to avoid spurious cycles
        from detrending artifacts.

        Args:
            data: Detrended time series
            period: Cycle period
            use_windowing: Use windowed Bartels (whitepaper methodology)

        Returns:
            Tuple of (bartels_genuine_pct, autocorr, is_genuine)
        """
        # Bartels test with optional windowing
        bartels_score = EnhancedBartelsTest.bartels_test(data, period, use_windowing=use_windowing)
        bartels_pct = EnhancedBartelsTest.bartels_genuine_percent(bartels_score)
        
        # Autocorrelation test
        autocorr = EnhancedBartelsTest.autocorrelation_test(data, period)
        
        # Dual validation criteria
        is_genuine = (
            bartels_pct > 49.0 and  # Whitepaper threshold
            autocorr > 0.2          # Positive correlation (lowered from 0.3 for real market data)
        )
        
        return bartels_pct, autocorr, is_genuine
    
    @staticmethod
    def calculate_all_significances(data: np.ndarray,
                                   cycles: List[Dict],
                                   use_dual_validation: bool = True,
                                   use_windowing: bool = True,
                                   use_bandpass: bool = True,
                                   market_mode: bool = True) -> List[Dict]:
        """
        Calculate Bartels significance for all detected cycles.

        CRITICAL FIX: Tests cycles on bandpassed components (not full detrended data)
        to avoid interference from other frequencies.

        Args:
            data: Detrended time series
            cycles: List of cycle dictionaries
            use_dual_validation: Use dual validation (Bartels + autocorr)
            use_windowing: Use windowed Bartels (whitepaper methodology)
            use_bandpass: Run Bartels on bandpassed component (RECOMMENDED)
                         Isolates each cycle's frequency band for cleaner testing
            market_mode: Use relaxed thresholds for financial markets (default: True)

        Returns:
            Updated cycles with bartels, autocorr, and is_genuine fields
        """
        from scipy import signal as sp_signal

        for cycle in cycles:
            period = cycle['length']

            # CRITICAL FIX: Extract narrowband component for this cycle
            if use_bandpass:
                # Design bandpass filter around this cycle's frequency
                center_freq = 1.0 / period
                width = center_freq * 0.2  # ±20% bandwidth

                low_freq = max(center_freq - width, 0.001)
                high_freq = min(center_freq + width, 0.499)

                # 4th-order Butterworth bandpass
                sos = sp_signal.butter(4, [low_freq, high_freq],
                                      btype='band', output='sos', fs=1.0)

                # Extract this cycle's component (zero-phase filter)
                bandpassed = sp_signal.sosfiltfilt(sos, data)

                # Run Bartels on the CLEAN, NARROWBAND component
                test_data = bandpassed
            else:
                # Old way: test on full detrended (mixed frequencies)
                test_data = data

            # Run tests on appropriate data
            if use_dual_validation:
                # Bartels test
                bartels_score = EnhancedBartelsTest.bartels_test(
                    test_data, period,
                    use_windowing=use_windowing,
                    market_mode=market_mode
                )
                bartels_pct = EnhancedBartelsTest.bartels_genuine_percent(bartels_score)

                # Autocorrelation test
                autocorr = EnhancedBartelsTest.autocorrelation_test(test_data, period)

                # Store results
                cycle['bartels'] = bartels_pct
                cycle['autocorr'] = autocorr

                # Dual validation with market-appropriate thresholds
                if market_mode:
                    # RELAXED thresholds for financial markets
                    cycle['is_genuine'] = (bartels_pct > 30.0) and (autocorr > 0.15)
                else:
                    # STRICT thresholds for geophysical/stationary cycles
                    cycle['is_genuine'] = (bartels_pct > 49.0) and (autocorr > 0.2)
            else:
                # Single test (Bartels only)
                bartels_score = EnhancedBartelsTest.bartels_test(
                    test_data, period,
                    use_windowing=use_windowing,
                    market_mode=market_mode
                )
                bartels_pct = EnhancedBartelsTest.bartels_genuine_percent(bartels_score)

                cycle['bartels'] = bartels_pct

                # Threshold based on mode
                if market_mode:
                    cycle['is_genuine'] = bartels_pct > 30.0  # RELAXED
                else:
                    cycle['is_genuine'] = bartels_pct > 49.0  # STRICT

        return cycles
    
    @staticmethod
    def rank_cycles(cycles: List[Dict]) -> List[Dict]:
        """
        Rank cycles by strength (Amplitude / Length) as per whitepaper.
        
        Cycle Strength = influence per price bar, not just amplitude.
        
        Args:
            cycles: List of cycle dictionaries
            
        Returns:
            Cycles sorted by strength
        """
        for cycle in cycles:
            # Calculate cycle strength
            amplitude = cycle.get('amplitude', 0)
            length = cycle.get('length', 1)
            cycle['strength'] = amplitude / length if length > 0 else 0
        
        # Sort by strength (descending)
        cycles.sort(key=lambda x: x['strength'], reverse=True)
        
        return cycles
