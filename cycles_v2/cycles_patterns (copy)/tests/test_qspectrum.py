"""
Unit tests for Q-Spectrum Analysis module.

Tests Walk Forward Analysis, harmonic validation, and FSM calculation.
"""
import numpy as np
import pytest
from src.analysis.qspectrum import QSpectrumAnalyzer, compare_methods
from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector


class TestQSpectrumAnalyzer:
    """Test suite for QSpectrumAnalyzer class."""

    @pytest.fixture
    def detector(self):
        """Create a basic detector for testing."""
        return EnhancedCycleDetector(
            min_length=20,
            max_length=100,
            detrend_method='hp'
        )

    @pytest.fixture
    def stable_cycle_data(self):
        """Generate test data with stable 50-bar cycle."""
        np.random.seed(42)
        n_samples = 1150
        t = np.arange(n_samples)

        # Stable 50-bar cycle
        signal = 10.0 * np.sin(2 * np.pi * t / 50)
        signal += 0.5 * np.random.randn(n_samples)

        return signal

    @pytest.fixture
    def multi_harmonic_data(self):
        """Generate test data with harmonically related cycles."""
        np.random.seed(42)
        n_samples = 1150
        t = np.arange(n_samples)

        # Base cycle: 40 bars
        signal = 10.0 * np.sin(2 * np.pi * t / 40)

        # Add 2x harmonic (80 bars)
        signal += 5.0 * np.sin(2 * np.pi * t / 80)

        # Add 3x harmonic (120 bars) - within max_length=100, so won't be detected
        # signal += 3.0 * np.sin(2 * np.pi * t / 120)

        signal += 0.5 * np.random.randn(n_samples)

        return signal

    def test_initialization(self, detector):
        """Test QSpectrumAnalyzer initialization."""
        qanalyzer = QSpectrumAnalyzer(detector)

        assert qanalyzer.detector is detector
        assert isinstance(qanalyzer, QSpectrumAnalyzer)

    def test_analyze_with_wfa_enabled(self, detector, stable_cycle_data):
        """Test analysis with Walk Forward Analysis enabled."""
        qanalyzer = QSpectrumAnalyzer(detector)

        cycles, diagnostics = qanalyzer.analyze(
            stable_cycle_data,
            training_pct=70.0,
            enable_wfa=True,
            enable_harmonic=False,
            enable_fsm=False
        )

        # Check diagnostics
        assert diagnostics['total_bars'] == 1150
        assert diagnostics['training_bars'] == 805  # 70% of 1150
        assert diagnostics['validation_bars'] == 345  # 30% of 1150
        assert diagnostics['cycles_detected'] > 0

        # Check that cycles have WFA attributes
        if len(cycles) > 0:
            assert 'wfa_validated' in cycles[0]
            assert 'wfa_error' in cycles[0]
            assert 'wfa_correlation' in cycles[0]
            assert 'wfa_score' in cycles[0]
            assert cycles[0]['wfa_validated'] == True

    def test_analyze_without_wfa(self, detector, stable_cycle_data):
        """Test analysis with WFA disabled (uses all data)."""
        qanalyzer = QSpectrumAnalyzer(detector)

        cycles, diagnostics = qanalyzer.analyze(
            stable_cycle_data,
            enable_wfa=False,
            enable_harmonic=False,
            enable_fsm=False
        )

        # Check diagnostics
        assert diagnostics['training_bars'] == 1150  # All data
        assert diagnostics['validation_bars'] == 0
        assert diagnostics['cycles_detected'] > 0
        assert diagnostics['wfa_validated'] == diagnostics['cycles_detected']

    def test_walk_forward_validate(self, detector, stable_cycle_data):
        """Test Walk Forward Analysis validation logic."""
        qanalyzer = QSpectrumAnalyzer(detector)

        # Split data manually
        split_idx = int(len(stable_cycle_data) * 0.7)
        train_data = stable_cycle_data[:split_idx]
        valid_data = stable_cycle_data[split_idx:]

        # Detect cycles on training data
        cycles, _ = detector.detect_cycles(train_data)

        # Apply WFA validation
        validated = qanalyzer._walk_forward_validate(
            cycles, train_data, valid_data, error_threshold=25.0
        )

        # Should have some validated cycles
        assert len(validated) > 0

        # Check that validated cycles have required attributes
        for cycle in validated:
            assert cycle['wfa_validated'] == True
            assert 'wfa_error' in cycle
            assert 'wfa_correlation' in cycle
            assert 'wfa_score' in cycle
            assert cycle['wfa_error'] < 25.0
            assert cycle['wfa_correlation'] > 0

    def test_harmonic_validation(self, detector, multi_harmonic_data):
        """Test harmonic validation logic."""
        qanalyzer = QSpectrumAnalyzer(detector)

        # Detect cycles
        cycles, _ = detector.detect_cycles(multi_harmonic_data)

        # Apply harmonic validation
        validated = qanalyzer._harmonic_validate(
            cycles, tolerance=0.15, min_harmonics=1
        )

        # Check that cycles have harmonic attributes
        for cycle in cycles:
            assert 'harmonics' in cycle
            assert 'harmonics_count' in cycle
            assert 'harmonic_validated' in cycle
            assert isinstance(cycle['harmonics'], list)
            assert isinstance(cycle['harmonics_count'], int)

        # At least some cycles should be harmonically validated
        # (depends on what cycles are detected)

    def test_fsm_calculation(self, detector, stable_cycle_data):
        """Test FSM (Forecast Stock Memory) calculation."""
        qanalyzer = QSpectrumAnalyzer(detector)

        # Detect cycles
        cycles, _ = detector.detect_cycles(stable_cycle_data)

        # Calculate FSM
        cycles_with_fsm = qanalyzer._calculate_fsm(
            cycles, stable_cycle_data, min_correlation=0.5
        )

        # Check that cycles have FSM attributes
        for cycle in cycles_with_fsm:
            assert 'fsm' in cycle
            assert 'fsm_details' in cycle
            assert isinstance(cycle['fsm'], int)
            assert isinstance(cycle['fsm_details'], list)
            assert cycle['fsm'] >= 0

            # Check FSM details structure
            for detail in cycle['fsm_details']:
                assert 'cycle_number' in detail
                assert 'start_bar' in detail
                assert 'end_bar' in detail
                assert 'correlation' in detail
                assert 'active' in detail

    def test_full_qspectrum_pipeline(self, detector, stable_cycle_data):
        """Test full Q-Spectrum pipeline with all features enabled."""
        qanalyzer = QSpectrumAnalyzer(detector)

        cycles, diagnostics = qanalyzer.analyze(
            stable_cycle_data,
            training_pct=70.0,
            enable_wfa=True,
            enable_harmonic=True,
            enable_fsm=True
        )

        # Check diagnostics completeness
        assert 'total_bars' in diagnostics
        assert 'training_bars' in diagnostics
        assert 'validation_bars' in diagnostics
        assert 'cycles_detected' in diagnostics
        assert 'wfa_validated' in diagnostics
        assert 'harmonic_validated' in diagnostics
        assert 'final_cycles' in diagnostics

        # Check filtering happened (should have fewer cycles after validation)
        assert diagnostics['final_cycles'] <= diagnostics['cycles_detected']

        # Check that final cycles have all attributes
        if len(cycles) > 0:
            cycle = cycles[0]
            assert 'wfa_validated' in cycle
            assert 'wfa_error' in cycle
            assert 'wfa_score' in cycle
            assert 'harmonics' in cycle
            assert 'harmonics_count' in cycle
            assert 'harmonic_validated' in cycle
            assert 'fsm' in cycle
            assert 'fsm_details' in cycle

    def test_different_training_splits(self, detector, stable_cycle_data):
        """Test different training/validation split ratios."""
        qanalyzer = QSpectrumAnalyzer(detector)

        splits = [50, 60, 70, 80]

        for training_pct in splits:
            cycles, diagnostics = qanalyzer.analyze(
                stable_cycle_data,
                training_pct=training_pct,
                enable_wfa=True
            )

            expected_train = int(1150 * training_pct / 100)
            expected_valid = 1150 - expected_train

            assert diagnostics['training_bars'] == expected_train
            assert diagnostics['validation_bars'] == expected_valid

    def test_wfa_filters_poor_forecasters(self, detector):
        """Test that WFA filters out cycles that don't forecast well."""
        # Create data with regime change
        np.random.seed(42)
        n_samples = 1150
        t = np.arange(n_samples)

        # First half: 50-bar cycle
        signal = np.zeros(n_samples)
        signal[:575] = 10.0 * np.sin(2 * np.pi * t[:575] / 50)

        # Second half: 30-bar cycle (different period!)
        signal[575:] = 10.0 * np.sin(2 * np.pi * t[575:] / 30)

        signal += 0.5 * np.random.randn(n_samples)

        qanalyzer = QSpectrumAnalyzer(detector)

        cycles, diagnostics = qanalyzer.analyze(
            signal,
            training_pct=50.0,  # Split at regime change
            enable_wfa=True,
            enable_harmonic=False,
            enable_fsm=False
        )

        # WFA should filter out cycles that don't forecast well across regime change
        # (detected in first half, but don't work in second half)
        assert diagnostics['wfa_validated'] < diagnostics['cycles_detected']


