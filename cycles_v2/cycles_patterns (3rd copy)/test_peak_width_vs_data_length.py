"""
Test: Does data length affect peak width in spectrum?

KEY QUESTION: Why are peaks wide instead of narrow?

Test with SAME cycle, but different amounts of data.
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

print("=" * 80)
print("PEAK WIDTH vs DATA LENGTH TEST")
print("=" * 80)
print()

# Create PERFECT 50-bar cycle
np.random.seed(42)
cycle_period = 50
amplitude = 10.0

# Test with different data lengths
data_lengths = [500, 1000, 2000, 5000]

fig, axes = plt.subplots(len(data_lengths), 2, figsize=(16, 4 * len(data_lengths)))

for idx, n_samples in enumerate(data_lengths):
    print(f"\nTEST {idx+1}: {n_samples} bars")
    print("-" * 80)

    # Generate data
    t = np.arange(n_samples)
    signal = amplitude * np.sin(2 * np.pi * t / cycle_period)
    signal += 0.5 * np.random.randn(n_samples)  # Small noise

    # Scan spectrum
    periods, power, phases = GoertzelGDFT.scan_spectrum(
        signal,
        min_period=40,
        max_period=60,
        step=1,
        return_power=True
    )

    # Find peak
    peak_idx = np.argmax(power)
    peak_period = periods[peak_idx]
    peak_power = power[peak_idx]

    # Calculate peak width (Full Width at Half Maximum)
    half_max = peak_power / 2
    above_half = power > half_max
    width = np.sum(above_half)

    # Calculate number of complete cycles
    n_cycles = n_samples / cycle_period

    print(f"  Data length: {n_samples} bars")
    print(f"  Complete cycles: {n_cycles:.1f}")
    print(f"  Peak location: {peak_period} bars")
    print(f"  Peak power: {peak_power:.2f}")
    print(f"  Peak width (FWHM): {width} bars")

    if width == 1:
        print(f"  → NARROW peak ✓")
    elif width <= 3:
        print(f"  → Medium peak")
    else:
        print(f"  → WIDE peak ✗")

    # Plot signal
    axes[idx, 0].plot(signal[:500], 'b-', linewidth=0.5, alpha=0.7)
    axes[idx, 0].set_title(f'{n_samples} bars ({n_cycles:.1f} cycles)', fontweight='bold')
    axes[idx, 0].set_ylabel('Amplitude')
    axes[idx, 0].grid(True, alpha=0.3)
    if idx == 0:
        axes[idx, 0].text(0.02, 0.98, 'Time Series (first 500 bars)',
                         transform=axes[idx, 0].transAxes,
                         verticalalignment='top', fontsize=10, fontweight='bold')

    # Plot spectrum
    axes[idx, 1].plot(periods, power, 'b-', linewidth=2)
    axes[idx, 1].axvline(cycle_period, color='red', linestyle='--', alpha=0.5, label='True cycle')
    axes[idx, 1].axhline(half_max, color='gray', linestyle=':', alpha=0.5, label='Half maximum')
    axes[idx, 1].fill_between(periods, 0, power, where=above_half, alpha=0.3, color='orange')
    axes[idx, 1].set_ylabel('Spectral Power')
    axes[idx, 1].grid(True, alpha=0.3)
    axes[idx, 1].legend(loc='upper right')

    # Annotate width
    axes[idx, 1].text(0.02, 0.98, f'Peak Width: {width} bars\n({n_cycles:.1f} cycles in data)',
                     transform=axes[idx, 1].transAxes,
                     verticalalignment='top', fontsize=11, fontweight='bold',
                     bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

    if idx == 0:
        axes[idx, 1].text(0.5, 1.05, 'Spectrum (Power vs Period)',
                         transform=axes[idx, 1].transAxes,
                         ha='center', fontsize=10, fontweight='bold')

axes[-1, 0].set_xlabel('Time (bars)')
axes[-1, 1].set_xlabel('Cycle Length (bars)')

plt.tight_layout()
plt.savefig('peak_width_vs_data_length.png', dpi=150, bbox_inches='tight')
print()
print("Plot saved: peak_width_vs_data_length.png")
print()

# ============================================================================
# THEORY EXPLANATION
# ============================================================================
print("=" * 80)
print("THEORETICAL EXPLANATION: WHY DOES DATA LENGTH AFFECT PEAK WIDTH?")
print("=" * 80)
print()

print("FREQUENCY RESOLUTION in FFT/Goertzel:")
print("-" * 40)
print()
print("  Δf = 1 / (N × Δt)")
print()
print("  Where:")
print("    Δf  = Frequency resolution (how narrow peaks can be)")
print("    N   = Number of data points")
print("    Δt  = Sampling interval (= 1 for daily data)")
print()
print("  In terms of PERIOD:")
print("    ΔP ≈ P² / N")
print()
print("  For 50-bar cycle:")
print("    ΔP ≈ 50² / N = 2500 / N")
print()

for n in data_lengths:
    delta_p = 2500 / n
    print(f"    N = {n:4d} bars → ΔP ≈ {delta_p:.2f} bars")

print()
print("  → MORE data = BETTER resolution = NARROWER peaks!")
print()

print("=" * 80)
print("YOUR SITUATION")
print("=" * 80)
print()

your_data = 1150
your_cycle = 352

print(f"Your data: {your_data} bars")
print(f"Your cycle: {your_cycle} days")
print(f"Complete cycles: {your_data / your_cycle:.2f}")
print()

delta_p = your_cycle ** 2 / your_data
print(f"Expected peak width: ΔP ≈ {your_cycle}² / {your_data} ≈ {delta_p:.1f} bars")
print()

if your_data / your_cycle < 3:
    print("⚠️ WARNING: Less than 3 complete cycles!")
    print("   → Spectrum resolution is POOR")
    print("   → Peaks will be WIDE")
    print()

    needed = your_cycle * 5  # 5 cycles for good resolution
    print(f"📊 For NARROW peaks of {your_cycle}-day cycle:")
    print(f"   Need: ~{needed} bars ({needed/365:.1f} years)")
    print(f"   Have: {your_data} bars")
    print(f"   Missing: {needed - your_data} bars")
else:
    print("✓ Good: More than 3 complete cycles")
    print("  → Spectrum resolution is acceptable")

print()
print("=" * 80)
print("CONCLUSION")
print("=" * 80)
print()
print("WHY YOUR PEAKS ARE WIDE:")
print()
print("1. Frequency Resolution Limit:")
print("   - With 1150 bars and 352-day cycle:")
print("   - Only 3.3 complete cycles in your data")
print("   - Peak width ΔP ≈ 107 bars (very wide!)")
print()
print("2. This is PHYSICS, not a bug:")
print("   - Fourier analysis fundamental limit")
print("   - Cannot measure frequency more precisely than 1/T")
print("   - T = total observation time")
print()
print("3. To get NARROW peaks:")
print("   - Need MORE data (5+ complete cycles)")
print("   - For 352-day cycle: need ~1750+ bars")
print("   - OR analyze shorter cycles (better resolution)")
print()
print("4. COMPARISON:")

comparison_data = [
    ("Your 352-day cycle", 1150, 352),
    ("Short 50-day cycle", 1150, 50),
    ("352-day with 5 years data", 1825, 352)
]

print()
print(f"  {'Scenario':<30} {'Cycles':<10} {'Peak Width':<15} {'Quality':<15}")
print("-" * 70)
for name, n_data, period in comparison_data:
    n_cycles = n_data / period
    width = period ** 2 / n_data
    if width < 5:
        quality = "NARROW ✓"
    elif width < 20:
        quality = "Medium"
    else:
        quality = "WIDE ✗"
    print(f"  {name:<30} {n_cycles:<10.1f} {width:<15.1f} {quality:<15}")

print()
print("=" * 80)
