"""
Test to verify Q-Spectrum detrending fix.

This demonstrates the bug that was causing all cycles to fail WFA:
- Cycles were detected on DETRENDED data
- But WFA compared them to RAW PRICES
- Result: Massive forecast errors, 0 cycles passed

After fix:
- Both training and validation data are DETRENDED
- Cycles should pass WFA validation
"""
import numpy as np
from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector
from src.analysis.qspectrum import QSpectrumAnalyzer

print("=" * 80)
print("Q-SPECTRUM DETRENDING FIX VERIFICATION")
print("=" * 80)
print()

# Create test data: sine wave + trend (like real financial data)
np.random.seed(42)
n_samples = 1150
t = np.arange(n_samples)

# Base cycle: 50 bars
true_period = 50
cycle_amplitude = 10.0

# Create cyclical component
cyclical = cycle_amplitude * np.sin(2 * np.pi * t / true_period)

# Add strong trend (like BTC going from 60k to 70k)
trend = 60000 + (t / n_samples) * 10000  # 60k -> 70k

# Combine: raw prices = trend + cycle + noise
raw_prices = trend + cyclical + np.random.randn(n_samples) * 0.5

print(f"Test Data Created:")
print(f"  Samples: {n_samples}")
print(f"  True cycle period: {true_period} bars")
print(f"  Cycle amplitude (detrended): {cycle_amplitude}")
print(f"  Price range (raw): {raw_prices.min():.0f} - {raw_prices.max():.0f}")
print(f"  Trend: {trend[0]:.0f} → {trend[-1]:.0f}")
print()

# Create detector
detector = EnhancedCycleDetector(
    min_length=40,
    max_length=60,
    detrend_method='linear'  # Simple linear detrend
)

# Create Q-Spectrum analyzer
qanalyzer = QSpectrumAnalyzer(detector)

print("-" * 80)
print("RUNNING Q-SPECTRUM WITH FIX")
print("-" * 80)

# Run Q-Spectrum analysis
cycles, diagnostics = qanalyzer.analyze(
    raw_prices,
    training_pct=70,
    enable_wfa=True,
    enable_harmonic=False,  # Disable for this test
    enable_fsm=True,
    wfa_error_threshold=25.0
)

print(f"\nResults:")
print(f"  Training bars: {diagnostics['training_bars']}")
print(f"  Validation bars: {diagnostics['validation_bars']}")
print(f"  Cycles detected: {diagnostics['cycles_detected']}")
print(f"  WFA validated: {diagnostics['wfa_validated']}")
print(f"  Final cycles: {diagnostics['final_cycles']}")
print()

if len(cycles) > 0:
    print("✅ SUCCESS: Q-Spectrum found cycles!")
    print()
    print("Top cycles:")
    for i, cycle in enumerate(cycles[:3], 1):
        print(f"  {i}. Period: {cycle['length']} bars")
        print(f"     Amplitude: {cycle['amplitude']:.2f}")
        print(f"     WFA Score: {cycle.get('wfa_score', 0):.1f}")
        print(f"     WFA Error: {cycle.get('wfa_error', 0):.1f}%")
        print(f"     Correlation: {cycle.get('wfa_correlation', 0):.3f}")
        print(f"     FSM: {cycle.get('fsm', 0)}")
        print()

    # Check if we found the true 50-bar cycle
    found_true_cycle = any(abs(c['length'] - true_period) <= 2 for c in cycles)
    if found_true_cycle:
        print("✅ VERIFIED: Found the true 50-bar cycle!")
    else:
        print("⚠️ WARNING: Did not find the exact 50-bar cycle")
        print(f"   Detected periods: {[c['length'] for c in cycles]}")
else:
    print("❌ FAILED: No cycles passed WFA validation")
    print()
    print("This suggests either:")
    print("  1. The fix didn't work (bug still present)")
    print("  2. Parameters are too strict")
    print("  3. Test data has issues")

print()
print("=" * 80)
print("INTERPRETATION")
print("=" * 80)
print()
print("BEFORE FIX:")
print("  - Cycles detected on detrended training data (amplitude ~10)")
print("  - WFA compared to RAW prices (60,000-70,000)")
print("  - Result: 100% error, 0 cycles passed")
print()
print("AFTER FIX:")
print("  - Cycles detected on detrended training data (amplitude ~10)")
print("  - WFA compared to DETRENDED validation data (amplitude ~10)")
print("  - Result: Cycles should pass if forecasting works")
print()

if diagnostics['wfa_validated'] > 0:
    print("✅ FIX VERIFIED: WFA now working correctly!")
    print("   Cycles are compared on the same scale (detrended vs detrended)")
else:
    print("⚠️ Need to investigate further")
    print("   Try relaxing parameters or checking test data")

print()
print("=" * 80)
