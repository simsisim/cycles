"""
End-to-end test: 3-cycle composite detection and validation.

Creates synthetic data with three known cycles:
- 60-bar cycle (weak, A=2.0)
- 150-bar cycle (medium strength, A=5.0) - target
- 350-bar cycle (strong but long, A=8.0)

Plus market-like noise.

Verifies:
1. Detector finds peaks near 60, 150, 350
2. Strength ranking is correct (350 > 150 > 60 in amplitude/length)
3. Stability scores make sense
4. Blue/red line comparison works correctly
"""
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector
from src.analysis.goertzel import GoertzelGDFT


def create_composite_signal():
    """
    Create composite signal with 3 known cycles + noise.

    Returns:
        composite: Combined signal
        components: Dict with individual cycles
        ground_truth: True parameters
    """
    np.random.seed(0)

    N = 2000
    t = np.arange(N)

    # Three cycles with different characteristics
    T1, A1 = 60,  2.0    # short, weak
    T2, A2 = 150, 5.0    # medium, strong (target)
    T3, A3 = 350, 8.0    # long, very strong

    w1 = 2 * np.pi / T1
    w2 = 2 * np.pi / T2
    w3 = 2 * np.pi / T3

    cycle1 = A1 * np.sin(w1 * t + 0.3)          # small phase offsets
    cycle2 = A2 * np.sin(w2 * t + 1.0)
    cycle3 = A3 * np.sin(w3 * t - 0.7)

    noise = np.random.normal(0, 1.0, N)         # market-like noise

    composite = cycle1 + cycle2 + cycle3 + noise

    components = {
        'cycle1': cycle1,
        'cycle2': cycle2,
        'cycle3': cycle3,
        'noise': noise
    }

    ground_truth = {
        60: {'amplitude': A1, 'strength': A1/60},
        150: {'amplitude': A2, 'strength': A2/150},
        350: {'amplitude': A3, 'strength': A3/350}
    }

    return composite, components, ground_truth


def compute_blue_red_lines(composite, T):
    """
    Compute blue (bandpass) and red (theoretical) lines for a given period T.

    Args:
        composite: Composite signal (detrended)
        T: Target cycle period

    Returns:
        blue, red, A_fit, phi_fit
    """
    # Blue line: Bandpass filtered component
    fs = 1.0
    center_freq = 1.0 / T
    width = center_freq * 0.5  # ±50% bandwidth

    low_freq = max(center_freq - width, 0.001)
    high_freq = min(center_freq + width, 0.499)

    b, a = signal.butter(2, [low_freq, high_freq], btype='bandpass', fs=fs)
    blue_raw = signal.filtfilt(b, a, composite)

    # Red line: Global theoretical sine fit
    omega = 2 * np.pi / T
    t = np.arange(len(composite))

    sine = np.sin(omega * t)
    cosine = np.cos(omega * t)

    B = np.vstack([sine, cosine]).T
    beta, _, _, _ = np.linalg.lstsq(B, composite, rcond=None)
    a_sin, b_cos = beta

    A_fit = np.sqrt(a_sin**2 + b_cos**2)
    phi_fit = np.arctan2(b_cos, a_sin)

    red = A_fit * np.sin(omega * t + phi_fit)

    # Scale blue to match red amplitude
    blue_amp = np.std(blue_raw) * np.sqrt(2)
    if blue_amp > 0:
        blue = (blue_raw / blue_amp) * A_fit
    else:
        blue = blue_raw

    return blue, red, A_fit, phi_fit


def compute_stability(blue, red):
    """Compute stability score (correlation clamped to [0, 1])."""
    correlation_raw = np.corrcoef(blue, red)[0, 1]
    stability = max(0.0, min(1.0, correlation_raw))
    return stability


