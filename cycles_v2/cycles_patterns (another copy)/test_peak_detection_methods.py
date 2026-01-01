"""
Compare different peak detection methods:
1. scipy.signal.find_peaks (what you use)
2. First derivative method (zero crossings)
3. Second derivative method (negative peaks)
"""
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal

print("=" * 80)
print("PEAK DETECTION METHODS COMPARISON")
print("=" * 80)
print()

# Create test signal with clear peaks
x = np.linspace(0, 10, 1000)
y = (np.sin(x) +
     0.5 * np.sin(3 * x) +
     0.3 * np.sin(5 * x) +
     0.1 * np.random.randn(len(x)))

# ============================================================================
# METHOD 1: scipy.signal.find_peaks (WHAT YOU USE)
# ============================================================================
print("METHOD 1: scipy.signal.find_peaks (YOUR IMPLEMENTATION)")
print("-" * 80)

peaks_scipy, properties = signal.find_peaks(y, prominence=0.1, distance=20)

print(f"How it works:")
print(f"  1. Compare each point to its neighbors")
print(f"  2. Point is a peak if: y[i] > y[i-1] AND y[i] > y[i+1]")
print(f"  3. Filter by prominence (vertical distance to surrounding valleys)")
print(f"  4. Filter by distance (horizontal spacing)")
print()
print(f"Peaks found: {len(peaks_scipy)}")
print(f"Peak locations: {peaks_scipy[:5]}... (first 5)")
print()
print("✓ Uses: Direct comparison (not derivatives!)")
print("✓ Fast: O(n) complexity")
print("✓ Robust: Works with noisy data")
print()

# ============================================================================
# METHOD 2: First Derivative (Zero Crossings)
# ============================================================================
print("METHOD 2: First Derivative (Zero Crossings)")
print("-" * 80)

# Calculate first derivative
dy = np.gradient(y, x)

# Find zero crossings where derivative changes from positive to negative
sign_changes = np.diff(np.sign(dy))
peaks_derivative1 = np.where(sign_changes < 0)[0]

print(f"How it works:")
print(f"  1. Calculate dy/dx (first derivative)")
print(f"  2. Find where dy/dx crosses zero from positive to negative")
print(f"  3. These are local maxima")
print()
print(f"Peaks found: {len(peaks_derivative1)}")
print(f"Peak locations: {peaks_derivative1[:5]}... (first 5)")
print()
print("⚠ Issues:")
print("  - Very sensitive to noise (many false peaks)")
print("  - Requires smooth data")
print("  - No prominence filtering")
print()

# ============================================================================
# METHOD 3: Second Derivative (Negative Peaks)
# ============================================================================
print("METHOD 3: Second Derivative (Concavity)")
print("-" * 80)

# Calculate second derivative
d2y = np.gradient(dy, x)

# Peaks have negative second derivative (concave down)
# Find where d²y/dx² < 0 AND dy/dx ≈ 0
peaks_derivative2 = []
for i in range(1, len(d2y) - 1):
    # Check: second derivative negative (concave down)
    # AND first derivative near zero (slope near zero)
    if d2y[i] < -0.01 and abs(dy[i]) < 0.1:
        peaks_derivative2.append(i)

peaks_derivative2 = np.array(peaks_derivative2)

print(f"How it works:")
print(f"  1. Calculate d²y/dx² (second derivative)")
print(f"  2. Find where d²y/dx² < 0 (concave down)")
print(f"  3. AND where dy/dx ≈ 0 (flat top)")
print()
print(f"Peaks found: {len(peaks_derivative2)}")
if len(peaks_derivative2) > 0:
    print(f"Peak locations: {peaks_derivative2[:5]}... (first 5)")
print()
print("⚠ Issues:")
print("  - VERY sensitive to noise")
print("  - Requires very smooth data")
print("  - Hard to tune thresholds")
print()

# ============================================================================
# COMPARISON
# ============================================================================
print("=" * 80)
print("COMPARISON SUMMARY")
print("=" * 80)
print()

fig, axes = plt.subplots(4, 1, figsize=(14, 12))

# Plot 1: Original signal with scipy peaks
axes[0].plot(x, y, 'b-', alpha=0.5, linewidth=1, label='Signal')
axes[0].plot(x[peaks_scipy], y[peaks_scipy], 'ro', markersize=8, label=f'scipy.find_peaks ({len(peaks_scipy)} peaks)')
axes[0].set_title('METHOD 1: scipy.signal.find_peaks (YOUR METHOD)', fontweight='bold', fontsize=12)
axes[0].legend()
axes[0].grid(True, alpha=0.3)
axes[0].set_ylabel('Amplitude')

