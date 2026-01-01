"""
Test that cycle amplitudes remain in real detrended units,
while spectrum display is normalized for visualization.

Verifies the separation between:
1. Cycle ranking path: TRUE amplitudes in detrended price units
2. Spectrum display path: Normalized values for visualization
"""
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector
from src.analysis.detrending import Detrending


def test_amplitude_separation():
    """Test that ranking uses real amplitudes, display uses normalized."""
    print("=" * 80)
    print("TEST: Amplitude Separation (Ranking vs Display)")
    print("=" * 80)
    print()

    # Create signal with known cycle
    np.random.seed(42)
    N = 800
    t = np.arange(N)

    # Strong upward trend
    trend = 1000 + 2.0 * t

    # Known cycle: 50 bars, amplitude 100 (large!)
    cycle_50 = 100 * np.sin(2 * np.pi * t / 50)

    # Small noise
    noise = np.random.normal(0, 5, N)

    signal = trend + cycle_50 + noise

    print(f"Created signal:")
    print(f"  Length: {N} bars")
    print(f"  Trend: 1000 + 2.0*t (strong upward)")
    print(f"  Cycle: 50 bars, TRUE amplitude = 100")
    print(f"  Signal range: {signal.min():.1f} to {signal.max():.1f}")
    print()

    # Detrend manually to check what "real" amplitude should be
    detrended_manual, _ = Detrending.hp_filter(signal, lambda_param=1600, boosts=2)
    detrended_std = np.std(detrended_manual)

    print(f"Manual detrending:")
    print(f"  Detrended std: {detrended_std:.2f}")
    print(f"  Expected cycle amplitude: ~100 (in detrended units)")
    print()

    # Test with standard HP
    print("-" * 80)
    print("Test 1: Standard HP (λ=1600, k=2)")
    print("-" * 80)

    detector = EnhancedCycleDetector(
        min_length=20,
        max_length=200,
        detrend_method='hp',
        lambda_param=1600,
        hp_boosts=2,
        bartels_threshold=0.0  # Accept all
    )

    # Get cycles (ranking path - TRUE amplitudes)
    cycles, diagnostics = detector.detect_cycles(
        signal,
        top_n=5,
        return_diagnostics=True
    )

    # Get spectrum (display path - normalized)
    periods_display, power_display, smoothed_display = detector.get_spectrum_data(
        signal,
        step=1,
        return_smoothed=True,
        use_power=True
    )

    print(f"\nCycle Detection (Ranking Path):")
    print(f"  Cycles found: {len(cycles)}")
    if cycles:
        cycle_50_match = [c for c in cycles if abs(c['length'] - 50) < 3]
        if cycle_50_match:
            c = cycle_50_match[0]
            print(f"  50-bar cycle:")
            print(f"    Length: {c['length']} bars")
            print(f"    Amplitude: {c['amplitude']:.2f} (TRUE detrended units)")
            print(f"    Expected: ~100")
            print(f"    Error: {abs(c['amplitude'] - 100):.1f}")
            amp_50_standard = c['amplitude']
        else:
            print(f"  50-bar cycle not found!")
            amp_50_standard = None
    else:
        amp_50_standard = None

    print(f"\nSpectrum Display (Visualization Path):")
    print(f"  Power range: [{power_display.min():.6f}, {power_display.max():.6f}]")
    print(f"  Normalized to [0, 1]: {np.isclose(power_display.max(), 1.0, atol=0.01)}")
    print()

    # Test with extreme HP
    print("-" * 80)
    print("Test 2: Extreme HP (λ=5e9, k=120)")
    print("-" * 80)

    detector_extreme = EnhancedCycleDetector(
        min_length=20,
        max_length=200,
        detrend_method='hp',
        lambda_param=5e9,
        hp_boosts=120,
        bartels_threshold=0.0  # Accept all
    )

    # Get cycles (ranking path - TRUE amplitudes)
    cycles_extreme, _ = detector_extreme.detect_cycles(
        signal,
        top_n=5,
        return_diagnostics=False
    )

    # Get spectrum (display path - normalized)
    periods_extreme, power_extreme, smoothed_extreme = detector_extreme.get_spectrum_data(
        signal,
        step=1,
        return_smoothed=True,
        use_power=True
    )

    print(f"\nCycle Detection (Ranking Path):")
    print(f"  Cycles found: {len(cycles_extreme)}")
    if cycles_extreme:
        cycle_50_match = [c for c in cycles_extreme if abs(c['length'] - 50) < 3]
        if cycle_50_match:
            c = cycle_50_match[0]
            print(f"  50-bar cycle:")
            print(f"    Length: {c['length']} bars")
            print(f"    Amplitude: {c['amplitude']:.2f} (TRUE detrended units)")
            print(f"    Expected: ~100")
            print(f"    Error: {abs(c['amplitude'] - 100):.1f}")
            amp_50_extreme = c['amplitude']
        else:
            print(f"  50-bar cycle not found!")
            amp_50_extreme = None
    else:
        amp_50_extreme = None

    print(f"\nSpectrum Display (Visualization Path):")
    print(f"  Power range: [{power_extreme.min():.6f}, {power_extreme.max():.6f}]")
    print(f"  Normalized to [0, 1]: {np.isclose(power_extreme.max(), 1.0, atol=0.01)}")
    print()

    # Verification
    print("=" * 80)
    print("VERIFICATION")
    print("=" * 80)
    print()

    # Check 1: Amplitudes are in real units (comparable across HP settings)
    if amp_50_standard is not None and amp_50_extreme is not None:
        amp_ratio = amp_50_extreme / amp_50_standard
        consistent = abs(amp_ratio - 1.0) < 0.2  # Within 20%

        print(f"Check 1: Amplitudes comparable across HP settings")
        print(f"  Standard HP amplitude: {amp_50_standard:.2f}")
        print(f"  Extreme HP amplitude: {amp_50_extreme:.2f}")
        print(f"  Ratio: {amp_ratio:.3f}")
        print(f"  Consistent (ratio ≈ 1.0): {'✓' if consistent else '✗'}")
        print()
    else:
        consistent = False
        print(f"Check 1: Could not compare - cycle not found in both tests")
        print()

    # Check 2: Display spectra are normalized to [0, 1]
    display_normalized = (
        np.isclose(power_display.max(), 1.0, atol=0.01) and
        np.isclose(power_extreme.max(), 1.0, atol=0.01)
    )

    print(f"Check 2: Display spectra normalized to [0, 1]")
    print(f"  Standard HP max: {power_display.max():.6f}")
    print(f"  Extreme HP max: {power_extreme.max():.6f}")
    print(f"  Both ≈ 1.0: {'✓' if display_normalized else '✗'}")
    print()

    # Check 3: Amplitudes are NOT normalized to [0, 1]
    if amp_50_standard is not None:
        amps_not_tiny = amp_50_standard > 10  # Much larger than 1.0

        print(f"Check 3: Amplitudes in real units (not 0-1 scale)")
        print(f"  50-bar amplitude: {amp_50_standard:.2f}")
        print(f"  Much larger than 1.0: {'✓' if amps_not_tiny else '✗'}")
        print()
    else:
        amps_not_tiny = False
        print(f"Check 3: Could not verify - cycle not found")
        print()

    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print()

    all_pass = consistent and display_normalized and amps_not_tiny

    if all_pass:
        print("✅ ALL CHECKS PASSED!")
        print()
        print("Verified:")
        print("  ✓ Cycle amplitudes in TRUE detrended units (e.g., ~100)")
        print("  ✓ Amplitudes comparable across different HP settings")
        print("  ✓ Display spectrum normalized to [0, 1] for visualization")
        print("  ✓ Amplitudes NOT scaled to [0, 1] (remain in real units)")
        print()
        print("Separation confirmed:")
        print("  • Ranking path: detect_cycles() → TRUE amplitudes")
        print("  • Display path: get_spectrum_data() → normalized spectrum")
    else:
        print("❌ SOME CHECKS FAILED")
        if not consistent:
            print("  ✗ Amplitudes not consistent across HP settings")
        if not display_normalized:
            print("  ✗ Display spectrum not normalized")
        if not amps_not_tiny:
            print("  ✗ Amplitudes appear to be scaled (should be in real units)")

    print()
    return all_pass


if __name__ == "__main__":
    success = test_amplitude_separation()
    exit(0 if success else 1)