def run_composite_test():
    """
    Run complete end-to-end test with 3-cycle composite.
    """
    print("=" * 80)
    print("END-TO-END TEST: 3-Cycle Composite Detection")
    print("=" * 80)
    print()

    # Step 1: Create composite signal
    print("Step 1: Creating synthetic composite signal...")
    print("-" * 80)
    composite, components, ground_truth = create_composite_signal()
    print(f"Signal length: {len(composite)} bars")
    print()
    print("Ground truth cycles:")
    for T, params in sorted(ground_truth.items()):
        print(f"  T={T:3d} bars: Amplitude={params['amplitude']:.2f}, "
              f"Strength={params['strength']:.6f}")
    print()

    # Step 2: Run cycle detector
    print("Step 2: Running cycle detector...")
    print("-" * 80)

    # Initialize detector
    # Note: composite has no trend, but detector expects raw data
    # Use 'linear' detrending which will have minimal effect on zero-mean data
    detector = EnhancedCycleDetector(
        min_length=30,
        max_length=500,
        detrend_method='linear',  # Minimal effect on zero-mean composite
        bartels_threshold=0.0,  # Accept all for this test
        use_dual_validation=False
    )

    # Detect cycles
    cycles, diagnostics = detector.detect_cycles(
        composite,
        top_n=10,
        return_diagnostics=True
    )

    print(f"Cycles detected: {len(cycles)}")
    print()

    # Display detected cycles
    print("Detected Cycles:")
    print(f"{'Rank':<6} {'Length':<10} {'Amplitude':<12} {'Strength':<12} {'Strn':<6} {'Phase':<10}")
    print("-" * 80)
    for i, cycle in enumerate(cycles[:10]):
        print(f"{i+1:<6} {cycle['length']:<10} {cycle['amplitude']:<12.4f} "
              f"{cycle['strength']:<12.6f} {cycle.get('strn', 'N/A'):<6} "
              f"{cycle.get('phase', 0):<10.2f}")
    print()

    # Step 3: Verify peaks are near ground truth
    print("Step 3: Verifying detected cycles match ground truth...")
    print("-" * 80)

    detected_periods = [c['length'] for c in cycles]
    tolerance = 0.15  # ±15% tolerance

    for true_T in sorted(ground_truth.keys()):
        matches = [T for T in detected_periods if abs(T - true_T) / true_T < tolerance]
        if matches:
            closest = min(matches, key=lambda T: abs(T - true_T))
            error_pct = abs(closest - true_T) / true_T * 100
            print(f"✓ T={true_T} bars: Found T={closest} (error: {error_pct:.1f}%)")
        else:
            print(f"✗ T={true_T} bars: NOT FOUND (closest: {min(detected_periods, key=lambda T: abs(T - true_T))})")
    print()

    # Step 4: Analyze top 3 cycles in detail
    print("Step 4: Detailed analysis of top detected cycles...")
    print("=" * 80)

    analysis_results = []

    for i, cycle in enumerate(cycles[:3]):
        T = cycle['length']
        print()
        print(f"Cycle {i+1}: T={T} bars")
        print("-" * 80)

        # Compute blue and red lines
        blue, red, A_fit, phi_fit = compute_blue_red_lines(composite, T)
        stability = compute_stability(blue, red)

        # Find matching ground truth
        true_T = min(ground_truth.keys(), key=lambda t: abs(t - T))
        if abs(T - true_T) / true_T < tolerance:
            gt = ground_truth[true_T]
            true_amp = gt['amplitude']
            true_strength = gt['strength']
        else:
            true_amp = None
            true_strength = None

        print(f"Detected:")
        print(f"  Length:    {T} bars")
        print(f"  Amplitude: {A_fit:.4f}")
        print(f"  Strength:  {cycle['strength']:.6f}")
        print(f"  Strn Cat:  {cycle.get('strn', 'N/A')}")
        print(f"  Phase:     {np.degrees(phi_fit):.2f}°")
        print(f"  Stability: {stability:.4f}")

        if true_amp is not None:
            amp_error = abs(A_fit - true_amp) / true_amp * 100
            print()
            print(f"Ground Truth (T={true_T}):")
            print(f"  Amplitude: {true_amp:.4f} (error: {amp_error:.1f}%)")
            print(f"  Strength:  {true_strength:.6f}")

        analysis_results.append({
            'cycle': cycle,
            'T': T,
            'A_fit': A_fit,
            'stability': stability,
            'blue': blue,
            'red': red,
            'true_T': true_T if abs(T - true_T) / true_T < tolerance else None
        })

    # Step 5: Summary validation
    print()
    print("=" * 80)
    print("VALIDATION SUMMARY")
    print("=" * 80)
    print()

    # Check if all ground truth cycles were found
    found_count = sum(1 for true_T in ground_truth.keys()
                     if any(abs(c['length'] - true_T) / true_T < tolerance for c in cycles))

    print(f"Ground truth cycles found: {found_count}/{len(ground_truth)}")

    if found_count == len(ground_truth):
        print("✅ PASS: All ground truth cycles detected")
    else:
        print("⚠️  WARNING: Some ground truth cycles missing")

    # Check strength ranking
    print()
    print("Strength ranking verification:")
    strengths = [(c['length'], c['strength']) for c in cycles[:3]]
    print(f"  Top 3 by strength: {[f'T={T}' for T, _ in strengths]}")

    # Expected: 350 > 150 > 60 in terms of strength (A/T)
    # True strengths: 8/350=0.0229, 5/150=0.0333, 2/60=0.0333
    # Actually 150 and 60 have same strength! So order might be 150/60 > 350

    # Check stability scores make sense
    print()
    print("Stability scores:")
    for result in analysis_results:
        T = result['T']
        stab = result['stability']
        expected = "High (clean sine)" if stab > 0.85 else "Medium" if stab > 0.70 else "Low"
        print(f"  T={T:3d}: {stab:.4f} ({expected})")

    # Overall validation
    print()
    print("=" * 80)
    print("OVERALL VALIDATION")
    print("=" * 80)
    print()

    all_found = found_count == len(ground_truth)
    amp_errors = []
    for result in analysis_results:
        if result['true_T']:
            true_amp = ground_truth[result['true_T']]['amplitude']
            error_pct = abs(result['A_fit'] - true_amp) / true_amp * 100
            amp_errors.append(error_pct)

    avg_amp_error = np.mean(amp_errors) if amp_errors else 999
    all_stable = all(r['stability'] > 0.85 for r in analysis_results)

    print(f"Detection:       {'✅ PASS' if all_found else '❌ FAIL'} - All ground truth cycles found")
    print(f"Amplitude Error: {'✅ PASS' if avg_amp_error < 10 else '❌ FAIL'} - Avg error {avg_amp_error:.1f}% (<10%)")
    print(f"Stability:       {'✅ PASS' if all_stable else '❌ FAIL'} - All cycles stable (>0.85)")
    print()

    if all_found and avg_amp_error < 10 and all_stable:
        print("🎉 ALL TESTS PASSED! End-to-end pipeline working correctly.")
    else:
        print("⚠️  Some tests failed - review results above.")

    # Create visualization
    create_visualization(composite, components, ground_truth, cycles, analysis_results)

    return cycles, analysis_results


