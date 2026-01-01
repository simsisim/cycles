"""
User's exact test case to validate GDFT fix.
"""
import numpy as np
from src.analysis.goertzel import GoertzelGDFT

print("=" * 80)
print("USER'S VALIDATION TEST")
print("=" * 80)
print()

# User's exact test
t = np.arange(0, 2000)
x = np.sin(2*np.pi*t/325)
periods, spec, _ = GoertzelGDFT.scan_spectrum(x, 200, 500, return_power=False, window='hann')

# Find peak
peak_idx = np.argmax(spec)
peak_period = periods[peak_idx]
peak_amplitude = spec[peak_idx]

print(f"Test signal: Pure sine wave, period = 325, N = 2000")
print()
print(f"Results:")
print(f"  Peak period: {peak_period} bars")
print(f"  Peak amplitude: {peak_amplitude:.4f}")
print()

if abs(peak_period - 325) <= 1:
    print("✅ Peak at correct period (325 ± 1)")
    print("   → GDFT is evaluating at arbitrary frequencies (not FFT bins)")
else:
    print(f"❌ Peak at wrong period (expected 325, got {peak_period})")

if abs(peak_amplitude - 1.0) < 0.05:
    print("✅ Amplitude normalization correct (~1.0)")
    print("   → Coherent gain normalization working")
else:
    print(f"❌ Amplitude wrong (expected ~1.0, got {peak_amplitude:.4f})")

print()
print("=" * 80)
print("NEXT: Test on real financial data")
print("=" * 80)
print("If peak is sharp and at 325, the implementation is correct.")
print("If real data shows plateaus, that's due to:")
print("  1. HP-filter creating complex waveforms (not pure sines)")
print("  2. Multiple overlapping cycles in noisy markets")
print("  3. Fundamental frequency resolution limit (ΔP ≈ P²/N)")
print()
print("This is EXPECTED for financial data, not a bug!")
print()
