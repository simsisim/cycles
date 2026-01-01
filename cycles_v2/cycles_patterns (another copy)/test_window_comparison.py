"""
Compare spectrum with and without windowing to diagnose normalization issue.
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

print("=" * 80)
print("WINDOWING COMPARISON TEST")
print("=" * 80)
print()

# Create pure sine wave at 325 bars
t = np.arange(0, 2000)
x = np.sin(2*np.pi*t/325)

print(f"Test signal: Pure sine wave, period=325, amplitude=1.0")
print()

# Test 1: No windowing (rectangular)
print("TEST 1: No Window (Rectangular)")
print("-" * 40)
periods_rect, spec_rect, _ = GoertzelGDFT.scan_spectrum(
    x,
    min_period=200,
    max_period=500,
    return_power=False,
    window=None
)
peak_idx_rect = np.argmax(spec_rect)
peak_period_rect = periods_rect[peak_idx_rect]
peak_amp_rect = spec_rect[peak_idx_rect]
print(f"  Peak at: {peak_period_rect} bars")
print(f"  Amplitude: {peak_amp_rect:.4f} (expected: 1.0)")
print(f"  Error: {abs(peak_period_rect - 325)} bars")
print()

# Test 2: Hann window
print("TEST 2: Hann Window")
print("-" * 40)
periods_hann, spec_hann, _ = GoertzelGDFT.scan_spectrum(
    x,
    min_period=200,
    max_period=500,
    return_power=False,
    window='hann'
)
peak_idx_hann = np.argmax(spec_hann)
peak_period_hann = periods_hann[peak_idx_hann]
peak_amp_hann = spec_hann[peak_idx_hann]
print(f"  Peak at: {peak_period_hann} bars")
print(f"  Amplitude: {peak_amp_hann:.4f} (expected: 1.0)")
print(f"  Error: {abs(peak_period_hann - 325)} bars")
print()

# Calculate peak widths (FWHM)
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
fwhm_hann = calc_fwhm(periods_hann, spec_hann)

print("Peak Width (FWHM):")
print(f"  Rectangular: {fwhm_rect} bars")
print(f"  Hann: {fwhm_hann} bars")
print(f"  Expected improvement: 2-3x sharper with Hann")
print()

# Visual comparison
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Full spectrum - Rectangular
ax = axes[0, 0]
ax.plot(periods_rect, spec_rect, 'b-', linewidth=2)
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'Rectangular Window\nPeak: {peak_period_rect} bars, Amp: {peak_amp_rect:.3f}')
ax.legend()
ax.grid(True, alpha=0.3)

# Full spectrum - Hann
ax = axes[0, 1]
ax.plot(periods_hann, spec_hann, 'g-', linewidth=2)
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'Hann Window\nPeak: {peak_period_hann} bars, Amp: {peak_amp_hann:.3f}')
ax.legend()
ax.grid(True, alpha=0.3)

# Zoomed comparison - Rectangular
ax = axes[1, 0]
zoom_mask = (periods_rect >= 250) & (periods_rect <= 400)
ax.plot(periods_rect[zoom_mask], spec_rect[zoom_mask], 'b-', linewidth=2, label='Rectangular')
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'Zoomed: Rectangular (FWHM = {fwhm_rect} bars)')
ax.legend()
ax.grid(True, alpha=0.3)

# Zoomed comparison - Hann
ax = axes[1, 1]
zoom_mask = (periods_hann >= 250) & (periods_hann <= 400)
ax.plot(periods_hann[zoom_mask], spec_hann[zoom_mask], 'g-', linewidth=2, label='Hann')
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title(f'Zoomed: Hann (FWHM = {fwhm_hann} bars)')
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns/window_comparison.png', dpi=150)
print(f"✅ Chart saved: window_comparison.png")
print()

# DIAGNOSIS
print("=" * 80)
print("DIAGNOSIS")
print("=" * 80)
if abs(peak_amp_rect - 1.0) < 0.1:
    print("✅ Rectangular window: Amplitude normalization is CORRECT")
else:
    print(f"⚠️  Rectangular window: Amplitude error = {abs(peak_amp_rect - 1.0):.3f}")

if abs(peak_amp_hann - 1.0) < 0.1:
    print("✅ Hann window: Amplitude normalization is CORRECT")
else:
    print(f"⚠️  Hann window: Amplitude error = {abs(peak_amp_hann - 1.0):.3f}")
    print("   → Windowing normalization may need adjustment")

print()
if abs(peak_period_rect - 325) <= 2:
    print("✅ Rectangular: Peak location is ACCURATE")
else:
    print(f"⚠️  Rectangular: Period error = {abs(peak_period_rect - 325)} bars")

if abs(peak_period_hann - 325) <= 2:
    print("✅ Hann: Peak location is ACCURATE")
else:
    print(f"⚠️  Hann: Period error = {abs(peak_period_hann - 325)} bars")

print()
if fwhm_hann < fwhm_rect:
    improvement = fwhm_rect / fwhm_hann
    print(f"✅ Hann window reduces peak width by {improvement:.1f}x")
    print(f"   {fwhm_rect} bars → {fwhm_hann} bars")
else:
    print(f"⚠️  Hann window did NOT reduce peak width")
print()