# Plot 2: First derivative with zero crossings
axes[1].plot(x, dy, 'g-', linewidth=1, label='dy/dx (1st derivative)')
axes[1].axhline(0, color='k', linestyle='--', alpha=0.3)
axes[1].plot(x[peaks_derivative1], dy[peaks_derivative1], 'ro', markersize=6, label=f'Zero crossings ({len(peaks_derivative1)} peaks)')
axes[1].set_title('METHOD 2: First Derivative Zero Crossings', fontweight='bold', fontsize=12)
axes[1].legend()
axes[1].grid(True, alpha=0.3)
axes[1].set_ylabel('dy/dx')

# Plot 3: Second derivative
axes[2].plot(x, d2y, 'purple', linewidth=1, label='d²y/dx² (2nd derivative)')
axes[2].axhline(0, color='k', linestyle='--', alpha=0.3)
if len(peaks_derivative2) > 0:
    axes[2].plot(x[peaks_derivative2], d2y[peaks_derivative2], 'ro', markersize=6, label=f'Negative peaks ({len(peaks_derivative2)} peaks)')
axes[2].set_title('METHOD 3: Second Derivative (Concavity)', fontweight='bold', fontsize=12)
axes[2].legend()
axes[2].grid(True, alpha=0.3)
axes[2].set_ylabel('d²y/dx²')

# Plot 4: All methods comparison on original signal
axes[3].plot(x, y, 'b-', alpha=0.3, linewidth=1, label='Signal')
axes[3].plot(x[peaks_scipy], y[peaks_scipy], 'ro', markersize=10, label=f'scipy ({len(peaks_scipy)})', alpha=0.7)
axes[3].plot(x[peaks_derivative1], y[peaks_derivative1], 'g^', markersize=8, label=f'1st deriv ({len(peaks_derivative1)})', alpha=0.7)
if len(peaks_derivative2) > 0:
    axes[3].plot(x[peaks_derivative2], y[peaks_derivative2], 'ms', markersize=6, label=f'2nd deriv ({len(peaks_derivative2)})', alpha=0.7)
axes[3].set_title('ALL METHODS COMPARISON', fontweight='bold', fontsize=12)
axes[3].legend()
axes[3].grid(True, alpha=0.3)
axes[3].set_ylabel('Amplitude')
axes[3].set_xlabel('Time')

plt.tight_layout()
plt.savefig('peak_detection_comparison.png', dpi=150, bbox_inches='tight')
print("Plot saved as 'peak_detection_comparison.png'")
print()

# ============================================================================
# DETAILED COMPARISON TABLE
# ============================================================================
print("=" * 80)
print("DETAILED COMPARISON")
print("=" * 80)
print()

print(f"{'Method':<30} {'Peaks':<10} {'Uses Derivatives':<20} {'Noise Sensitivity':<20}")
print("-" * 80)
print(f"{'scipy.find_peaks (YOURS)':<30} {len(peaks_scipy):<10} {'NO':<20} {'LOW (robust)':<20}")
print(f"{'1st Derivative':<30} {len(peaks_derivative1):<10} {'YES (dy/dx)':<20} {'HIGH (sensitive)':<20}")
print(f"{'2nd Derivative':<30} {len(peaks_derivative2):<10} {'YES (d²y/dx²)':<20} {'VERY HIGH':<20}")
print()

print("=" * 80)
print("CONCLUSION")
print("=" * 80)
print()
print("YOUR IMPLEMENTATION (scipy.signal.find_peaks):")
print("  ✓ Does NOT use derivatives")
print("  ✓ Uses direct neighbor comparison")
print("  ✓ More robust to noise")
print("  ✓ Has prominence filtering (vertical significance)")
print("  ✓ Has distance filtering (horizontal spacing)")
print()
print("DERIVATIVE METHODS:")
print("  ✗ Very sensitive to noise")
print("  ✗ Require smooth data or heavy smoothing")
print("  ✗ No built-in prominence/distance filtering")
print("  → Rarely used in practical applications")
print()
print("VERDICT: Your choice of scipy.find_peaks is BETTER than derivatives!")
print("=" * 80)