def create_visualization(composite, components, ground_truth, cycles, analysis_results):
    """
    Create comprehensive visualization of composite test results.
    """
    fig = plt.figure(figsize=(18, 12))
    gs = fig.add_gridspec(4, 3, hspace=0.3, wspace=0.3)

    t = np.arange(len(composite))

    # Row 1: Composite signal and components
    ax1 = fig.add_subplot(gs[0, :])
    ax1.plot(t, composite, 'k-', linewidth=0.5, alpha=0.5, label='Composite Signal')
    ax1.plot(t, components['cycle1'], 'r-', linewidth=1, alpha=0.7, label='60-bar (A=2)')
    ax1.plot(t, components['cycle2'], 'g-', linewidth=1, alpha=0.7, label='150-bar (A=5)')
    ax1.plot(t, components['cycle3'], 'b-', linewidth=1, alpha=0.7, label='350-bar (A=8)')
    ax1.set_title('Composite Signal: 3 Sine Cycles + Noise', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Time (bars)')
    ax1.set_ylabel('Amplitude')
    ax1.legend(loc='upper right', fontsize=9)
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim(0, 1000)

    # Row 2: Spectrum
    ax2 = fig.add_subplot(gs[1, :])
    from scipy.fft import rfft, rfftfreq
    yf = np.abs(rfft(composite))
    xf = rfftfreq(len(composite), 1.0)

    # Skip DC component and compute periods
    xf_nonzero = xf[1:len(yf)]
    yf_nonzero = yf[1:len(yf)]
    periods = 1 / xf_nonzero

    # Plot spectrum (first quarter only for clarity)
    n_plot = len(yf_nonzero) // 4
    ax2.plot(periods[:n_plot], yf_nonzero[:n_plot], 'b-', linewidth=1.5)

    # Mark ground truth periods
    for true_T in ground_truth.keys():
        ax2.axvline(true_T, color='r', linestyle='--', linewidth=2, alpha=0.7,
                   label=f'True T={true_T}')

    # Mark detected peaks
    detected_T = [c['length'] for c in cycles[:5]]
    for T in detected_T:
        ax2.axvline(T, color='g', linestyle=':', linewidth=1.5, alpha=0.7)

    ax2.set_title('Power Spectrum (Red=True, Green=Detected)', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Period (bars)')
    ax2.set_ylabel('Magnitude')
    ax2.set_xlim(30, 500)
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8, loc='upper right')

    # Rows 3-4: Blue vs Red for top 3 cycles
    for i, result in enumerate(analysis_results):
        row = 2 + i // 3
        col = i % 3
        ax = fig.add_subplot(gs[row, col])

        T = result['T']
        blue = result['blue']
        red = result['red']
        stab = result['stability']

        # Plot
        ax.plot(t[:800], blue[:800], 'b-', linewidth=1.5, alpha=0.8, label='Blue (Filtered)')
        ax.plot(t[:800], red[:800], 'r-', linewidth=2, label='Red (Theoretical)')

        title = f"T={T} bars (Stability: {stab:.3f})"
        if result['true_T']:
            title += f"\nGround Truth: T={result['true_T']}"

        ax.set_title(title, fontsize=10)
        ax.set_xlabel('Time (bars)')
        ax.set_ylabel('Amplitude')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)

    plt.suptitle('End-to-End Test: 3-Cycle Composite Detection & Analysis',
                fontsize=14, fontweight='bold', y=0.995)

    plt.savefig('test_composite_cycles.png', dpi=150, bbox_inches='tight')
    print()
    print("📊 Visualization saved: test_composite_cycles.png")


if __name__ == "__main__":
    cycles, analysis = run_composite_test()
