"""
Test how DRIFTING cycles cause wide peaks.
This is the real problem with financial data!
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

np.random.seed(42)
n_samples = 2000
t = np.arange(n_samples)
amplitude = 10.0

# Test 3 scenarios
fig, axes = plt.subplots(3, 2, figsize=(16, 12))

print("=" * 80)
print("PEAK WIDTH: STABLE vs DRIFTING CYCLES")
print("=" * 80)
print()

# ============================================================================
# SCENARIO 1: Perfect stable cycle (NARROW PEAK)
# ============================================================================
print("SCENARIO 1: STABLE 50-bar cycle (IDEAL)")
print("-" * 80)

period_stable = 50
signal_stable = amplitude * np.sin(2 * np.pi * t / period_stable)
signal_stable += 0.5 * np.random.randn(n_samples)

periods_s, powers_s, _ = GoertzelGDFT.scan_spectrum(
    signal_stable, min_period=30, max_period=70, step=1, return_power=True
)

peak_idx_s = np.argmax(powers_s)
half_max_s = powers_s[peak_idx_s] / 2
width_s = np.sum(powers_s > half_max_s)

print(f"  Peak at: {periods_s[peak_idx_s]:.0f} bars")
print(f"  Peak power: {powers_s[peak_idx_s]:.2f}")
print(f"  Peak width (FWHM): {width_s} bars  ← NARROW!")
print()

axes[0,0].plot(t[:500], signal_stable[:500], 'b-', linewidth=1)
axes[0,0].set_title('Stable 50-bar Cycle (Constant Period)', fontsize=12, fontweight='bold')
axes[0,0].set_ylabel('Price', fontsize=10)
axes[0,0].grid(True, alpha=0.3)

axes[0,1].plot(periods_s, powers_s, 'b-', linewidth=2)
axes[0,1].axvline(50, color='red', linestyle='--', alpha=0.5, label='True period')
axes[0,1].fill_between(periods_s, 0, powers_s, where=powers_s>half_max_s, alpha=0.3, color='blue')
axes[0,1].set_title(f'NARROW Peak (width={width_s} bars) ✓', fontsize=12, fontweight='bold', color='green')
axes[0,1].set_ylabel('Spectral Power', fontsize=10)
axes[0,1].legend()
axes[0,1].grid(True, alpha=0.3)

# ============================================================================
# SCENARIO 2: Moderately drifting cycle (WIDER PEAK)
# ============================================================================
print("SCENARIO 2: MODERATE DRIFT (45-55 bars)")
print("-" * 80)

# Period drifts from 45 to 55 bars
period_drift = 50 + 5 * np.sin(2 * np.pi * t / 400)  # Slow drift
signal_drift_mod = np.zeros(n_samples)
phase = 0
for i in range(n_samples):
    signal_drift_mod[i] = amplitude * np.sin(phase)
    phase += 2 * np.pi / period_drift[i]

signal_drift_mod += 0.5 * np.random.randn(n_samples)

periods_dm, powers_dm, _ = GoertzelGDFT.scan_spectrum(
    signal_drift_mod, min_period=30, max_period=70, step=1, return_power=True
)

peak_idx_dm = np.argmax(powers_dm)
half_max_dm = powers_dm[peak_idx_dm] / 2
width_dm = np.sum(powers_dm > half_max_dm)

print(f"  Peak at: {periods_dm[peak_idx_dm]:.0f} bars")
print(f"  Peak power: {powers_dm[peak_idx_dm]:.2f}")
print(f"  Peak width (FWHM): {width_dm} bars  ← WIDER!")
print()

axes[1,0].plot(t[:500], signal_drift_mod[:500], 'orange', linewidth=1)
axes[1,0].set_title('Drifting Cycle (45-55 bars)', fontsize=12, fontweight='bold')
axes[1,0].set_ylabel('Price', fontsize=10)
axes[1,0].grid(True, alpha=0.3)

axes[1,1].plot(periods_dm, powers_dm, 'orange', linewidth=2)
axes[1,1].axvline(50, color='red', linestyle='--', alpha=0.5, label='Avg period')
axes[1,1].fill_between(periods_dm, 0, powers_dm, where=powers_dm>half_max_dm, alpha=0.3, color='orange')
axes[1,1].set_title(f'WIDER Peak (width={width_dm} bars) ⚠️', fontsize=12, fontweight='bold', color='orange')
axes[1,1].set_ylabel('Spectral Power', fontsize=10)
axes[1,1].legend()
axes[1,1].grid(True, alpha=0.3)

# ============================================================================
# SCENARIO 3: Heavily drifting cycle (VERY WIDE PEAK)
# ============================================================================
print("SCENARIO 3: HEAVY DRIFT (40-60 bars)")
print("-" * 80)

# Period drifts from 40 to 60 bars
period_drift_heavy = 50 + 10 * np.sin(2 * np.pi * t / 300)  # Faster, larger drift
signal_drift_heavy = np.zeros(n_samples)
phase = 0
for i in range(n_samples):
    signal_drift_heavy[i] = amplitude * np.sin(phase)
    phase += 2 * np.pi / period_drift_heavy[i]

signal_drift_heavy += 0.5 * np.random.randn(n_samples)

periods_dh, powers_dh, _ = GoertzelGDFT.scan_spectrum(
    signal_drift_heavy, min_period=30, max_period=70, step=1, return_power=True
)

peak_idx_dh = np.argmax(powers_dh)
half_max_dh = powers_dh[peak_idx_dh] / 2
width_dh = np.sum(powers_dh > half_max_dh)

print(f"  Peak at: {periods_dh[peak_idx_dh]:.0f} bars")
print(f"  Peak power: {powers_dh[peak_idx_dh]:.2f}")
print(f"  Peak width (FWHM): {width_dh} bars  ← VERY WIDE!")
print()

axes[2,0].plot(t[:500], signal_drift_heavy[:500], 'red', linewidth=1)
axes[2,0].set_title('Heavy Drift Cycle (40-60 bars)', fontsize=12, fontweight='bold')
axes[2,0].set_ylabel('Price', fontsize=10)
axes[2,0].set_xlabel('Time (bars)', fontsize=10)
axes[2,0].grid(True, alpha=0.3)

axes[2,1].plot(periods_dh, powers_dh, 'red', linewidth=2)
axes[2,1].axvline(50, color='darkred', linestyle='--', alpha=0.5, label='Avg period')
axes[2,1].fill_between(periods_dh, 0, powers_dh, where=powers_dh>half_max_dh, alpha=0.3, color='red')
axes[2,1].set_title(f'VERY WIDE Peak (width={width_dh} bars) ✗', fontsize=12, fontweight='bold', color='red')
axes[2,1].set_ylabel('Spectral Power', fontsize=10)
axes[2,1].set_xlabel('Cycle Length (bars)', fontsize=10)
axes[2,1].legend()
axes[2,1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('stable_vs_drifting_peaks.png', dpi=150, bbox_inches='tight')

print("=" * 80)
print("KEY INSIGHT:")
print("=" * 80)
print("✓ STABLE cycles → NARROW, TALL peaks (good for trading!)")
print("✗ DRIFTING cycles → WIDE, SHORT peaks (unreliable!)")
print()
print("If you see WIDE peaks in your data, it means:")
print("  1. The cycle period is NOT constant")
print("  2. The cycle is NOT a good trading signal")
print("  3. TimingSolution would also show wide peaks for this data")
print()
print("SOLUTIONS:")
print("  1. Use SHORTER data windows (last 850-1500 bars only)")
print("  2. Use Q-Spectrum with Walk Forward Analysis")
print("  3. Look for cycles that show NARROW peaks (these are stable)")
print()
print("Plot saved as 'stable_vs_drifting_peaks.png'")
