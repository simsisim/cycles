"""
Quick test to check power spectrum values and compare to scipy.
"""
import numpy as np
from scipy import signal
from src.analysis.goertzel import GoertzelGDFT

# Test signal: simple sine wave
np.random.seed(42)
n_samples = 1000
t = np.arange(n_samples)
amplitude = 10.0  # Known amplitude
period = 50

# Pure sine wave (no noise)
test_signal = amplitude * np.sin(2 * np.pi * t / period)

print("=" * 70)
print("POWER SPECTRUM NORMALIZATION TEST")
print("=" * 70)
print(f"Test signal: {amplitude} amplitude sine wave, {period}-bar period, {n_samples} samples")
print()

# Method 1: Goertzel with current implementation
periods_g, power_g, _ = GoertzelGDFT.scan_spectrum(
    test_signal,
    min_period=45,
    max_period=55,
    step=1,
    return_power=True
)

idx = np.argmax(power_g)
print(f"CURRENT GOERTZEL (power/N):")
print(f"  Period detected: {periods_g[idx]}")
print(f"  Power value: {power_g[idx]:.2f}")
print(f"  Expected: amplitude^2 / 2 = {amplitude**2 / 2:.2f} (for single-sided spectrum)")
print()

# Method 2: scipy periodogram for comparison
freqs, power_scipy = signal.periodogram(test_signal, scaling='spectrum')
# Convert to periods
with np.errstate(divide='ignore', invalid='ignore'):
    periods_scipy = 1.0 / freqs
    periods_scipy = np.where(np.isinf(periods_scipy), 0, periods_scipy)

valid = (periods_scipy >= 45) & (periods_scipy <= 55)
if valid.any():
    idx_scipy = np.where(valid)[0][np.argmax(power_scipy[valid])]
    print(f"SCIPY PERIODOGRAM (scaling='spectrum'):")
    print(f"  Period detected: {periods_scipy[idx_scipy]:.1f}")
    print(f"  Power value: {power_scipy[idx_scipy]:.2f}")
    print(f"  Expected: amplitude^2 / 2 = {amplitude**2 / 2:.2f}")
    print()

# Method 3: What SHOULD we return?
print("THEORETICAL VALUES:")
print(f"  amplitude^2 = {amplitude**2:.2f}")
print(f"  amplitude^2 / 2 = {amplitude**2 / 2:.2f} (single-sided PSD)")
print()

# Method 4: Calculate what Goertzel ACTUALLY returns
from src.analysis.goertzel import GoertzelGDFT as G
freq = 1.0 / period
raw_power = G.goertzel_power(test_signal, freq)
magnitude = np.sqrt(raw_power)

print("GOERTZEL INTERNALS:")
print(f"  Raw magnitude: {magnitude:.2f}")
print(f"  Raw power (mag^2): {raw_power:.2f}")
print(f"  power / N: {raw_power / n_samples:.2f}")
print(f"  power / N^2: {raw_power / (n_samples**2):.6f}")
print(f"  Expected magnitude for amplitude={amplitude}: {n_samples * amplitude / 2:.2f}")
print()

# Calculate correct normalization
correct_power = raw_power / (n_samples ** 2) * 4  # To get amplitude^2
print(f"CORRECTED NORMALIZATION:")
print(f"  power / N^2 * 4 = {correct_power:.2f}")
print(f"  This should equal amplitude^2 = {amplitude**2:.2f}")
print()

print("=" * 70)
print("CONCLUSION:")
print("=" * 70)
if abs(power_g[idx] - amplitude**2/2) < 1:
    print("✓ Current normalization is CORRECT")
else:
    print(f"✗ Current normalization is WRONG!")
    print(f"  Getting {power_g[idx]:.2f} instead of {amplitude**2/2:.2f}")
    print(f"  Error factor: {power_g[idx] / (amplitude**2/2):.1f}x too large")
    print()
    print("FIX: Use power / N^2 * 2 instead of power / N")
