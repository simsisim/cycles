"""
Cycle detector using FFT-based spectral analysis.
Detects dominant cycles in price data.
"""

import numpy as np
import pandas as pd
from scipy import signal
from typing import List, Dict, Tuple, Optional


class CycleDetector:
    """Detects cycles in price data using FFT/periodogram analysis."""
    
    def __init__(self, min_length: int = 20, max_length: int = 500):
        """
        Initialize cycle detector.
        
        Args:
            min_length: Minimum cycle length in bars
            max_length: Maximum cycle length in bars
        """
        self.min_length = min_length
        self.max_length = max_length
    
    def detect_cycles(self, close_prices: np.ndarray, 
                     top_n: int = 20) -> Tuple[List[Dict], np.ndarray, np.ndarray]:
        """
        Detect cycles in price data.
        
        Args:
            close_prices: Array of closing prices
            top_n: Number of top cycles to return
            
        Returns:
            Tuple of (cycles_list, frequencies, power_spectrum)
        """
        # Detrend the data
        detrended = signal.detrend(close_prices)
        
        # Compute periodogram
        frequencies, power = signal.periodogram(detrended, scaling='spectrum')
        
        # Convert frequencies to cycle lengths (periods)
        # Avoid division by zero
        with np.errstate(divide='ignore', invalid='ignore'):
            periods = 1.0 / frequencies
            periods = np.where(np.isinf(periods), 0, periods)
        
        # Filter to valid range
        valid_mask = (periods >= self.min_length) & (periods <= self.max_length)
        valid_periods = periods[valid_mask]
        valid_power = power[valid_mask]
        
        # Find peaks in the spectrum
        peak_indices, properties = signal.find_peaks(
            valid_power,
            prominence=valid_power.std() * 0.5,
            distance=5
        )
        
        # Get top N peaks by power
        if len(peak_indices) > 0:
            peak_power = valid_power[peak_indices]
            peak_periods = valid_periods[peak_indices]
            
            # Sort by power
            sorted_indices = np.argsort(peak_power)[::-1][:top_n]
            
            cycles = []
            for idx in sorted_indices:
                peak_idx = peak_indices[idx]
                
                # Calculate cycle properties
                cycle_length = int(round(peak_periods[idx]))
                cycle_power = peak_power[idx]
                
                # Calculate amplitude (rough estimate)
                amplitude = np.sqrt(2 * cycle_power) * close_prices.std()
                
                # Calculate strength (normalized power)
                strength = cycle_power / valid_power.max()
                
                # Calculate phase (using Hilbert transform)
                phase = self._calculate_phase(close_prices, cycle_length)
                
                # Determine status
                status = self._determine_status(strength, 0)  # Bartels will be calculated separately
                
                cycles.append({
                    'length': cycle_length,
                    'amplitude': float(amplitude),
                    'strength': float(strength),
                    'power': float(cycle_power),
                    'phase': float(phase),
                    'status': status,
                    'bartels': 0.0  # Placeholder, to be calculated
                })
        else:
            cycles = []
        
        return cycles, frequencies, power
    
    def _calculate_phase(self, prices: np.ndarray, cycle_length: int) -> float:
        """
        Calculate current phase of a cycle.
        
        Args:
            prices: Price array
            cycle_length: Cycle length in bars
            
        Returns:
            Phase in degrees (0-360)
        """
        if len(prices) < cycle_length:
            return 0.0
        
        # Use Hilbert transform to estimate phase
        try:
            analytic_signal = signal.hilbert(prices[-cycle_length*2:])
            phase = np.angle(analytic_signal[-1])
            # Convert to degrees
            phase_degrees = (np.degrees(phase) + 360) % 360
            return phase_degrees
        except:
            return 0.0
    
    def _determine_status(self, strength: float, bartels: float) -> str:
        """
        Determine cycle status based on strength and Bartels significance.
        
        Args:
            strength: Cycle strength (0-1)
            bartels: Bartels significance (0-100)
            
        Returns:
            Status string
        """
        if bartels > 80:
            return "Very Strong"
        elif bartels > 60:
            return "Strong"
        elif bartels > 40:
            return "Moderate"
        elif strength > 0.7:
            return "Active"
        elif strength > 0.4:
            return "Weak"
        else:
            return "Very Weak"
    
    def extract_cycle_component(self, prices: np.ndarray, cycle_length: int) -> np.ndarray:
        """
        Extract a specific cycle component from price data.
        
        Args:
            prices: Price array
            cycle_length: Cycle length to extract
            
        Returns:
            Extracted cycle component
        """
        # Use bandpass filter centered on the cycle frequency
        fs = 1.0  # Sampling frequency (1 bar per unit)
        center_freq = 1.0 / cycle_length
        width = center_freq * 0.2  # 20% bandwidth
        
        low_freq = max(center_freq - width, 0.001)
        high_freq = min(center_freq + width, 0.499)
        
        # Design bandpass filter
        sos = signal.butter(4, [low_freq, high_freq], btype='band', output='sos', fs=fs)
        
        # Apply filter
        filtered = signal.sosfiltfilt(sos, prices)
        
        return filtered
    
    def forecast_cycle(self, prices: np.ndarray, cycle_length: int, 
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
        # Extract the cycle component
        cycle_component = self.extract_cycle_component(prices, cycle_length)
        
        # Fit a sine wave to the recent cycle data
        recent_data = cycle_component[-cycle_length*2:]
        
        # Estimate amplitude and phase
        amplitude = recent_data.std() * np.sqrt(2)
        
        # Use FFT to estimate phase
        fft_result = np.fft.rfft(recent_data)
        # Find the dominant frequency
        freq_idx = np.argmax(np.abs(fft_result[1:])) + 1
        phase = np.angle(fft_result[freq_idx])
        
        # Generate forecast
        t = np.arange(len(prices), len(prices) + forecast_bars)
        omega = 2 * np.pi / cycle_length
        forecast = amplitude * np.sin(omega * t + phase)
        
        return forecast
