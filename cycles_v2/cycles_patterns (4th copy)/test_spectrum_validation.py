"""
Validate scan_spectrum implementation with pure sine wave.
If this shows a sharp peak, the spectrum code is correct and
real-data smearing is due to HP-filter + noise, not the implementation.
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

print("=" * 80)
print("SPECTRUM VALIDATION TEST: Pure Sine Wave")
print("=" * 80)
print()

# Create pure sine wave at 325 bars
t = np.arange(0, 2000)
x = np.sin(2*np.pi*t/325)

print(f"Synthetic Data:")
print(f"  Length: {len(t)} samples")
print(f"  True period: 325 bars")
print(f"  Signal: Pure sine wave (no noise, no trend)")
print()

# Scan spectrum with Hann window
periods, spec, _ = GoertzelGDFT.scan_spectrum(
    x,
    min_period=200,
    max_period=500,
    return_power=False,
    window='hann'
)

# Find peak
peak_idx = np.argmax(spec)
peak_period = periods[peak_idx]
peak_amplitude = spec[peak_idx]

print(f"Spectrum Scan Results:")
print(f"  Peak detected at: {peak_period} bars")
print(f"  Peak amplitude: {peak_amplitude:.4f}")
print(f"  Expected amplitude: 1.0 (for unit sine wave)")
print(f"  Error: {abs(peak_period - 325)} bars")
print()

# Calculate peak width (FWHM - Full Width at Half Maximum)
half_max = peak_amplitude / 2
above_half_max = spec > half_max
indices = np.where(above_half_max)[0]
if len(indices) > 0:
    peak_width = periods[indices[-1]] - periods[indices[0]]
    print(f"Peak Width (FWHM): {peak_width} bars")
    print(f"  Theoretical width: ΔP ≈ P²/N = {325**2 / 2000:.1f} bars")
else:
    peak_width = 0
    print(f"Peak Width: Could not calculate")
print()

# Visual check
plt.figure(figsize=(12, 5))

# Spectrum plot
plt.subplot(1, 2, 1)
plt.plot(periods, spec, 'b-', linewidth=2, label='Spectrum (Hann window)')
plt.axvline(325, color='r', linestyle='--', label='True period (325)', linewidth=2)
plt.axvline(peak_period, color='g', linestyle=':', label=f'Detected peak ({peak_period})', linewidth=2)
plt.xlabel('Period (bars)')
plt.ylabel('Amplitude')
plt.title('Spectrum: Pure Sine Wave (325 bars)')
plt.legend()
plt.grid(True, alpha=0.3)

# Zoomed view around peak
plt.subplot(1, 2, 2)
zoom_range = (max(200, peak_period - 50), min(500, peak_period + 50))
zoom_mask = (periods >= zoom_range[0]) & (periods <= zoom_range[1])
plt.plot(periods[zoom_mask], spec[zoom_mask], 'b-', linewidth=2)
plt.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
plt.axhline(half_max, color='gray', linestyle=':', alpha=0.5, label='Half maximum')
plt.xlabel('Period (bars)')
plt.ylabel('Amplitude')
plt.title(f'Zoomed: Peak Width = {peak_width} bars')
plt.legend()
plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns/spectrum_validation.png', dpi=150)
print(f"✅ Chart saved: spectrum_validation.png")
print()

# CONCLUSION
print("=" * 80)
print("CONCLUSION")
print("=" * 80)
if peak_width < 20:
    print("✅ SHARP PEAK: scan_spectrum is working correctly!")
    print("   If real data shows wide plateaus, the cause is:")
    print("   - HP-filter transforming pure cycles into complex waveforms")
    print("   - Market noise mixing multiple nearby frequencies")
    print("   - Multiple overlapping cycles creating interference")
    print()
    print("   This is EXPECTED for financial data, not a bug.")
else:
    print("⚠️  WIDE PEAK: Unexpected for pure sine wave")
    print("   Peak width should be ~5-10 bars for this test")
    print(f"   Got: {peak_width} bars")
print()
