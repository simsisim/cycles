"""
Debug windowing normalization factors.
"""
import numpy as np
from src.analysis.goertzel import GoertzelGDFT

# Create Hann window for 2000 samples
N = 2000
w_hann = np.hanning(N)
w_rect = np.ones(N)

print("=" * 80)
print("WINDOW NORMALIZATION FACTORS")
print("=" * 80)
print()

print(f"Data length: {N}")
print()

# Current implementation (power normalization)
power_factor_hann = np.sum(w_hann ** 2) / len(w_hann)
power_factor_rect = np.sum(w_rect ** 2) / len(w_rect)

print("Current Implementation (Power Normalization):")
print(f"  Rectangular power factor: {power_factor_rect:.4f}")
print(f"  Hann power factor: {power_factor_hann:.4f}")
print()

# Alternative: Amplitude normalization
amp_factor_hann = np.mean(w_hann)
amp_factor_rect = np.mean(w_rect)

print("Alternative (Amplitude Normalization):")
print(f"  Rectangular amplitude factor: {amp_factor_rect:.4f}")
print(f"  Hann amplitude factor: {amp_factor_hann:.4f}")
print()

# For Hann window, coherent gain (amplitude) should be used for amplitude normalization
coherent_gain_hann = np.sum(w_hann) / len(w_hann)  # Same as mean
energy_gain_hann = np.sqrt(np.sum(w_hann ** 2) / len(w_hann))  # For power

print("Standard Window Corrections:")
print(f"  Hann coherent gain (for amplitude): {coherent_gain_hann:.4f}")
print(f"  Hann energy gain (for power): {energy_gain_hann:.4f}")
print()

# Test on actual sine wave
t = np.arange(0, 2000)
x = np.sin(2*np.pi*t/325)

# Get Goertzel magnitude directly
freq = 1.0 / 325

# No window
mag_rect = GoertzelGDFT.goertzel_magnitude(x, freq)
# With Hann window
x_hann = x * w_hann
mag_hann_raw = GoertzelGDFT.goertzel_magnitude(x_hann, freq)

print("Direct Goertzel Magnitudes (freq = 1/325):")
print(f"  Rectangular: {mag_rect:.2f}")
print(f"  Hann (raw): {mag_hann_raw:.2f}")
print(f"  Hann (current correction): {mag_hann_raw / np.sqrt(power_factor_hann):.2f}")
print(f"  Hann (amplitude correction): {mag_hann_raw / coherent_gain_hann:.2f}")
print()

# Expected magnitude for sine wave: N*A/2 where A=1, N=2000
expected_mag = 2000 * 1.0 / 2
print(f"Expected magnitude: {expected_mag:.2f} (for N={N}, A=1.0)")
print()

# Calculate what the amplitudes would be
amp_rect = 2.0 * mag_rect / N
amp_hann_current = 2.0 * (mag_hann_raw / np.sqrt(power_factor_hann)) / N
amp_hann_coherent = 2.0 * (mag_hann_raw / coherent_gain_hann) / N

print("Calculated Amplitudes:")
print(f"  Rectangular: {amp_rect:.4f} (expected: 1.0)")
print(f"  Hann (current): {amp_hann_current:.4f} (expected: 1.0)")
print(f"  Hann (coherent): {amp_hann_coherent:.4f} (expected: 1.0)")
print()

print("=" * 80)
print("CONCLUSION")
print("=" * 80)
if abs(amp_hann_coherent - 1.0) < 0.05:
    print("✅ Coherent gain normalization gives correct amplitude!")
    print("   Current code uses POWER normalization (sqrt of power factor)")
    print("   Should use COHERENT normalization (mean of window) for amplitude")
else:
    print("⚠️  Neither normalization gives 1.0 amplitude")
print()
