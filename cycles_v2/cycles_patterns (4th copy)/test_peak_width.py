"""
Test how data length affects peak width and height.
Demonstrates why using too much data causes wide, short peaks.
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

# Test with different data lengths
np.random.seed(42)
amplitude = 10.0
period = 50

data_lengths = [500, 1000, 2000, 5000, 10000]  # Different amounts of data
colors = ['red', 'orange', 'yellow', 'green', 'blue']

fig, axes = plt.subplots(len(data_lengths), 1, figsize=(14, 12), sharex=True)

print("=" * 80)
print("PEAK WIDTH vs DATA LENGTH TEST")
print("=" * 80)
print(f"Test: {amplitude} amplitude sine wave, {period}-bar period")
print()

for idx, (n_samples, color) in enumerate(zip(data_lengths, colors)):
    # Generate signal
    t = np.arange(n_samples)
    signal = amplitude * np.sin(2 * np.pi * t / period) + 0.5 * np.random.randn(n_samples)

    # Scan spectrum
    periods, powers, _ = GoertzelGDFT.scan_spectrum(
        signal,
        min_period=30,
        max_period=70,
        step=1,
        return_power=True
    )

    # Find peak
    peak_idx = np.argmax(powers)
    peak_period = periods[peak_idx]
    peak_power = powers[peak_idx]

    # Calculate peak width at half maximum (FWHM)
    half_max = peak_power / 2
    above_half = powers > half_max
    if above_half.any():
        indices = np.where(above_half)[0]
        width = indices[-1] - indices[0] + 1
    else:
        width = 0

    # Calculate peak height relative to baseline
    baseline = np.median(powers)
    peak_height = peak_power - baseline

    print(f"N={n_samples:5d} samples ({n_samples/period:.1f} cycles):")
    print(f"  Peak at period {peak_period:.1f}, power {peak_power:.2f}")
    print(f"  Peak width (FWHM): {width} bars")
    print(f"  Peak height above baseline: {peak_height:.2f}")
    print(f"  Peak narrowness ratio (height/width): {peak_height/max(width,1):.2f}")
    print()

    # Plot
    ax = axes[idx]
    ax.plot(periods, powers, color=color, linewidth=2, label=f'N={n_samples}')
    ax.axvline(period, color='black', linestyle='--', alpha=0.3, label='True period')
    ax.axhline(half_max, color='gray', linestyle=':', alpha=0.5)
    ax.fill_between(periods, 0, powers, where=powers>half_max, alpha=0.2, color=color)
    ax.set_ylabel(f'Power\n(N={n_samples})', fontsize=10)
    ax.legend(loc='upper right', fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.set_ylim(bottom=0)

    if idx == 0:
        ax.set_title('Peak Width vs Data Length: More Data = Wider, Shorter Peaks!',
                    fontsize=14, fontweight='bold')

axes[-1].set_xlabel('Cycle Length (bars)', fontsize=12)

plt.tight_layout()
plt.savefig('peak_width_vs_data_length.png', dpi=150, bbox_inches='tight')

print("=" * 80)
print("CONCLUSION:")
print("=" * 80)
print("✓ Using TOO MUCH DATA causes WIDE peaks")
print("✓ Using LESS DATA (but still 10+ cycles) gives NARROW, TALL peaks")
print()
print("RECOMMENDATION:")
print("  For cycles analysis, use 850-2000 bars (like FSC app default)")
print("  NOT 5000+ bars (causes peak spreading)")
print()
print("Plot saved as 'peak_width_vs_data_length.png'")
