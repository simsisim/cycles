"""
Goertzel algorithm (GDFT) for cycle detection.
More robust than FFT for noisy financial data.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from scipy import signal as scipy_signal


class GoertzelGDFT:
    """
    Goertzel Discrete Fourier Transform for efficient single-frequency detection.
    Optimized for detecting specific cycle lengths in noisy financial data.
    """
    
    @staticmethod
    def goertzel_magnitude(data: np.ndarray, target_freq: float) -> float:
        """
        Calculate magnitude at a specific frequency using Goertzel algorithm.

        Generalized DFT (GDFT): evaluates at arbitrary frequencies, not just FFT bins.

        Args:
            data: Input time series
            target_freq: Target frequency (cycles per sample, 0-0.5)

        Returns:
            Magnitude at target frequency
        """
        n = len(data)

        # CRITICAL: Use target_freq directly for GDFT (don't round to FFT bins)
        omega = 2.0 * np.pi * target_freq
        coeff = 2.0 * np.cos(omega)

        # Initialize
        q0 = 0.0
        q1 = 0.0
        q2 = 0.0

        # Process samples (iterate over all N samples)
        for sample in data:
            q0 = coeff * q1 - q2 + sample
            q2 = q1
            q1 = q0

        # Calculate magnitude
        real = q1 - q2 * np.cos(omega)
        imag = q2 * np.sin(omega)
        magnitude = np.sqrt(real**2 + imag**2)

        return magnitude
    
    @staticmethod
    def goertzel_power(data: np.ndarray, target_freq: float) -> float:
        """
        Calculate power at a specific frequency.
        
        Args:
            data: Input time series
            target_freq: Target frequency
            
        Returns:
            Power at target frequency
        """
        magnitude = GoertzelGDFT.goertzel_magnitude(data, target_freq)
        return magnitude ** 2
    
    @staticmethod
    def goertzel_phase(data: np.ndarray, target_freq: float) -> float:
        """
        Calculate phase at a specific frequency.

        Generalized DFT (GDFT): evaluates at arbitrary frequencies, not just FFT bins.

        Args:
            data: Input time series
            target_freq: Target frequency

        Returns:
            Phase in degrees (0-360)
        """
        n = len(data)

        # CRITICAL: Use target_freq directly for GDFT (don't round to FFT bins)
        omega = 2.0 * np.pi * target_freq
        coeff = 2.0 * np.cos(omega)

        # Initialize
        q0 = 0.0
        q1 = 0.0
        q2 = 0.0

        # Process samples (iterate over all N samples)
        for sample in data:
            q0 = coeff * q1 - q2 + sample
            q2 = q1
            q1 = q0

        # Calculate phase
        real = q1 - q2 * np.cos(omega)
        imag = q2 * np.sin(omega)
        phase_rad = np.arctan2(imag, real)
        phase_deg = (np.degrees(phase_rad) + 360) % 360

        return phase_deg
    
    @staticmethod
    def scan_spectrum(data: np.ndarray,
                     min_period: int = 20,
                     max_period: int = 500,
                     step: int = 1,
                     return_power: bool = False,
                     window: Optional[str] = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Scan frequency spectrum using GDFT.

        Uses actual data length for normalization since Goertzel
        processes the entire dataset.

        Args:
            data: Input time series (should be detrended)
            min_period: Minimum period to scan
            max_period: Maximum period to scan
            step: Step size between periods
            return_power: If True, return normalized power instead of amplitude
                         (for spectrum visualization matching TimingSolution's "energy")
            window: Window function to reduce spectral leakage
                   ('hann', 'hamming', 'blackman', or None for rectangular)

        Returns:
            Tuple of (periods, amplitudes_or_power, phases)
            - If return_power=False: returns amplitudes (for cycle detection)
            - If return_power=True: returns normalized power (for spectrum plots)
        """
        # Apply window function to reduce spectral leakage (sharper peaks)
        if window == 'hann':
            w = np.hanning(len(data))
        elif window == 'hamming':
            w = np.hamming(len(data))
        elif window == 'blackman':
            w = np.blackman(len(data))
        else:
            w = np.ones(len(data))  # Rectangular (no window)

        # Apply window
        windowed_data = data * w

        # Calculate window normalization factors
        # Coherent gain (for amplitude): sum(w) / N = mean(w)
        # Energy gain (for power): sqrt(sum(w^2) / N)
        coherent_gain = np.mean(w)  # Use for amplitude normalization
        energy_gain = np.sqrt(np.sum(w ** 2) / len(w))  # Use for power normalization

        periods_list = []
        values = []  # Either amplitudes or power
        phases = []

        # Use ACTUAL data length for normalization
        sample_size = len(data)

        for period in range(min_period, max_period + 1, step):
            # Convert period to frequency
            freq = 1.0 / period

            # Calculate magnitude and phase on windowed data
            magnitude = GoertzelGDFT.goertzel_magnitude(windowed_data, freq)
            phase = GoertzelGDFT.goertzel_phase(windowed_data, freq)

            if return_power:
                # For power spectrum: normalize by energy gain
                if window is not None:
                    magnitude = magnitude / energy_gain

                # Return normalized power spectrum (matches scipy.periodogram with scaling='spectrum')
                # For Goertzel: magnitude ≈ N*A/2 for sine of amplitude A
                # Power = magnitude^2, so power/N^2 gives A^2/4
                # Multiply by 2 for single-sided spectrum: 2*power/N^2 = A^2/2
                power = magnitude ** 2
                normalized_power = (power / (sample_size ** 2)) * 2
                values.append(normalized_power)
            else:
                # For amplitude: normalize by coherent gain (CRITICAL FIX!)
                if window is not None:
                    magnitude = magnitude / coherent_gain

                # Return amplitude (for cycle detection and Bartels test)
                # For Goertzel: magnitude ≈ N*A/2, so A = 2*magnitude/N
                amplitude = 2.0 * magnitude / sample_size
                values.append(amplitude)

            periods_list.append(period)
            phases.append(phase)

        return np.array(periods_list), np.array(values), np.array(phases)

    @staticmethod
    def smooth_spectrum(spectrum_values: np.ndarray,
                       method: str = 'savgol',
                       window_size: Optional[int] = None,
                       **kwargs) -> np.ndarray:
        """
        Smooth the spectrum (amplitude or power) to reduce noise and make peaks more visible.

        Args:
            spectrum_values: Array of spectrum values (amplitudes or power)
            method: Smoothing method ('savgol', 'gaussian', 'moving_avg', 'median')
            window_size: Window size for smoothing (auto-calculated if None)
            **kwargs: Additional arguments for the smoothing method
                     - poly_order: Polynomial order for Savitzky-Golay (default: 3)
                     - sigma: Standard deviation for Gaussian (default: auto)

        Returns:
            Smoothed spectrum array
        """
        if len(spectrum_values) < 5:
            return spectrum_values

        # Auto-calculate window size if not provided
        if window_size is None:
            # Use 5% of data length, minimum 5, maximum 51, must be odd
            window_size = min(51, max(5, int(len(spectrum_values) * 0.05)))
            if window_size % 2 == 0:
                window_size += 1

        # Ensure window size is odd and valid
        if window_size % 2 == 0:
            window_size += 1
        window_size = min(window_size, len(spectrum_values))
        if window_size < 3:
            return spectrum_values

        if method == 'savgol':
            # Savitzky-Golay filter - preserves peaks well
            poly_order = kwargs.get('poly_order', 3)
            poly_order = min(poly_order, window_size - 1)
            try:
                smoothed = scipy_signal.savgol_filter(spectrum_values, window_size, poly_order)
            except:
                # Fallback to moving average if savgol fails
                smoothed = np.convolve(spectrum_values, np.ones(window_size)/window_size, mode='same')

        elif method == 'gaussian':
            # Gaussian smoothing
            sigma = kwargs.get('sigma', window_size / 6)
            smoothed = scipy_signal.gaussian(window_size, sigma)
            smoothed = smoothed / smoothed.sum()
            smoothed = np.convolve(spectrum_values, smoothed, mode='same')

        elif method == 'moving_avg':
            # Simple moving average
            smoothed = np.convolve(spectrum_values, np.ones(window_size)/window_size, mode='same')

        elif method == 'median':
            # Median filter - good for removing outliers
            smoothed = scipy_signal.medfilt(spectrum_values, kernel_size=window_size)

        else:
            raise ValueError(f"Unknown smoothing method: {method}")

        # Ensure no negative values
        smoothed = np.maximum(smoothed, 0)

        return smoothed

    @staticmethod
    def calculate_adaptive_prominence(spectrum_values: np.ndarray,
                                     method: str = 'percentile') -> float:
        """
        Calculate adaptive prominence threshold based on spectrum characteristics.

        Args:
            spectrum_values: Array of spectrum values (amplitudes or power)
            method: Method for calculating prominence ('percentile', 'std', 'mad', 'iqr')

        Returns:
            Adaptive prominence threshold
        """
        if len(spectrum_values) == 0:
            return 0.0

        if method == 'percentile':
            # Use percentile approach - more robust to outliers
            # Peaks above 75th percentile are significant
            threshold = np.percentile(spectrum_values, 75) - np.percentile(spectrum_values, 50)
            return max(threshold, spectrum_values.std() * 0.1)

        elif method == 'std':
            # Standard deviation approach
            return spectrum_values.std() * 0.5

        elif method == 'mad':
            # Median Absolute Deviation - very robust
            median = np.median(spectrum_values)
            mad = np.median(np.abs(spectrum_values - median))
            return 1.4826 * mad  # Scale factor for normal distribution

        elif method == 'iqr':
            # Interquartile range
            q75, q25 = np.percentile(spectrum_values, [75, 25])
            iqr = q75 - q25
            return iqr * 0.5

        else:
            return spectrum_values.std() * 0.1

    @staticmethod
    def detect_peaks(periods: np.ndarray,
                    amplitudes: np.ndarray,
                    phases: np.ndarray,
                    prominence_factor: float = 0.01,
                    min_distance: int = 5,
                    use_cycle_strength: bool = False,
                    adaptive_prominence: bool = False,
                    adaptive_method: str = 'percentile') -> List[Dict]:
        """
        Detect peaks in the amplitude spectrum with optional adaptive prominence.

        Matches TradingView behavior by default:
        - Low/no prominence requirement to detect all local maxima
        - Optional cycle strength ranking (amplitude/period)
        - Handles flat plateaus by selecting point with highest cycle strength

        Enhanced with adaptive prominence:
        - Can automatically determine prominence threshold
        - Better peak detection in noisy spectra

        Args:
            periods: Array of periods
            amplitudes: Array of amplitude values
            phases: Array of phase values
            prominence_factor: Prominence threshold (fraction of std). Set to 0 or very low (0.01) for TW behavior
            min_distance: Minimum distance between peaks
            use_cycle_strength: If True, rank by amplitude/period (like TradingView UseCycleStrength)
            adaptive_prominence: If True, automatically calculate prominence threshold
            adaptive_method: Method for adaptive prominence ('percentile', 'std', 'mad', 'iqr')

        Returns:
            List of detected peak dictionaries
        """
        from scipy import signal

        # Calculate prominence threshold
        if adaptive_prominence:
            prominence_threshold = GoertzelGDFT.calculate_adaptive_prominence(
                amplitudes, method=adaptive_method
            )
        elif prominence_factor > 0:
            prominence_threshold = amplitudes.std() * prominence_factor
        else:
            prominence_threshold = None

        # Find peaks
        if prominence_threshold is not None:
            peak_indices, properties = signal.find_peaks(
                amplitudes,
                prominence=prominence_threshold,
                distance=min_distance
            )
        else:
            # No prominence requirement - simple local maxima (TradingView style)
            peak_indices, properties = signal.find_peaks(
                amplitudes,
                distance=min_distance
            )
            # Add fake prominence for compatibility
            properties = {'prominences': np.ones(len(peak_indices))}

        # Handle flat plateaus: if peak has identical amplitude neighbors,
        # select the one with highest cycle strength (lowest period)
        adjusted_peak_indices = []
        for idx in peak_indices:
            peak_amp = amplitudes[idx]

            # Find extent of flat plateau (identical amplitudes within tolerance)
            tolerance = peak_amp * 1e-10  # Very tight tolerance for floating point
            plateau_start = idx
            plateau_end = idx

            # Scan backwards for plateau start
            while plateau_start > 0 and abs(amplitudes[plateau_start - 1] - peak_amp) < tolerance:
                plateau_start -= 1

            # Scan forwards for plateau end
            while plateau_end < len(amplitudes) - 1 and abs(amplitudes[plateau_end + 1] - peak_amp) < tolerance:
                plateau_end += 1

            # If plateau exists (more than 1 point), pick intelligently
            if plateau_end - plateau_start > 0:
                # For very wide flat plateaus (common in financial data),
                # prefer a point from the LEFT third (shorter periods = higher cycle strength)
                # This balances between shortest period and having enough complete cycles

                plateau_width = plateau_end - plateau_start + 1

                if plateau_width > 50:
                    # Very wide plateau: pick from first third (prefer shorter, stronger cycles)
                    # This tends to give periods that have 3+ complete cycles
                    sample_end = plateau_start + plateau_width // 3
                    plateau_sample = range(plateau_start, sample_end)
                else:
                    # Narrow/medium plateau: use all points
                    plateau_sample = range(plateau_start, plateau_end + 1)

                # Pick highest cycle strength from sample
                cycle_strengths = [amplitudes[i] / periods[i] for i in plateau_sample]
                best_idx = plateau_sample[np.argmax(cycle_strengths)]
                adjusted_peak_indices.append(best_idx)
            else:
                # No plateau, use original peak
                adjusted_peak_indices.append(idx)

        peak_indices = np.array(adjusted_peak_indices)

        peaks = []
        for i, idx in enumerate(peak_indices):
            period = int(periods[idx])
            amplitude = float(amplitudes[idx])
            
            # Calculate cycle strength if requested (TradingView: amplitude/length)
            if use_cycle_strength and period > 0:
                strength = amplitude / period
            else:
                strength = amplitude
            
            peaks.append({
                'period': period,
                'amplitude': amplitude,
                'power': float(amplitude ** 2 / 2),
                'phase': float(phases[idx]),
                'prominence': float(properties['prominences'][i]) if 'prominences' in properties else 1.0,
                'strength': strength  # Used for sorting
            })
        
        # Sort by strength (either amplitude or amplitude/period)
        peaks.sort(key=lambda x: x['strength'], reverse=True)
        
        return peaks
    
    @staticmethod
    def calculate_amplitude(data: np.ndarray, power: float, sample_size: int) -> float:
        """
        Calculate amplitude with proper 2/N normalization.
        
        For a sine wave of amplitude A in N samples:
        - Raw Goertzel magnitude ≈ N*A/2
        - To get A: amplitude = 2*magnitude/N
        
        Args:
            data: Not used, kept for compatibility
            power: Power from Goertzel (magnitude^2)
            sample_size: Number of samples in data (len(data))
            
        Returns:
            Normalized amplitude
        """
        magnitude = np.sqrt(power)
        amplitude = 2.0 * magnitude / sample_size
        return amplitude
    
    @staticmethod
    def full_analysis(data: np.ndarray,
                     min_period: int = 20,
                     max_period: int = 500,
                     top_n: int = 100,
                     use_cycle_strength: bool = True,
                     prominence_factor: float = 0.01,
                     smooth_spectrum: bool = False,
                     smoothing_method: str = 'savgol',
                     smoothing_window: Optional[int] = None,
                     adaptive_prominence: bool = False,
                     adaptive_method: str = 'percentile',
                     spectrum_window: Optional[str] = None) -> List[Dict]:
        """
        Complete GDFT analysis: scan spectrum and detect cycles.

        Matches TradingView Goertzel behavior by default:
        - Detects many cycles (low prominence)
        - Uses cycle strength for ranking
        - Returns top_n after detection

        Enhanced features:
        - Optional spectrum smoothing for clearer peaks
        - Adaptive prominence calculation
        - Window functions to reduce spectral leakage (sharper peaks)

        Args:
            data: Input time series
            min_period: Minimum cycle period
            max_period: Maximum cycle period
            top_n: Number of top cycles to return (default 100 to match TW)
            use_cycle_strength: Use amplitude/period for ranking (TradingView default)
            prominence_factor: Peak prominence threshold (0.01 = very permissive, like TW)
            smooth_spectrum: Apply smoothing to spectrum before peak detection
            smoothing_method: Smoothing method ('savgol', 'gaussian', 'moving_avg', 'median')
            smoothing_window: Window size for smoothing (auto if None)
            adaptive_prominence: Use adaptive prominence calculation
            adaptive_method: Method for adaptive prominence ('percentile', 'std', 'mad', 'iqr')
            spectrum_window: Window function for spectrum ('hann', 'hamming', 'blackman', or None)
                           Reduces spectral leakage for sharper peaks (recommended: 'hann')

        Returns:
            List of detected cycles with period, amplitude, power, phase, strength
        """
        # Scan spectrum (now returns amplitudes)
        periods, amplitudes, phases = GoertzelGDFT.scan_spectrum(
            data, min_period, max_period, window=spectrum_window
        )

        # Optionally smooth the spectrum
        if smooth_spectrum:
            amplitudes = GoertzelGDFT.smooth_spectrum(
                amplitudes,
                method=smoothing_method,
                window_size=smoothing_window
            )

        # Detect peaks with enhanced settings
        peaks = GoertzelGDFT.detect_peaks(
            periods, amplitudes, phases,
            prominence_factor=prominence_factor,
            use_cycle_strength=use_cycle_strength,
            adaptive_prominence=adaptive_prominence,
            adaptive_method=adaptive_method
        )
        
        # Create cycle objects (amplitude is already in peaks)
        cycles = []
        for peak in peaks[:top_n]:
            cycles.append({
                'length': peak['period'],
                'amplitude': peak['amplitude'],
                'power': peak['power'],
                'phase': peak['phase'],
                'prominence': peak['prominence']
            })
        
        return cycles
    
    @staticmethod
    def refine_phase(data: np.ndarray, 
                    period: int,
                    window_fraction: float = 0.3) -> float:
        """
        Refine phase calculation using recent data only.
        
        As per whitepaper: use shorter subset at end for current phase status,
        not averaged over full dataset.
        
        Args:
            data: Input time series
            period: Cycle period
            window_fraction: Fraction of data to use (from end)
            
        Returns:
            Refined phase at data end
        """
        n = len(data)
        window_size = max(period * 2, int(n * window_fraction))
        window_size = min(window_size, n)
        
        # Use recent data
        recent_data = data[-window_size:]
        
        # Calculate frequency
        freq = 1.0 / period
        
        # Get phase from recent data
        phase = GoertzelGDFT.goertzel_phase(recent_data, freq)
        
        return phase
