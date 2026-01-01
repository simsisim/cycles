"""
Test spectral leakage: check side lobes with and without Hann window.
"""
import numpy as np
import matplotlib.pyplot as plt
from src.analysis.goertzel import GoertzelGDFT

print("=" * 80)
print("SPECTRAL LEAKAGE TEST: Side Lobe Analysis")
print("=" * 80)
print()

# Create pure sine wave at 325 bars
t = np.arange(0, 2000)
x = np.sin(2*np.pi*t/325)

print(f"Signal: Pure sine at 325 bars, amplitude = 1.0")
print()

# Scan with rectangular window
periods_rect, spec_rect, _ = GoertzelGDFT.scan_spectrum(
    x, min_period=200, max_period=500, return_power=False, window=None
)

# Scan with Hann window
periods_hann, spec_hann, _ = GoertzelGDFT.scan_spectrum(
    x, min_period=200, max_period=500, return_power=False, window='hann'
)

# Find peak location
peak_idx_rect = np.argmax(spec_rect)
peak_idx_hann = np.argmax(spec_hann)

peak_period_rect = periods_rect[peak_idx_rect]
peak_period_hann = periods_hann[peak_idx_hann]

peak_amp_rect = spec_rect[peak_idx_rect]
peak_amp_hann = spec_hann[peak_idx_hann]

print(f"Rectangular Window:")
print(f"  Peak at: {peak_period_rect} bars, amplitude: {peak_amp_rect:.4f}")
print()

print(f"Hann Window:")
print(f"  Peak at: {peak_period_hann} bars, amplitude: {peak_amp_hann:.4f}")
print()

# Analyze side lobes (away from main peak)
# Define main lobe region as ±50 bars from peak
main_lobe_start = max(0, peak_idx_rect - 50)
main_lobe_end = min(len(spec_rect), peak_idx_rect + 50)

# Side lobes are everything outside main lobe
side_lobe_mask_rect = np.ones(len(spec_rect), dtype=bool)
side_lobe_mask_rect[main_lobe_start:main_lobe_end] = False

side_lobe_mask_hann = np.ones(len(spec_hann), dtype=bool)
side_lobe_mask_hann[main_lobe_start:main_lobe_end] = False

# Calculate side lobe power (relative to peak)
side_lobe_max_rect = np.max(spec_rect[side_lobe_mask_rect])
side_lobe_max_hann = np.max(spec_hann[side_lobe_mask_hann])

side_lobe_ratio_rect = side_lobe_max_rect / peak_amp_rect
side_lobe_ratio_hann = side_lobe_max_hann / peak_amp_hann

print(f"Side Lobe Analysis (away from peak):")
print(f"  Rectangular: max side lobe = {side_lobe_ratio_rect:.1%} of peak")
print(f"  Hann: max side lobe = {side_lobe_ratio_hann:.1%} of peak")
print()

if side_lobe_ratio_hann < side_lobe_ratio_rect:
    reduction = (side_lobe_ratio_rect - side_lobe_ratio_hann) / side_lobe_ratio_rect
    print(f"✅ Hann window reduces side lobes by {reduction:.1%}")
else:
    print(f"⚠️  Hann window did NOT reduce side lobes")
print()

# Visualize full spectrum on log scale to see side lobes
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Linear scale - Rectangular
ax = axes[0, 0]
ax.plot(periods_rect, spec_rect, 'b-', linewidth=1.5)
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title('Rectangular Window (Linear Scale)')
ax.legend()
ax.grid(True, alpha=0.3)

# Linear scale - Hann
ax = axes[0, 1]
ax.plot(periods_hann, spec_hann, 'g-', linewidth=1.5)
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude')
ax.set_title('Hann Window (Linear Scale)')
ax.legend()
ax.grid(True, alpha=0.3)

# Log scale - Rectangular (shows side lobes)
ax = axes[1, 0]
ax.semilogy(periods_rect, spec_rect + 1e-6, 'b-', linewidth=1.5)
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude (log scale)')
ax.set_title(f'Rectangular (Log) - Side Lobes: {side_lobe_ratio_rect:.1%}')
ax.legend()
ax.grid(True, alpha=0.3)

# Log scale - Hann (should show reduced side lobes)
ax = axes[1, 1]
ax.semilogy(periods_hann, spec_hann + 1e-6, 'g-', linewidth=1.5)
ax.axvline(325, color='r', linestyle='--', label='True period', linewidth=2)
ax.set_xlabel('Period (bars)')
ax.set_ylabel('Amplitude (log scale)')
ax.set_title(f'Hann (Log) - Side Lobes: {side_lobe_ratio_hann:.1%}')
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns/spectral_leakage.png', dpi=150)
print(f"✅ Chart saved: spectral_leakage.png")
print()

print("=" * 80)
print("INTERPRETATION")
print("=" * 80)
print("The Hann window SHOULD reduce spectral leakage (side lobes).")
print("Main lobe width might increase slightly, but side lobes should drop dramatically.")
print()
print("For financial data with multiple cycles:")
print("- Rectangular: Strong side lobes create false peaks and merge nearby cycles")
print("- Hann: Weaker side lobes = cleaner separation between real peaks")
print()