class TestCompareMethods:
    """Test suite for compare_methods function."""

    @pytest.fixture
    def detector(self):
        """Create a basic detector for testing."""
        return EnhancedCycleDetector(
            min_length=20,
            max_length=100,
            detrend_method='hp'
        )

    @pytest.fixture
    def test_data(self):
        """Generate test data."""
        np.random.seed(42)
        n_samples = 1150
        t = np.arange(n_samples)
        signal = 10.0 * np.sin(2 * np.pi * t / 50)
        signal += 0.5 * np.random.randn(n_samples)
        return signal

    def test_compare_methods(self, detector, test_data):
        """Test comparison between Enhanced Detector and Q-Spectrum."""
        comparison = compare_methods(test_data, detector, training_pct=70.0)

        # Check structure
        assert 'enhanced' in comparison
        assert 'qspectrum' in comparison
        assert 'summary' in comparison

        # Check enhanced results
        enhanced = comparison['enhanced']
        assert enhanced['method'] == 'Enhanced Detector (Classical Spectrum)'
        assert enhanced['data_used'] == 1150
        assert 'cycles_detected' in enhanced
        assert 'final_cycles' in enhanced
        assert 'cycles' in enhanced

        # Check Q-Spectrum results
        qspectrum = comparison['qspectrum']
        assert qspectrum['method'] == 'Q-Spectrum (Walk Forward Analysis)'
        assert qspectrum['training_bars'] == 805
        assert qspectrum['validation_bars'] == 345
        assert 'cycles_detected' in qspectrum
        assert 'final_cycles' in qspectrum
        assert 'cycles' in qspectrum

        # Check summary
        summary = comparison['summary']
        assert 'enhanced_final' in summary
        assert 'qspectrum_final' in summary
        assert 'difference' in summary
        assert 'filtering_rate' in summary

    def test_qspectrum_filters_more_than_enhanced(self, detector, test_data):
        """Test that Q-Spectrum typically filters more aggressively than Enhanced."""
        comparison = compare_methods(test_data, detector, training_pct=70.0)

        # Q-Spectrum should have same or fewer final cycles
        # (due to additional WFA and harmonic validation)
        enhanced_count = comparison['summary']['enhanced_final']
        qspectrum_count = comparison['summary']['qspectrum_final']

        assert qspectrum_count <= enhanced_count


