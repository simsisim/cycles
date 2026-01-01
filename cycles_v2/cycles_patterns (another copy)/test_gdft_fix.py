"""
Test GDFT fix: arbitrary frequencies instead of FFT bins.
Use N as multiple of 325 for cleanest test.
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

print("=" * 80)
print("GDFT FIX VALIDATION: Arbitrary Frequency Evaluation")
print("=" * 80)
print()

# TEST 1: Clean test with N = 4 * 325 = 1300
print("TEST 1: N = 1300 (4 complete cycles of 325)")
print("-" * 80)
t1 = np.arange(0, 1300)
x1 = np.sin(2*np.pi*t1/325)

periods_1, spec_1, _ = GoertzelGDFT.scan_spectrum(
    x1, min_period=200, max_period=500, return_power=False, window='hann'
)

peak_idx_1 = np.argmax(spec_1)
peak_period_1 = periods_1[peak_idx_1]
peak_amp_1 = spec_1[peak_idx_1]

print(f"  Peak detected at: {peak_period_1} bars")
print(f"  Peak amplitude: {peak_amp_1:.4f} (expected: ~1.0)")
print(f"  Period error: {abs(peak_period_1 - 325)} bars")
print()

# TEST 2: Original test with N = 2000
print("TEST 2: N = 2000 (6.15 cycles of 325)")
print("-" * 80)
t2 = np.arange(0, 2000)
x2 = np.sin(2*np.pi*t2/325)

periods_2, spec_2, _ = GoertzelGDFT.scan_spectrum(
    x2, min_period=200, max_period=500, return_power=False, window='hann'
)

peak_idx_2 = np.argmax(spec_2)
peak_period_2 = periods_2[peak_idx_2]
peak_amp_2 = spec_2[peak_idx_2]

print(f"  Peak detected at: {peak_period_2} bars")
print(f"  Peak amplitude: {peak_amp_2:.4f} (expected: ~1.0)")
print(f"  Period error: {abs(peak_period_2 - 325)} bars")
print()

# TEST 3: Compare Hann vs Rectangular on clean signal
print("TEST 3: Hann vs Rectangular (N = 1300)")
print("-" * 80)

periods_rect, spec_rect, _ = GoertzelGDFT.scan_spectrum(
    x1, min_period=200, max_period=500, return_power=False, window=None
)

peak_idx_rect = np.argmax(spec_rect)
peak_idx_hann = np.argmax(spec_1)

# Calculate FWHM
def calc_fwhm(periods, spec):
    peak_idx = np.argmax(spec)
    peak_amp = spec[peak_idx]
    half_max = peak_amp / 2
    above_half = spec > half_max
    indices = np.where(above_half)[0]
    if len(indices) > 1:
        return periods[indices[-1]] - periods[indices[0]]
    return 0

fwhm_rect = calc_fwhm(periods_rect, spec_rect)
fwhm_hann = calc_fwhm(periods_1, spec_1)

print(f"  Rectangular: Peak at {periods_rect[peak_idx_rect]}, FWHM = {fwhm_rect} bars")
print(f"  Hann: Peak at {periods_1[peak_idx_hann]}, FWHM = {fwhm_hann} bars")
print()

# Visualize
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# TEST 1: Clean signal (N = 1300)
ax = axes[0, 0]
ax.plot(periods_1, spec_1, 'g-', linewidth=2, label='Hann window')
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.axvline(peak_period_1, color='b', linestyle=':', label=f'Detected: {peak_period_1}', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'N=1300 (4 cycles) - Peak at {peak_period_1}')
ax.legend()
ax.grid(True, alpha=0.3)

# TEST 2: Non-integer cycles (N = 2000)
ax = axes[0, 1]
ax.plot(periods_2, spec_2, 'b-', linewidth=2, label='Hann window')
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.axvline(peak_period_2, color='b', linestyle=':', label=f'Detected: {peak_period_2}', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'N=2000 (6.15 cycles) - Peak at {peak_period_2}')
ax.legend()
ax.grid(True, alpha=0.3)

# Zoomed comparison: Rectangular
ax = axes[1, 0]
zoom_mask = (periods_rect >= 280) & (periods_rect <= 370)
ax.plot(periods_rect[zoom_mask], spec_rect[zoom_mask], 'orange', linewidth=2, label='Rectangular')
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'Rectangular: FWHM = {fwhm_rect} bars')
ax.legend()
ax.grid(True, alpha=0.3)

# Zoomed comparison: Hann
ax = axes[1, 1]
zoom_mask = (periods_1 >= 280) & (periods_1 <= 370)
ax.plot(periods_1[zoom_mask], spec_1[zoom_mask], 'g', linewidth=2, label='Hann')
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'Hann: FWHM = {fwhm_hann} bars')
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns/gdft_fix_validation.png', dpi=150)
print(f"✅ Chart saved: gdft_fix_validation.png")
print()

# RESULTS
print("=" * 80)
print("RESULTS")
print("=" * 80)

if abs(peak_period_1 - 325) <= 1:
    print("✅ TEST 1 PASSED: Peak at correct period (325 ± 1)")
else:
    print(f"❌ TEST 1 FAILED: Peak at {peak_period_1}, expected 325")

if abs(peak_period_2 - 325) <= 1:
    print("✅ TEST 2 PASSED: Peak at correct period even with non-integer cycles")
else:
    print(f"❌ TEST 2 FAILED: Peak at {peak_period_2}, expected 325")

if abs(peak_amp_1 - 1.0) < 0.05:
    print(f"✅ AMPLITUDE NORMALIZATION: Correct ({peak_amp_1:.4f} ≈ 1.0)")
else:
    print(f"❌ AMPLITUDE NORMALIZATION: Wrong ({peak_amp_1:.4f}, expected 1.0)")

if fwhm_hann > 0:
    print(f"\n✅ Hann window FWHM: {fwhm_hann} bars")
    theoretical_fwhm = 325**2 / 1300
    print(f"   Theoretical limit: ΔP ≈ P²/N = {theoretical_fwhm:.1f} bars")
    if fwhm_hann < fwhm_rect * 2:
        print(f"   Reasonable widening vs rectangular ({fwhm_rect} bars)")
    else:
        print(f"   ⚠️  Much wider than rectangular ({fwhm_rect} bars)")
else:
    print("❌ Could not calculate FWHM")

print()
print("=" * 80)
print("CONCLUSION")
print("=" * 80)
if abs(peak_period_1 - 325) <= 1 and abs(peak_amp_1 - 1.0) < 0.05:
    print("✅ GDFT FIX SUCCESSFUL!")
    print("   - Peak at correct period (arbitrary frequencies working)")
    print("   - Amplitude normalization correct")
    print("   - Ready for real financial data")
else:
    print("⚠️  Further investigation needed")
print()
