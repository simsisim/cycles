"""
Test 'none' detrending option.

Verifies that when method='none', data is returned unchanged with zero trend.
"""
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from src.analysis.detrending import Detrending


def test_no_detrending():
    """Test that 'none' method returns data unchanged."""
    print("=" * 80)
    print("TEST: No Detrending (method='none')")
    print("=" * 80)
    print()

    # Create test signal with trend
    np.random.seed(42)
    N = 500
    t = np.arange(N)

    # Signal with strong upward trend + cycle
    trend_component = 100 + 0.5 * t  # Strong upward trend
    cycle_component = 10 * np.sin(2 * np.pi * t / 50)  # 50-bar cycle
    noise = np.random.normal(0, 2, N)

    signal = trend_component + cycle_component + noise

    print(f"Test signal: {len(signal)} bars")
    print(f"  Trend: Linear upward (slope=0.5)")
    print(f"  Cycle: 50 bars, amplitude=10")
    print(f"  Signal range: {signal.min():.2f} to {signal.max():.2f}")
    print()

    # Apply 'none' detrending
    detrended, trend = Detrending.adaptive_detrend(signal, method='none')

    print("Results:")
    print(f"  Original data range: {signal.min():.2f} to {signal.max():.2f}")
    print(f"  Detrended data range: {detrended.min():.2f} to {detrended.max():.2f}")
    print(f"  Trend: All zeros = {np.allclose(trend, 0)}")
    print()

    # Verify detrended equals original
    is_unchanged = np.allclose(detrended, signal)
    print(f"Verification:")
    print(f"  Detrended == Original: {is_unchanged}")
    print(f"  Max difference: {np.max(np.abs(detrended - signal)):.10f}")
    print()

    if is_unchanged and np.allclose(trend, 0):
        print("✅ PASS: 'none' method returns data unchanged with zero trend")
    else:
        print("❌ FAIL: 'none' method modified the data")
        return False

    print()

    # Compare with HP filter to show the difference
    print("=" * 80)
    print("COMPARISON: 'none' vs 'hp' Detrending")
    print("=" * 80)
    print()

    detrended_hp, trend_hp = Detrending.adaptive_detrend(signal, method='hp')

    print("HP-Filter Results:")
    print(f"  Detrended range: {detrended_hp.min():.2f} to {detrended_hp.max():.2f}")
    print(f"  Trend range: {trend_hp.min():.2f} to {trend_hp.max():.2f}")
    print(f"  Trend removed: {np.std(trend_hp):.2f} (std)")
    print()

    print("Comparison:")
    print(f"  Original signal std: {np.std(signal):.2f}")
    print(f"  No detrending std: {np.std(detrended):.2f} (same as original)")
    print(f"  HP detrending std: {np.std(detrended_hp):.2f} (trend removed)")
    print()

    print("✅ Test complete!")
    print()
    print("Use case for 'none' detrending:")
    print("  • Synthetic data already without trend")
    print("  • Pre-detrended data from external tools")
    print("  • Research datasets in X,Y format")
    print("  • When you want to analyze the raw signal as-is")
    print()

    return True


if __name__ == "__main__":
    success = test_no_detrending()
    exit(0 if success else 1)