class TestEdgeCases:
    """Test edge cases and error handling."""

    @pytest.fixture
    def detector(self):
        """Create a basic detector for testing."""
        return EnhancedCycleDetector(
            min_length=20,
            max_length=100,
            detrend_method='hp'
        )

    def test_short_data(self, detector):
        """Test with very short data."""
        np.random.seed(42)
        short_data = np.random.randn(100)  # Only 100 bars

        qanalyzer = QSpectrumAnalyzer(detector)

        cycles, diagnostics = qanalyzer.analyze(
            short_data,
            training_pct=70.0,
            enable_wfa=True
        )

        # Should not crash, even with short data
        assert diagnostics['total_bars'] == 100
        assert isinstance(cycles, list)

    def test_no_cycles_detected(self, detector):
        """Test when no cycles are detected."""
        np.random.seed(42)
        noise = np.random.randn(1150)  # Pure noise

        qanalyzer = QSpectrumAnalyzer(detector)

        cycles, diagnostics = qanalyzer.analyze(
            noise,
            training_pct=70.0,
            enable_wfa=True,
            enable_harmonic=True,
            enable_fsm=True
        )

        # Should handle case of no cycles gracefully
        assert isinstance(cycles, list)
        assert diagnostics['final_cycles'] == 0

    def test_extreme_training_splits(self, detector):
        """Test extreme training/validation splits."""
        np.random.seed(42)
        data = 10.0 * np.sin(2 * np.pi * np.arange(1150) / 50)

        qanalyzer = QSpectrumAnalyzer(detector)

        # Very high training %
        cycles_high, diag_high = qanalyzer.analyze(
            data, training_pct=95.0, enable_wfa=True
        )
        assert diag_high['validation_bars'] < diag_high['training_bars']

        # Very low training %
        cycles_low, diag_low = qanalyzer.analyze(
            data, training_pct=50.0, enable_wfa=True
        )
        assert diag_low['validation_bars'] == diag_low['training_bars']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
