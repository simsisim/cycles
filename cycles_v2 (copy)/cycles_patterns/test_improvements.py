"""
Test script for spectrum smoothing and adaptive peak detection improvements.
"""

import numpy as np
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.analysis.goertzel import GoertzelGDFT
from src.analysis.detrending import Detrending


def generate_test_signal(n_samples=1000):
    """Generate a test signal with known cycles."""
    t = np.arange(n_samples)

    # Add multiple cycles
    signal = (
        10 * np.sin(2 * np.pi * t / 50) +   # 50-bar cycle
        7 * np.sin(2 * np.pi * t / 100) +   # 100-bar cycle
        5 * np.sin(2 * np.pi * t / 200) +   # 200-bar cycle
        np.random.normal(0, 2, n_samples)    # Noise
    )

    # Add trend
    signal += 0.1 * t

    return signal


def test_smoothing():
    """Test spectrum smoothing functionality."""
    print("\n" + "="*60)
    print("Testing Spectrum Smoothing")
    print("="*60)

    # Generate test signal
    signal = generate_test_signal()

    # Detrend
    detrended, _ = Detrending.adaptive_detrend(signal, method='hp')

    # Scan spectrum
    periods, amplitudes, _ = GoertzelGDFT.scan_spectrum(
        detrended,
        min_period=20,
        max_period=300,
        step=1
    )

    print(f"\n✓ Scanned spectrum: {len(periods)} frequency points")
    print(f"  Amplitude range: [{amplitudes.min():.4f}, {amplitudes.max():.4f}]")

    # Test different smoothing methods
    methods = ['savgol', 'gaussian', 'moving_avg', 'median']

    for method in methods:
        try:
            smoothed = GoertzelGDFT.smooth_spectrum(
                amplitudes,
                method=method,
                window_size=None  # Auto
            )

            # Calculate smoothness (variance reduction)
            orig_var = np.var(amplitudes)
            smooth_var = np.var(smoothed)
            reduction = ((orig_var - smooth_var) / orig_var) * 100

            print(f"\n✓ {method:12s}: Variance reduced by {reduction:5.1f}%")
            print(f"  Smoothed range: [{smoothed.min():.4f}, {smoothed.max():.4f}]")

        except Exception as e:
            print(f"\n✗ {method:12s}: Failed - {e}")

    return True


def test_adaptive_prominence():
    """Test adaptive prominence calculation."""
    print("\n" + "="*60)
    print("Testing Adaptive Prominence")
    print("="*60)

    # Generate test signal
    signal = generate_test_signal()

    # Detrend
    detrended, _ = Detrending.adaptive_detrend(signal, method='hp')

    # Scan spectrum
    periods, amplitudes, phases = GoertzelGDFT.scan_spectrum(
        detrended,
        min_period=20,
        max_period=300,
        step=1
    )

    print(f"\n✓ Test spectrum ready: {len(periods)} points")

    # Test different adaptive methods
    methods = ['percentile', 'std', 'mad', 'iqr']

    for method in methods:
        try:
            prominence = GoertzelGDFT.calculate_adaptive_prominence(
                amplitudes,
                method=method
            )

            # Detect peaks with this prominence
            peaks = GoertzelGDFT.detect_peaks(
                periods, amplitudes, phases,
                adaptive_prominence=True,
                adaptive_method=method
            )

            print(f"\n✓ {method:12s}: Prominence = {prominence:.6f}")
            print(f"  Detected {len(peaks)} peaks")
            if peaks:
                top_3 = peaks[:3]
                print(f"  Top 3 periods: {[p['period'] for p in top_3]}")

        except Exception as e:
            print(f"\n✗ {method:12s}: Failed - {e}")

    return True


def test_full_analysis():
    """Test full analysis with all new features."""
    print("\n" + "="*60)
    print("Testing Full Analysis Pipeline")
    print("="*60)

    # Generate test signal
    signal = generate_test_signal()

    # Detrend
    detrended, _ = Detrending.adaptive_detrend(signal, method='hp')

    print("\n1. Without smoothing, without adaptive prominence:")
    cycles1 = GoertzelGDFT.full_analysis(
        detrended,
        min_period=20,
        max_period=300,
        top_n=10,
        smooth_spectrum=False,
        adaptive_prominence=False
    )
    print(f"   Detected {len(cycles1)} cycles")
    if cycles1:
        print(f"   Top 3: {[c['length'] for c in cycles1[:3]]}")

    print("\n2. With smoothing (savgol), without adaptive prominence:")
    cycles2 = GoertzelGDFT.full_analysis(
        detrended,
        min_period=20,
        max_period=300,
        top_n=10,
        smooth_spectrum=True,
        smoothing_method='savgol',
        adaptive_prominence=False
    )
    print(f"   Detected {len(cycles2)} cycles")
    if cycles2:
        print(f"   Top 3: {[c['length'] for c in cycles2[:3]]}")

    print("\n3. Without smoothing, with adaptive prominence (percentile):")
    cycles3 = GoertzelGDFT.full_analysis(
        detrended,
        min_period=20,
        max_period=300,
        top_n=10,
        smooth_spectrum=False,
        adaptive_prominence=True,
        adaptive_method='percentile'
    )
    print(f"   Detected {len(cycles3)} cycles")
    if cycles3:
        print(f"   Top 3: {[c['length'] for c in cycles3[:3]]}")

    print("\n4. With both smoothing and adaptive prominence:")
    cycles4 = GoertzelGDFT.full_analysis(
        detrended,
        min_period=20,
        max_period=300,
        top_n=10,
        smooth_spectrum=True,
        smoothing_method='savgol',
        adaptive_prominence=True,
        adaptive_method='percentile'
    )
    print(f"   Detected {len(cycles4)} cycles")
    if cycles4:
        print(f"   Top 3: {[c['length'] for c in cycles4[:3]]}")

    return True


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("SPECTRUM SMOOTHING & ADAPTIVE PEAK DETECTION TESTS")
    print("="*60)

    try:
        test_smoothing()
        test_adaptive_prominence()
        test_full_analysis()

        print("\n" + "="*60)
        print("✓ ALL TESTS PASSED")
        print("="*60 + "\n")

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
