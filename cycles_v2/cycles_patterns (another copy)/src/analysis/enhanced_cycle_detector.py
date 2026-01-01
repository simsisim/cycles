"""
Enhanced cycle detector using whitepaper methodology.
Integrates: HP-filter detrending, GDFT, enhanced Bartels test, cycle strength ranking.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional

from .detrending import Detrending
from .goertzel import GoertzelGDFT
from .bartels_test import EnhancedBartelsTest


class EnhancedCycleDetector:
    """
    Enhanced cycle detector following CycleScanner whitepaper methodology.
    
    Four-step process:
    1. Detrending (HP-filter)
    2. Cycle Detection (GDFT/Goertzel)
    3. Validation (Bartels + dual validation)
    4. Ranking (Cycle Strength = Amplitude/Length)
    """
    
    def __init__(self,
                 min_length: int = 20,
                 max_length: int = 500,
                 detrend_method: str = 'hp',
                 lambda_param: Optional[float] = None,
                 hp_boosts: Optional[int] = None,
                 hamilton_h: Optional[int] = None,
                 hamilton_p: int = 4,
                 bartels_threshold: float = 30.0,
                 use_dual_validation: bool = True,
                 use_windowed_bartels: bool = True,
                 use_bandpass_bartels: bool = True,
                 market_mode: bool = True,
                 enable_denoise: bool = False,
                 denoise_method: str = 'butterworth',
                 denoise_cutoff: int = 10,
                 adaptive_prominence: bool = False,
                 adaptive_prominence_method: str = 'percentile',
                 spectrum_window: Optional[str] = 'hann'):
        """
        Initialize enhanced cycle detector.

        Args:
            min_length: Minimum cycle length in bars
            max_length: Maximum cycle length in bars
            detrend_method: Detrending method ('hp', 'linear', 'poly', 'ma', 'hamilton')
            lambda_param: HP-filter lambda (None for adaptive)
            hp_boosts: HP-filter boosting iterations (None for adaptive, 1=standard, 4-8=boosted)
            hamilton_h: Hamilton filter forecast horizon (None for adaptive)
            hamilton_p: Hamilton filter lag count (default: 4)
            bartels_threshold: Bartels genuineness threshold (%, default: 30 for market_mode)
            use_dual_validation: Use dual validation (Bartels + autocorr)
            use_windowed_bartels: Use windowed Bartels (whitepaper methodology)
            use_bandpass_bartels: Run Bartels on bandpassed components (RECOMMENDED, default: True)
            market_mode: Use relaxed thresholds for financial markets (default: True)
            enable_denoise: Enable post-detrend noise filtering
            denoise_method: Denoising method ('butterworth', 'ma')
            denoise_cutoff: Remove cycles shorter than this (bars)
            adaptive_prominence: Use adaptive prominence calculation for peak detection
            adaptive_prominence_method: Method for adaptive prominence ('percentile', 'std', 'mad', 'iqr')
            spectrum_window: Window function for spectrum ('hann', 'hamming', 'blackman', None)
                           Reduces spectral leakage for sharper peaks (default: 'hann')
        """
        self.min_length = min_length
        self.max_length = max_length
        self.detrend_method = detrend_method
        self.lambda_param = lambda_param
        self.hp_boosts = hp_boosts
        self.hamilton_h = hamilton_h
        self.hamilton_p = hamilton_p
        self.bartels_threshold = bartels_threshold
        self.use_dual_validation = use_dual_validation
        self.use_windowed_bartels = use_windowed_bartels
        self.use_bandpass_bartels = use_bandpass_bartels
        self.market_mode = market_mode
        self.enable_denoise = enable_denoise
        self.denoise_method = denoise_method
        self.denoise_cutoff = denoise_cutoff
        self.adaptive_prominence = adaptive_prominence
        self.adaptive_prominence_method = adaptive_prominence_method
        self.spectrum_window = spectrum_window
        
        # Validate denoise parameters (warning only, not blocking)
        if enable_denoise and denoise_cutoff >= min_length / 2:
            import warnings
            warnings.warn(
                f"Denoise cutoff ({denoise_cutoff}) is close to "
                f"min cycle length ({min_length}). "
                f"This may affect detection of short cycles. "
                f"Consider using cutoff < {min_length // 2}"
            )
    
    def detect_cycles(self,
                     close_prices: np.ndarray,
                     top_n: int = 20,
                     return_diagnostics: bool = False,
                     return_all_cycles: bool = False) -> Tuple[List[Dict], Optional[Dict]]:
        """
        Detect cycles using complete whitepaper methodology.
        
        Args:
            close_prices: Array of closing prices
            top_n: Number of top cycles to return
            return_diagnostics: Return diagnostic information
            return_all_cycles: Return all cycles including filtered ones (marked as weak)
            
        Returns:
            Tuple of (cycles_list, diagnostics_dict)
        """
        diagnostics = {} if return_diagnostics else None
        
        # STEP 1: DETRENDING
        detrend_kwargs = {}

        # Only pass relevant parameters for each method
        if self.detrend_method == 'hp':
            if self.lambda_param is not None:
                detrend_kwargs['lambda_param'] = self.lambda_param
            if self.hp_boosts is not None:
                detrend_kwargs['boosts'] = self.hp_boosts
        elif self.detrend_method == 'hamilton':
            if self.hamilton_h is not None:
                detrend_kwargs['h'] = self.hamilton_h
            if self.hamilton_p is not None:
                detrend_kwargs['p'] = self.hamilton_p

        detrended, trend = Detrending.adaptive_detrend(
            close_prices,
            method=self.detrend_method,
            **detrend_kwargs
        )
        
        if return_diagnostics:
            validation = Detrending.validate_detrending(close_prices, detrended, trend)
            diagnostics['detrending'] = validation
            diagnostics['trend'] = trend
            diagnostics['detrended_raw'] = detrended  # Before denoising
        
        # STEP 1.5: OPTIONAL DENOISING
        if self.enable_denoise:
            detrended_before = detrended.copy()  # Save for comparison
            detrended = Detrending.denoise(
                detrended,
                method=self.denoise_method,
                cutoff_bars=self.denoise_cutoff
            )
            if return_diagnostics:
                diagnostics['denoised'] = True
                diagnostics['denoise_method'] = self.denoise_method
                diagnostics['denoise_cutoff'] = self.denoise_cutoff
                # Show actual effect
                std_before = np.std(detrended_before)
                std_after = np.std(detrended)
                diagnostics['std_reduction_pct'] = ((std_before - std_after) / std_before) * 100

        # CRITICAL: Do NOT variance-normalize here!
        # Cycle amplitudes must remain in real detrended units for ranking/comparison.
        # Variance normalization is ONLY applied in get_spectrum_data() for display.

        if return_diagnostics:
            diagnostics['detrended'] = detrended  # Final (possibly denoised), in real units

        # STEP 2: CYCLE DETECTION (GDFT) - uses TRUE amplitudes
        cycles = GoertzelGDFT.full_analysis(
            detrended,
            min_period=self.min_length,
            max_period=self.max_length,
            top_n=top_n * 5,  # Get 5x more for filtering (TradingView gets hundreds)
            use_cycle_strength=True,  # TradingView default
            prominence_factor=0.01,  # Very permissive, like TradingView (ignored if adaptive)
            adaptive_prominence=self.adaptive_prominence,
            adaptive_method=self.adaptive_prominence_method,
            spectrum_window=self.spectrum_window  # Hann window for sharper peaks
        )
        
        # Calculate strength for each cycle
        for cycle in cycles:
            amplitude = cycle['amplitude']
            length = cycle['length']
            cycle['strength'] = amplitude / length if length > 0 else 0

        # Calculate percentile-based strength category (Strn: 1-5)
        if cycles:
            raw_strengths = np.array([c['strength'] for c in cycles])
            # Dynamic percentile categorization (quintiles)
            percentiles = np.percentile(raw_strengths, [20, 40, 60, 80])
            categories = np.digitize(raw_strengths, percentiles) + 1
            categories = np.clip(categories, 1, 5)  # Ensure 1-5 range

            for i, cycle in enumerate(cycles):
                cycle['strn'] = int(categories[i])

        # Calculate stability (correlation between theoretical and filtered components)
        from scipy import signal as scipy_signal
        for cycle in cycles:
            try:
                T = cycle['length']
                omega = 2 * np.pi / T
                t = np.arange(len(detrended))

                # Theoretical sine component
                A_fit = cycle['amplitude']
                phase_rad = np.radians(cycle.get('phase', 0))
                theoretical = A_fit * np.sin(omega * t + phase_rad)

                # Filtered component (wider bandpass to match display)
                center_freq = 1.0 / T
                width = center_freq * 0.5  # ±50% bandwidth
                low_freq = max(center_freq - width, 0.001)
                high_freq = min(center_freq + width, 0.499)

                b, a = scipy_signal.butter(2, [low_freq, high_freq], btype='bandpass', fs=1.0)
                filtered = scipy_signal.filtfilt(b, a, detrended)

                # Calculate stability (phase-robust variance ratio method)
                # This is more forgiving of phase shifts than strict correlation
                if len(filtered) > 0 and np.std(filtered) > 0 and np.std(theoretical) > 0:
                    error = filtered - theoretical
                    var_error = np.var(error)
                    var_signal = np.var(filtered)

                    if var_signal > 0:
                        ratio = var_error / var_signal
                        # Variance ratio stability: 1 / (1 + error_ratio)
                        # More robust to phase shifts than zero-lag correlation
                        cycle['stab'] = float(np.clip(1.0 / (1.0 + ratio), 0.0, 1.0))
                    else:
                        cycle['stab'] = 0.0
                else:
                    cycle['stab'] = 0.0
            except Exception as e:
                cycle['stab'] = 0.0

        # Refine phase using recent data
        for cycle in cycles:
            cycle['phase'] = GoertzelGDFT.refine_phase(
                detrended,
                cycle['length']
            )
        
        if return_diagnostics:
            diagnostics['raw_cycles_detected'] = len(cycles)
        
        # STEP 3: VALIDATION (Enhanced Bartels + Dual Validation)
        cycles = EnhancedBartelsTest.calculate_all_significances(
            detrended,
            cycles,
            use_dual_validation=self.use_dual_validation,
            use_windowing=self.use_windowed_bartels,
            use_bandpass=self.use_bandpass_bartels,  # CRITICAL FIX: Test on narrowband
            market_mode=self.market_mode  # Relaxed thresholds for markets
        )
        
        # Filter by genuineness
        if self.use_dual_validation:
            genuine_cycles = [c for c in cycles if c.get('is_genuine', False)]
            weak_cycles = [c for c in cycles if not c.get('is_genuine', False)]
        else:
            genuine_cycles = [c for c in cycles if c.get('bartels', 0) > self.bartels_threshold]
            weak_cycles = [c for c in cycles if c.get('bartels', 0) <= self.bartels_threshold]
        
        if return_diagnostics:
            diagnostics['genuine_cycles_count'] = len(genuine_cycles)
            diagnostics['filtered_count'] = len(weak_cycles)
        
        # STEP 4: RANKING (by Cycle Strength)
        ranked_cycles = EnhancedBartelsTest.rank_cycles(genuine_cycles)
        
        # Add status based on strength and Bartels
        for cycle in ranked_cycles:
            cycle['status'] = self._determine_status(
                cycle['strength'],
                cycle.get('bartels', 0)
            )
        
        # If return_all_cycles is True, include weak cycles too (but mark them)
        if return_all_cycles and weak_cycles:
            # Rank weak cycles too
            weak_ranked = EnhancedBartelsTest.rank_cycles(weak_cycles)
            for cycle in weak_ranked:
                cycle['status'] = 'Filtered (Weak)'
                cycle['is_genuine'] = False
            
            # Combine: genuine first, then weak
            all_cycles = ranked_cycles + weak_ranked
            final_cycles = all_cycles[:top_n]
        else:
            # Return top N genuine cycles only
            final_cycles = ranked_cycles[:top_n]
        
        # If no genuine cycles but we have weak ones and return_all_cycles=False,
        # still return a few weak ones so display doesn't break
        if not final_cycles and weak_cycles and not return_all_cycles:
            weak_ranked = EnhancedBartelsTest.rank_cycles(weak_cycles)
            for cycle in weak_ranked[:min(5, len(weak_ranked))]:
                cycle['status'] = 'Weak (Below Threshold)'
            final_cycles = weak_ranked[:min(5, len(weak_ranked))]
        
        if return_diagnostics:
            diagnostics['final_cycles_count'] = len(final_cycles)
        
        return final_cycles, diagnostics
    
    def _determine_status(self, strength: float, bartels: float) -> str:
        """
        Determine cycle status based on strength and Bartels significance.
        
        Args:
            strength: Cycle strength (Amplitude/Length)
            bartels: Bartels significance (0-100)
            
        Returns:
            Status string
        """
        if bartels >= 80:
            if strength > 1.0:
                return "Very Strong"
            else:
                return "Strong"
        elif bartels >= 60:
            if strength > 1.0:
                return "Strong"
            else:
                return "Moderate"
        elif bartels >= self.bartels_threshold:
            if strength > 0.5:
                return "Moderate"
            else:
                return "Weak"
        else:
            return "Very Weak"
    
    def extract_cycle_component(self, 
                               prices: np.ndarray,
                               cycle_length: int,
                               use_gdft: bool = True) -> np.ndarray:
        """
        Extract a specific cycle component from price data.
        
        Args:
            prices: Price array
            cycle_length: Cycle length to extract
            use_gdft: Use GDFT for extraction (alternative: bandpass filter)
            
        Returns:
            Extracted cycle component
        """
        # Detrend first
        detrended, _ = Detrending.adaptive_detrend(prices, method=self.detrend_method)
        
        if use_gdft:
            # Use GDFT to extract
            freq = 1.0 / cycle_length
            magnitude = GoertzelGDFT.goertzel_magnitude(detrended, freq)
            phase_deg = GoertzelGDFT.goertzel_phase(detrended, freq)
            phase_rad = np.radians(phase_deg)
            
            # IMPORTANT: Normalize magnitude to amplitude
            # Raw magnitude ≈ N*A/2, so A = 2*magnitude/N
            amplitude = 2.0 * magnitude / len(detrended)
            
            # Reconstruct sine wave
            t = np.arange(len(prices))
            omega = 2 * np.pi / cycle_length
            cycle = amplitude * np.sin(omega * t + phase_rad)
            
        else:
            # Use bandpass filter
            from scipy import signal
            fs = 1.0
            center_freq = 1.0 / cycle_length
            width = center_freq * 0.2
            
            low_freq = max(center_freq - width, 0.001)
            high_freq = min(center_freq + width, 0.499)
            
            sos = signal.butter(4, [low_freq, high_freq], btype='band', output='sos', fs=fs)
            cycle = signal.sosfiltfilt(sos, detrended)
        
        return cycle
    
    def forecast_cycle(self,
                      prices: np.ndarray,
                      cycle_length: int,
                      forecast_bars: int = 50) -> np.ndarray:
        """
        Forecast a cycle component into the future.
        
        Args:
            prices: Historical price array
            cycle_length: Cycle length
            forecast_bars: Number of bars to forecast
            
        Returns:
            Forecasted cycle values
        """
        # Detrend
        detrended, _ = Detrending.adaptive_detrend(prices, method=self.detrend_method)
        
        # Get amplitude and phase using GDFT on recent data
        recent_window = min(len(detrended), cycle_length * 3)
        recent_data = detrended[-recent_window:]
        
        freq = 1.0 / cycle_length
        magnitude = GoertzelGDFT.goertzel_magnitude(recent_data, freq)
        phase_deg = GoertzelGDFT.goertzel_phase(recent_data, freq)
        phase_rad = np.radians(phase_deg)
        
        # IMPORTANT: Normalize magnitude to amplitude
        # Raw magnitude ≈ N*A/2, so A = 2*magnitude/N
        amplitude = 2.0 * magnitude / len(recent_data)
        
        # Generate forecast
        t = np.arange(len(prices), len(prices) + forecast_bars)
        omega = 2 * np.pi / cycle_length
        forecast = amplitude * np.sin(omega * t + phase_rad)
        
        return forecast
    
    def get_spectrum_data(self,
                         close_prices: np.ndarray,
                         step: int = 1,
                         return_smoothed: bool = False,
                         smoothing_method: str = 'savgol',
                         smoothing_window: Optional[int] = None,
                         use_power: bool = True) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
        """
        Get full spectrum data for visualization with optional smoothing.

        Args:
            close_prices: Price array
            step: Step size for scanning
            return_smoothed: If True, also return smoothed spectrum
            smoothing_method: Smoothing method ('savgol', 'gaussian', 'moving_avg', 'median')
            smoothing_window: Window size for smoothing (auto if None, recommended: 21 for sharp peaks)
            use_power: If True, return power (amplitude²). If False, return amplitude (linear)
                      Power: emphasizes strong peaks. Amplitude: clearer for seeing all peaks

        Returns:
            Tuple of (periods, spectrum_values, smoothed_spectrum_values)
            spectrum_values is either power or amplitude depending on use_power
            smoothed_spectrum_values is None if return_smoothed=False
        """
        # Detrend with same parameters as detect_cycles
        detrend_kwargs = {}
        if self.detrend_method == 'hp':
            if self.lambda_param is not None:
                detrend_kwargs['lambda_param'] = self.lambda_param
            if self.hp_boosts is not None:
                detrend_kwargs['boosts'] = self.hp_boosts
        elif self.detrend_method == 'hamilton':
            if self.hamilton_h is not None:
                detrend_kwargs['h'] = self.hamilton_h
            if self.hamilton_p is not None:
                detrend_kwargs['p'] = self.hamilton_p

        detrended, _ = Detrending.adaptive_detrend(
            close_prices,
            method=self.detrend_method,
            **detrend_kwargs
        )

        # Scan spectrum for DISPLAY (typically with return_power=True)
        # Use the SAME detrended data as cycle detection - no variance normalization
        periods, spectrum_values, _ = GoertzelGDFT.scan_spectrum(
            detrended,  # Use real detrended data (not normalized)
            min_period=self.min_length,
            max_period=self.max_length,
            step=step,
            return_power=use_power,  # User choice: power or amplitude
            window=self.spectrum_window  # Apply tapering for sharper peaks
        )

        # ONLY rescaling for DISPLAY: Normalize spectrum to [0, 1]
        # This is the ONLY normalization - applied to spectral power/amplitude for visualization
        # Does NOT affect cycle amplitudes in the table (those remain in real detrended units)
        if len(spectrum_values) > 0 and np.max(spectrum_values) > 0:
            spectrum_values = spectrum_values / np.max(spectrum_values)

        # Optionally compute smoothed version with narrower window for sharper peaks
        smoothed_spectrum = None
        if return_smoothed:
            # Use narrower window (21) for extreme HP to preserve long-period peaks
            # Auto window (5% of length) can blur long-period humps
            if smoothing_window is None:
                smoothing_window = 21  # Fixed narrow window for sharp peaks

            smoothed_spectrum = GoertzelGDFT.smooth_spectrum(
                spectrum_values,
                method=smoothing_method,
                window_size=smoothing_window
            )

            # CRITICAL: Normalize smoothed spectrum AGAIN to [0, 1]
            # After smoothing, the max might be < 1.0, making the chart flat
            # This ensures the smoothed curve is always visible with peaks at 1.0
            if smoothed_spectrum is not None and len(smoothed_spectrum) > 0:
                max_smooth = np.max(smoothed_spectrum)
                if max_smooth > 0:
                    smoothed_spectrum = smoothed_spectrum / max_smooth

        return periods, spectrum_values, smoothed_spectrum
