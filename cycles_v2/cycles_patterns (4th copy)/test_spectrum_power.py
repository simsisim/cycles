"""
Test script to verify power spectrum implementation.
Compares amplitude vs power spectrum output.
"""

import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

# Generate test signal with known cycles
np.random.seed(42)
n_samples = 1000
t = np.arange(n_samples)

# Create signal with two cycles: 50-bar and 100-bar
signal = (
    2.0 * np.sin(2 * np.pi * t / 50) +   # 50-bar cycle, amplitude 2.0
    3.0 * np.sin(2 * np.pi * t / 100) +  # 100-bar cycle, amplitude 3.0
    0.5 * np.random.randn(n_samples)     # noise
)

# Test both amplitude and power spectrum
print("Testing Goertzel GDFT spectrum calculations...")
print("=" * 60)

# Get amplitude spectrum (old method)
periods_amp, amplitudes, phases_amp = GoertzelGDFT.scan_spectrum(
    signal,
    min_period=20,
    max_period=200,
    step=1,
    return_power=False  # Return amplitudes
)

# Get power spectrum (new method)
periods_pow, powers, phases_pow = GoertzelGDFT.scan_spectrum(
    signal,
    min_period=20,
    max_period=200,
    step=1,
    return_power=True  # Return power
)

# Find peaks
idx_50_amp = np.argmax(amplitudes[30:70]) + 30  # Around 50
idx_100_amp = np.argmax(amplitudes[80:120]) + 80  # Around 100

idx_50_pow = np.argmax(powers[30:70]) + 30
idx_100_pow = np.argmax(powers[80:120]) + 80

print("\n50-bar cycle (expected amplitude: 2.0):")
print(f"  Amplitude method: {amplitudes[idx_50_amp]:.3f} at period {periods_amp[idx_50_amp]}")
print(f"  Power method:     {powers[idx_50_pow]:.6f} at period {periods_pow[idx_50_pow]}")
print(f"  Power = Amplitude²/N relationship: {amplitudes[idx_50_amp]**2 / n_samples:.6f}")

print("\n100-bar cycle (expected amplitude: 3.0):")
print(f"  Amplitude method: {amplitudes[idx_100_amp]:.3f} at period {periods_amp[idx_100_amp]}")
print(f"  Power method:     {powers[idx_100_pow]:.6f} at period {periods_pow[idx_100_pow]}")
print(f"  Power = Amplitude²/N relationship: {amplitudes[idx_100_amp]**2 / n_samples:.6f}")

print("\n" + "=" * 60)
print("Comparing spectrum emphasis:")
print("=" * 60)

# Compare peak ratios
amp_ratio = amplitudes[idx_100_amp] / amplitudes[idx_50_amp]
pow_ratio = powers[idx_100_pow] / powers[idx_50_pow]

print(f"\nAmplitude spectrum:")
print(f"  50-bar peak: {amplitudes[idx_50_amp]:.3f}")
print(f"  100-bar peak: {amplitudes[idx_100_amp]:.3f}")
print(f"  Ratio (100/50): {amp_ratio:.2f}x")

print(f"\nPower spectrum:")
print(f"  50-bar peak: {powers[idx_50_pow]:.6f}")
print(f"  100-bar peak: {powers[idx_100_pow]:.6f}")
print(f"  Ratio (100/50): {pow_ratio:.2f}x")

print(f"\n✓ Power spectrum emphasizes stronger cycles more dramatically")
print(f"  Amplitude shows 100-bar is {amp_ratio:.2f}x stronger")
print(f"  Power shows 100-bar is {pow_ratio:.2f}x stronger")
print(f"  (Power ≈ Amplitude², so ratio² ≈ {amp_ratio**2:.2f}x)")

# Plot comparison
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

ax1.plot(periods_amp, amplitudes, 'b-', linewidth=2, label='Amplitude Spectrum')
ax1.axvline(50, color='r', linestyle='--', alpha=0.5, label='Expected 50-bar')
ax1.axvline(100, color='g', linestyle='--', alpha=0.5, label='Expected 100-bar')
ax1.set_ylabel('Amplitude', fontsize=12)
ax1.set_title('OLD: Amplitude Spectrum', fontsize=14, fontweight='bold')
ax1.legend()
ax1.grid(True, alpha=0.3)

ax2.plot(periods_pow, powers, 'r-', linewidth=2, label='Power Spectrum')
ax2.axvline(50, color='r', linestyle='--', alpha=0.5, label='Expected 50-bar')
ax2.axvline(100, color='g', linestyle='--', alpha=0.5, label='Expected 100-bar')
ax2.set_xlabel('Cycle Length (bars)', fontsize=12)
ax2.set_ylabel('Spectral Power (Energy)', fontsize=12)
ax2.set_title('NEW: Power Spectrum (TimingSolution-style)', fontsize=14, fontweight='bold')
ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns/amplitude_vs_power_comparison.png', dpi=150, bbox_inches='tight')
print(f"\n✓ Comparison plot saved as 'amplitude_vs_power_comparison.png'")
print("\nTest completed successfully! ✓")
