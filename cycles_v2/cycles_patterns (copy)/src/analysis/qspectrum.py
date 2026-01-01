"""
Q-Spectrum Analysis with Walk Forward Analysis.

This module implements TimingSolution's Q-Spectrum methodology for validating
cycles using out-of-sample testing to avoid curve-fitting.

Key Features:
- Walk Forward Analysis (WFA): Tests cycles on unseen data
- Harmonic Validation: Confirms cycles by checking for overtones (2x, 3x, 4x)
- FSM (Forecast Stock Memory): Measures cycle "life expectancy"

Reference: TimingSolution Q-Spectrum module
"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from .enhanced_cycle_detector import EnhancedCycleDetector


class QSpectrumAnalyzer:
    """
    Q-Spectrum analyzer that adds Walk Forward Analysis validation
    to cycle detection results.

    This class wraps EnhancedCycleDetector and adds additional validation
    layers to filter out cycles that are merely curve-fitted to the data
    and won't forecast well.
    """

    def __init__(self, base_detector: EnhancedCycleDetector):
        """
        Initialize Q-Spectrum analyzer.

        Args:
            base_detector: EnhancedCycleDetector instance to use for base cycle detection
        """
        self.detector = base_detector

    def analyze(self,
                prices: np.ndarray,
                training_pct: float = 70.0,
                enable_wfa: bool = True,
                enable_harmonic: bool = True,
                enable_fsm: bool = True,
                wfa_error_threshold: float = 25.0,
                harmonic_tolerance: float = 0.15,
                harmonic_min_count: int = 1,
                fsm_min_correlation: float = 0.5) -> Tuple[List[Dict], Dict]:
        """
        Perform Q-Spectrum analysis with optional validation layers.

        Args:
            prices: Price array (all available data)
            training_pct: Percentage of data to use for training (rest for validation)
            enable_wfa: Enable Walk Forward Analysis
            enable_harmonic: Enable harmonic validation
            enable_fsm: Enable FSM calculation
            wfa_error_threshold: Maximum forecast error % for WFA validation
            harmonic_tolerance: Tolerance for harmonic period matching (default 15%)
            harmonic_min_count: Minimum number of harmonics required for validation
            fsm_min_correlation: Minimum correlation to consider cycle active

        Returns:
            Tuple of (validated_cycles, diagnostics)
        """
        diagnostics = {
            'total_bars': len(prices),
            'training_bars': 0,
            'validation_bars': 0,
            'cycles_detected': 0,
            'wfa_validated': 0,
            'harmonic_validated': 0,
            'final_cycles': 0
        }

        if enable_wfa:
            # WALK FORWARD ANALYSIS
            # Split data into training and validation sets
            split_idx = int(len(prices) * training_pct / 100)
            train_data_raw = prices[:split_idx]
            valid_data_raw = prices[split_idx:]

            diagnostics['training_bars'] = len(train_data_raw)
            diagnostics['validation_bars'] = len(valid_data_raw)

            # Detect cycles on training data only
            cycles, det_diag = self.detector.detect_cycles(
                train_data_raw,
                return_diagnostics=True
            )
            diagnostics['cycles_detected'] = len(cycles)

            # CRITICAL: Detrend BOTH training and validation data for WFA
            # Cycles were detected on detrended training data, so we must compare
            # to detrended validation data!
            from .detrending import Detrending

            # Detrend training data using same method as detector
            train_data_detrended, _ = Detrending.adaptive_detrend(
                train_data_raw,
                method=self.detector.detrend_method
            )

            # Detrend validation data using same method
            valid_data_detrended, _ = Detrending.adaptive_detrend(
                valid_data_raw,
                method=self.detector.detrend_method
            )

            # Validate on out-of-sample DETRENDED data
            cycles = self._walk_forward_validate(
                cycles, train_data_detrended, valid_data_detrended, wfa_error_threshold
            )
            diagnostics['wfa_validated'] = len(cycles)

        else:
            # No WFA - use all data for detection
            diagnostics['training_bars'] = len(prices)
            diagnostics['validation_bars'] = 0

            cycles, det_diag = self.detector.detect_cycles(
                prices,
                return_diagnostics=True
            )
            diagnostics['cycles_detected'] = len(cycles)
            diagnostics['wfa_validated'] = len(cycles)

        # Apply harmonic validation
        if enable_harmonic and len(cycles) > 0:
            cycles = self._harmonic_validate(
                cycles, harmonic_tolerance, harmonic_min_count
            )
            diagnostics['harmonic_validated'] = len(cycles)
        else:
            diagnostics['harmonic_validated'] = len(cycles)

        # Calculate FSM
        if enable_fsm and len(cycles) > 0:
            # FSM also needs detrended data (cycles have detrended amplitudes)
            from .detrending import Detrending
            prices_detrended, _ = Detrending.adaptive_detrend(
                prices,
                method=self.detector.detrend_method
            )
            cycles = self._calculate_fsm(
                cycles, prices_detrended, fsm_min_correlation
            )

        # Calculate percentile-based strength category (Strn: 1-5)
        if cycles:
            raw_strengths = np.array([c.get('strength', 0) for c in cycles])
            # Dynamic percentile categorization (quintiles)
            percentiles = np.percentile(raw_strengths, [20, 40, 60, 80])
            categories = np.digitize(raw_strengths, percentiles) + 1
            categories = np.clip(categories, 1, 5)  # Ensure 1-5 range

            for i, cycle in enumerate(cycles):
                cycle['strn'] = int(categories[i])

        # Calculate stability (correlation between theoretical and filtered components)
        from scipy import signal as scipy_signal
        from .detrending import Detrending

        prices_detrended, _ = Detrending.adaptive_detrend(
            prices,
            method=self.detector.detrend_method
        )

        for cycle in cycles:
            try:
                T = cycle['length']
                omega = 2 * np.pi / T
                t = np.arange(len(prices_detrended))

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
                filtered = scipy_signal.filtfilt(b, a, prices_detrended)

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

        diagnostics['final_cycles'] = len(cycles)

        return cycles, diagnostics

    def _walk_forward_validate(self,
                               cycles: List[Dict],
                               train_data: np.ndarray,
                               valid_data: np.ndarray,
                               error_threshold: float) -> List[Dict]:
        """
        Validate cycles using Walk Forward Analysis.

        Tests each cycle's ability to forecast on out-of-sample validation data.
        Only cycles that forecast well (low error) are kept.

        Args:
            cycles: List of detected cycles from training data
            train_data: Training data (in-sample)
            valid_data: Validation data (out-of-sample)
            error_threshold: Maximum allowed forecast error percentage

        Returns:
            List of cycles that passed WFA validation
        """
        validated_cycles = []

        for cycle in cycles:
            period = cycle['length']
            phase = cycle['phase']
            amplitude = cycle['amplitude']

            # Fit sine wave to training data
            t_train = np.arange(len(train_data))
            fitted_sine = amplitude * np.sin(2 * np.pi * t_train / period + phase)

            # Forecast on validation data
            t_valid = np.arange(len(train_data), len(train_data) + len(valid_data))
            forecast = amplitude * np.sin(2 * np.pi * t_valid / period + phase)

            # Calculate forecast error (RMSE as % of validation data range)
            rmse = np.sqrt(np.mean((valid_data - forecast) ** 2))
            valid_range = np.ptp(valid_data)  # peak-to-peak range

            if valid_range > 0:
                error_pct = (rmse / valid_range) * 100
            else:
                error_pct = 100.0  # Invalid if no range

            # Also calculate correlation
            if len(valid_data) > 1:
                correlation = np.corrcoef(valid_data, forecast)[0, 1]
                if np.isnan(correlation):
                    correlation = 0.0
            else:
                correlation = 0.0

            # Validate: low error AND positive correlation
            if error_pct < error_threshold and correlation > 0:
                cycle['wfa_validated'] = True
                cycle['wfa_error'] = error_pct
                cycle['wfa_correlation'] = correlation
                cycle['wfa_score'] = max(0, 100 - error_pct)  # Score: 100 is perfect
                validated_cycles.append(cycle)
            else:
                cycle['wfa_validated'] = False
                cycle['wfa_error'] = error_pct
                cycle['wfa_correlation'] = correlation

        return validated_cycles

    def _harmonic_validate(self,
                          cycles: List[Dict],
                          tolerance: float,
                          min_harmonics: int) -> List[Dict]:
        """
        Validate cycles by checking for harmonic confirmation.

        Real cycles should have overtones (harmonics) at 2x, 3x, 4x the base period.
        For example, a genuine 50-bar cycle should also show peaks at 100, 150, 200 bars.

        Args:
            cycles: List of cycles to validate
            tolerance: Tolerance for period matching (e.g., 0.15 = 15%)
            min_harmonics: Minimum number of harmonics required for validation

        Returns:
            List of cycles with harmonic validation results
        """
        validated_cycles = []

        for cycle in cycles:
            period = cycle['length']
            harmonics_found = []

            # Check for 2x, 3x, 4x harmonics
            for multiplier in [2, 3, 4]:
                harmonic_period = period * multiplier

                # Look for this harmonic in the cycle list
                for other_cycle in cycles:
                    other_period = other_cycle['length']

                    # Check if other_period matches the harmonic within tolerance
                    if abs(other_period - harmonic_period) / harmonic_period < tolerance:
                        harmonics_found.append({
                            'multiplier': multiplier,
                            'expected': harmonic_period,
                            'actual': other_period,
                            'amplitude': other_cycle['amplitude']
                        })
                        break

            # Store harmonic information
            cycle['harmonics'] = harmonics_found
            cycle['harmonics_count'] = len(harmonics_found)
            cycle['harmonic_validated'] = len(harmonics_found) >= min_harmonics

            # Only keep cycles with sufficient harmonic confirmation
            if cycle['harmonic_validated']:
                validated_cycles.append(cycle)

        return validated_cycles

    def _calculate_fsm(self,
                      cycles: List[Dict],
                      prices: np.ndarray,
                      min_correlation: float) -> List[Dict]:
        """
        Calculate FSM (Forecast Stock Memory) for each cycle.

        FSM represents the cycle's "life expectancy" - how many recent
        complete cycles show strong correlation with the expected sinusoidal pattern.

        Higher FSM = cycle has been active/predictive for longer.

        Args:
            cycles: List of cycles
            prices: Full price array
            min_correlation: Minimum correlation to consider cycle active

        Returns:
            Cycles with FSM values added
        """
        for cycle in cycles:
            period = cycle['length']
            phase = cycle['phase']
            amplitude = cycle['amplitude']

            # Look back up to 10 complete cycles
            max_lookback = min(10, len(prices) // period)

            if max_lookback == 0:
                cycle['fsm'] = 0
                cycle['fsm_details'] = []
                continue

            fsm_count = 0
            fsm_details = []

            # Check each recent cycle in reverse chronological order
            for i in range(max_lookback):
                # Define segment for this cycle
                end_idx = len(prices) - (i * period)
                start_idx = end_idx - period

                if start_idx < 0:
                    break

                segment = prices[start_idx:end_idx]

                # Generate expected sine wave for this segment
                t = np.arange(period)
                expected_sine = amplitude * np.sin(2 * np.pi * t / period + phase)

                # Calculate correlation
                if len(segment) == period and len(segment) > 1:
                    correlation = np.corrcoef(segment, expected_sine)[0, 1]
                    if np.isnan(correlation):
                        correlation = 0.0
                else:
                    correlation = 0.0

                fsm_details.append({
                    'cycle_number': i + 1,
                    'start_bar': start_idx,
                    'end_bar': end_idx,
                    'correlation': correlation,
                    'active': correlation > min_correlation
                })

                # Count consecutive active cycles from most recent
                if correlation > min_correlation:
                    fsm_count += 1
                else:
                    # Stop at first inactive cycle
                    break

            cycle['fsm'] = fsm_count
            cycle['fsm_details'] = fsm_details

        return cycles


def compare_methods(prices: np.ndarray,
                   detector: EnhancedCycleDetector,
                   training_pct: float = 70.0) -> Dict:
    """
    Compare Enhanced Detector vs Q-Spectrum results side-by-side.

    Useful for understanding the differences between classical spectrum
    analysis and Q-Spectrum with Walk Forward Analysis.

    Args:
        prices: Price array
        detector: EnhancedCycleDetector instance
        training_pct: Training percentage for Q-Spectrum WFA

    Returns:
        Dictionary with comparison results
    """
    # Run Enhanced Detector (classical approach - all data)
    enhanced_cycles, enhanced_diag = detector.detect_cycles(
        prices,
        return_diagnostics=True
    )

    # Run Q-Spectrum (WFA approach)
    qanalyzer = QSpectrumAnalyzer(detector)
    qspectrum_cycles, qspectrum_diag = qanalyzer.analyze(
        prices,
        training_pct=training_pct,
        enable_wfa=True,
        enable_harmonic=True,
        enable_fsm=True
    )

    # Compile comparison
    comparison = {
        'enhanced': {
            'method': 'Enhanced Detector (Classical Spectrum)',
            'data_used': len(prices),
            'cycles_detected': enhanced_diag.get('raw_cycles_detected', 0),
            'genuine_cycles': enhanced_diag.get('genuine_cycles_count', 0),
            'final_cycles': len(enhanced_cycles),
            'cycles': enhanced_cycles
        },
        'qspectrum': {
            'method': 'Q-Spectrum (Walk Forward Analysis)',
            'training_bars': qspectrum_diag['training_bars'],
            'validation_bars': qspectrum_diag['validation_bars'],
            'cycles_detected': qspectrum_diag['cycles_detected'],
            'wfa_validated': qspectrum_diag['wfa_validated'],
            'harmonic_validated': qspectrum_diag['harmonic_validated'],
            'final_cycles': qspectrum_diag['final_cycles'],
            'cycles': qspectrum_cycles
        },
        'summary': {
            'enhanced_final': len(enhanced_cycles),
            'qspectrum_final': qspectrum_diag['final_cycles'],
            'difference': len(enhanced_cycles) - qspectrum_diag['final_cycles'],
            'filtering_rate': (1 - qspectrum_diag['final_cycles'] / max(1, len(enhanced_cycles))) * 100
        }
    }

    return comparison
