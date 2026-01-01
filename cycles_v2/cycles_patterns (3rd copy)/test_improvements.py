"""
Test the critical fixes: Bandpass Bartels + Market Mode + Hann Window

Demonstrates the dramatic improvement in:
1. Spectrum peak sharpness (Hann window)
2. Bartels scores (bandpass testing + market mode)
3. Validation pass rate
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector

print("=" * 80)
print("TESTING CRITICAL FIXES: Spectrum Window + Bandpass Bartels + Market Mode")
print("=" * 80)
print()

# Create synthetic financial data: trend + multiple cycles + noise
np.random.seed(42)
n_samples = 1000
t = np.arange(n_samples)

# Simulate realistic financial market data
trend = 60000 + (t / n_samples) * 10000  # Uptrend (60k → 70k)
cycle_50 = 500 * np.sin(2 * np.pi * t / 50)     # 50-bar cycle
cycle_120 = 300 * np.sin(2 * np.pi * t / 120)   # 120-bar cycle
cycle_200 = 200 * np.sin(2 * np.pi * t / 200)   # 200-bar cycle
noise = 150 * np.random.randn(n_samples)        # Realistic market noise

prices = trend + cycle_50 + cycle_120 + cycle_200 + noise

print(f"Synthetic Data Created:")
print(f"  Samples: {n_samples}")
print(f"  True cycles: 50, 120, 200 bars")
print(f"  Noise level: 150 (realistic for financial data)")
print()

# TEST 1: OLD SETTINGS (Before Fixes)
print("=" * 80)
print("TEST 1: BEFORE FIXES (Old Settings)")
print("=" * 80)
print()

detector_old = EnhancedCycleDetector(
    min_length=20,
    max_length=250,
    detrend_method='hp',
    use_bandpass_bartels=False,
    market_mode=False,
    spectrum_window=None
)

cycles_old, diag_old = detector_old.detect_cycles(prices, top_n=20, return_diagnostics=True)
genuine_old = [c for c in cycles_old if c.get('is_genuine', False)]

print(f"Cycles detected: {diag_old['raw_cycles_detected']}")
print(f"Cycles validated: {len(genuine_old)}")
if len(cycles_old) > 0:
    bartels_scores_old = [c['bartels'] for c in cycles_old[:10]]
    print(f"Average Bartels: {np.mean(bartels_scores_old):.1f}%")
print()

# TEST 2: NEW SETTINGS (After Fixes)
print("=" * 80)
print("TEST 2: AFTER FIXES (New Settings)")
print("=" * 80)
print()

detector_new = EnhancedCycleDetector(
    min_length=20,
    max_length=250,
    detrend_method='hp',
    use_bandpass_bartels=True,
    market_mode=True,
    spectrum_window='hann'
)

cycles_new, diag_new = detector_new.detect_cycles(prices, top_n=20, return_diagnostics=True)
genuine_new = [c for c in cycles_new if c.get('is_genuine', False)]

print(f"Cycles detected: {diag_new['raw_cycles_detected']}")
print(f"Cycles validated: {len(genuine_new)}")
if len(cycles_new) > 0:
    bartels_scores_new = [c['bartels'] for c in cycles_new[:10]]
    print(f"Average Bartels: {np.mean(bartels_scores_new):.1f}%")
print()

# IMPROVEMENT
print("=" * 80)
print("IMPROVEMENT")
print("=" * 80)
print(f"Validated: {len(genuine_old)} → {len(genuine_new)} ({len(genuine_new) - len(genuine_old):+d})")
if len(cycles_old) > 0 and len(cycles_new) > 0:
    avg_old = np.mean([c['bartels'] for c in cycles_old[:10]])
    avg_new = np.mean([c['bartels'] for c in cycles_new[:10]])
    print(f"Avg Bartels: {avg_old:.1f}% → {avg_new:.1f}% ({avg_new - avg_old:+.1f}%)")
print()
