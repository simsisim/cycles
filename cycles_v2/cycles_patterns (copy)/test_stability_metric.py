"""
Lab test for stability metric validation.

Creates three synthetic test cases with known stability characteristics:
1. Stable cycle: Fixed amplitude and phase
2. Phase-drifting cycle: Slowly varying phase
3. Amplitude-modulated cycle: Varying amplitude + noise

Validates that stability scores rank them correctly.

ARCHITECTURE NOTE:
- Blue line (display): Bandpass filter on detrended data (author's Step 1)
- Red line (display): Global sine fit (theoretical)
- Stability metric: Correlation between blue and red (behind scenes)
- Goertzel is used for stability calculation, NOT for visual display
"""
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from src.analysis.goertzel import GoertzelGDFT


def generate_stable_cycle(n_points=1000, T=100, amplitude=5.0, noise_level=0.1):
    """
    Generate stable cycle: fixed amplitude and phase.

    Expected: Highest stability score
    """
    t = np.arange(n_points)
    omega = 2 * np.pi / T

    # Perfect sine wave + small noise
    x = amplitude * np.sin(omega * t)
    noise = np.random.normal(0, noise_level, n_points)
    x_noisy = x + noise

    return x_noisy, "Stable (Fixed A & φ)"


def generate_phase_drifting_cycle(n_points=1000, T=100, amplitude=5.0,
                                  drift_rate=0.002, noise_level=0.1):
    """
    Generate phase-drifting cycle: slowly varying phase.

    Expected: Medium stability score
    """
    t = np.arange(n_points)
    omega = 2 * np.pi / T

    # Phase drift: φ(t) = drift_rate * t
    phase_drift = drift_rate * t
    x = amplitude * np.sin(omega * t + phase_drift)
    noise = np.random.normal(0, noise_level, n_points)
    x_noisy = x + noise

    return x_noisy, "Phase-Drifting (φ varies)"


def generate_amplitude_modulated_cycle(n_points=1000, T=100,
                                      base_amp=2.0, mod_amp=4.0,
                                      mod_period_multiplier=5, noise_level=0.5):
    """
    Generate amplitude-modulated cycle with larger noise.

    Expected: Lowest stability score
    """
    t = np.arange(n_points)
    omega = 2 * np.pi / T

    # Amplitude modulation: A(t) = base + mod * sin(2π*t / (5*T))
    A_t = base_amp + mod_amp * np.sin(2 * np.pi * t / (mod_period_multiplier * T))
    x = A_t * np.sin(omega * t)
    noise = np.random.normal(0, noise_level, n_points)
    x_noisy = x + noise

    return x_noisy, "Amplitude-Modulated (A varies + noise)"


def compute_dynamic_cycle(x, T):
    """
    Compute dynamic cycle using bandpass filter.

    This replicates the blue line computation from the dashboard.
    Simple bandpass on detrended data - shows natural trembles.
    """
    # Bandpass filter on detrended data
    fs = 1.0
    center_freq = 1.0 / T
    width = center_freq * 0.5  # ±50% bandwidth

    low_freq = max(center_freq - width, 0.001)
    high_freq = min(center_freq + width, 0.499)

    # 2nd order Butterworth
    b, a = signal.butter(2, [low_freq, high_freq], btype='bandpass', fs=fs)
    dynamic_cycle = signal.filtfilt(b, a, x)

    return dynamic_cycle, None, None  # Return None for compatibility


def compute_theoretical_cycle(x, T):
    """
    Compute theoretical cycle using global least-squares fit.

    This replicates the red line computation from the dashboard.
    """
    n_points = len(x)
    omega = 2 * np.pi / T
    t = np.arange(n_points)

    sine = np.sin(omega * t)
    cosine = np.cos(omega * t)

    B = np.vstack([sine, cosine]).T
    beta, _, _, _ = np.linalg.lstsq(B, x, rcond=None)
    a_sin, b_cos = beta

    A_fit = np.sqrt(a_sin**2 + b_cos**2)
    phi_fit = np.arctan2(b_cos, a_sin)

    theoretical = A_fit * np.sin(omega * t + phi_fit)

    return theoretical, A_fit, phi_fit


def compute_stability_metrics(theoretical, dynamic):
    """
    Compute multiple stability metrics.

    Returns dictionary with different stability measures.
    All metrics are bounded to [0, 1] where 1 = most stable, 0 = least stable.
    """
    # 1. Correlation (bounded to [0, 1], handle negative correlations)
    correlation_raw = np.corrcoef(theoretical, dynamic)[0, 1]
    # Clamp to [0, 1] - negative correlation means anti-phase, treat as unstable
    correlation = max(0.0, min(1.0, correlation_raw))

    # 2. Normalized variance of error
    error = dynamic - theoretical
    var_error = np.var(error)
    var_theoretical = np.var(theoretical)

    if var_theoretical > 0:
        error_ratio = var_error / var_theoretical
    else:
        error_ratio = np.inf

    # 3. Exponential stability (always in (0, 1])
    # Good for large error ranges, gracefully handles error_ratio > 1
    stability_exp = np.exp(-error_ratio)

    # 4. Rational stability (always in (0, 1])
    # Alternative bounded transform: 1 / (1 + error_ratio)
    stability_rational = 1.0 / (1.0 + error_ratio)

    # 5. Linear stability with clamping
    stability_linear = 1.0 - error_ratio
    stability_linear = max(0.0, min(1.0, stability_linear))  # Clamp to [0, 1]

    # 6. RMSE-based stability
    rmse = np.sqrt(np.mean(error**2))
    amplitude = np.std(theoretical) * np.sqrt(2)

    if amplitude > 0:
        normalized_rmse = rmse / amplitude
        # Convert to stability score (lower RMSE = higher stability)
        # Use rational transform to keep bounded
        stability_rmse = 1.0 / (1.0 + normalized_rmse)
    else:
        normalized_rmse = np.inf
        stability_rmse = 0.0

    return {
        'correlation': correlation,
        'error_ratio': error_ratio,
        'stability_exp': stability_exp,
        'stability_rational': stability_rational,
        'stability_linear': stability_linear,
        'rmse': rmse,
        'normalized_rmse': normalized_rmse,
        'stability_rmse': stability_rmse
    }


def run_test():
    """
    Run the complete stability metric validation test.
    """
    print("=" * 80)
    print("STABILITY METRIC VALIDATION TEST")
    print("=" * 80)
    print()

    # Test parameters
    n_points = 1000
    T = 100  # Cycle length

    # Generate test datasets
    print("Generating synthetic test datasets...")
    datasets = [
        generate_stable_cycle(n_points, T, amplitude=5.0, noise_level=0.1),
        generate_phase_drifting_cycle(n_points, T, amplitude=5.0, drift_rate=0.002, noise_level=0.1),
        generate_amplitude_modulated_cycle(n_points, T, base_amp=2.0, mod_amp=4.0, noise_level=0.5)
    ]

    results = []

    # Process each dataset
    for i, (x, label) in enumerate(datasets):
        print(f"\n{'-' * 80}")
        print(f"Test Case {i+1}: {label}")
        print(f"{'-' * 80}")

        # Compute theoretical and dynamic cycles
        theoretical, A_fit, phi_fit = compute_theoretical_cycle(x, T)
        dynamic, _, _ = compute_dynamic_cycle(x, T)

        # Scale dynamic to match theoretical amplitude for fair comparison
        dynamic_amp = np.std(dynamic) * np.sqrt(2)
        if dynamic_amp > 0:
            dynamic = (dynamic / dynamic_amp) * A_fit

        # Compute stability metrics
        metrics = compute_stability_metrics(theoretical, dynamic)

        results.append({
            'label': label,
            'x': x,
            'theoretical': theoretical,
            'dynamic': dynamic,
            'A_fit': A_fit,
            'metrics': metrics
        })

        # Print metrics
        print(f"Fitted Amplitude: {A_fit:.4f}")
        print(f"Fitted Phase: {np.degrees(phi_fit):.2f}°")
        print()
        print("Stability Metrics (all in [0, 1], higher = more stable):")
        print(f"  Correlation:           {metrics['correlation']:.4f}")
        print(f"  Stability (exp):       {metrics['stability_exp']:.4f}")
        print(f"  Stability (rational):  {metrics['stability_rational']:.4f}")
        print(f"  Stability (linear):    {metrics['stability_linear']:.4f}")
        print(f"  Stability (RMSE):      {metrics['stability_rmse']:.4f}")
        print()
        print("Raw Metrics:")
        print(f"  Error Ratio:           {metrics['error_ratio']:.4f}")
        print(f"  Normalized RMSE:       {metrics['normalized_rmse']:.4f}")

    # Summary comparison
    print(f"\n{'=' * 80}")
    print("SUMMARY: Stability Ranking (All metrics in [0, 1], higher = more stable)")
    print(f"{'=' * 80}")
    print()
    print(f"{'Test Case':<40} {'Corr':<10} {'Exp':<10} {'Rational':<10} {'Linear':<10} {'RMSE':<10}")
    print(f"{'-' * 90}")

    for result in results:
        m = result['metrics']
        print(f"{result['label']:<40} {m['correlation']:<10.4f} {m['stability_exp']:<10.4f} "
              f"{m['stability_rational']:<10.4f} {m['stability_linear']:<10.4f} {m['stability_rmse']:<10.4f}")

    # Verify ranking
    print(f"\n{'=' * 80}")
    print("VALIDATION CHECK")
    print(f"{'=' * 80}")
    print()

    correlations = [r['metrics']['correlation'] for r in results]
    expected_order = [0, 1, 2]  # Stable > Phase-drift > Amplitude-mod
    actual_order = sorted(range(3), key=lambda i: correlations[i], reverse=True)

    if actual_order == expected_order:
        print("✅ PASS: Stability scores rank test cases correctly!")
        print(f"   Expected: {[results[i]['label'] for i in expected_order]}")
        print(f"   Actual:   {[results[i]['label'] for i in actual_order]}")
    else:
        print("❌ FAIL: Stability scores do not match expected ranking!")
        print(f"   Expected: {[results[i]['label'] for i in expected_order]}")
        print(f"   Actual:   {[results[i]['label'] for i in actual_order]}")

    # Create visualization (commented out for quick testing)
    # print(f"\nGenerating visualization...")
    # create_visualization(results, T)

    return results


def create_visualization(results, T):
    """
    Create comprehensive visualization of test results.
    """
    fig, axes = plt.subplots(3, 3, figsize=(18, 12))
    fig.suptitle('Stability Metric Validation: Synthetic Test Cases', fontsize=16, fontweight='bold')

    for i, result in enumerate(results):
        # Column 1: Data + Cycles
        ax1 = axes[i, 0]
        t = np.arange(len(result['x']))
        ax1.plot(t, result['x'], 'gray', alpha=0.3, linewidth=0.5, label='Detrended Data')
        ax1.plot(t, result['theoretical'], 'r-', linewidth=2, label='Theoretical (Global Fit)')
        ax1.plot(t, result['dynamic'], 'b-', linewidth=1.5, alpha=0.7, label='Dynamic (Local Goertzel)')
        ax1.set_title(f"{result['label']}\nCorrelation: {result['metrics']['correlation']:.4f}", fontsize=10)
        ax1.set_xlabel('Time (bars)')
        ax1.set_ylabel('Amplitude')
        ax1.legend(fontsize=8, loc='upper right')
        ax1.grid(True, alpha=0.3)

        # Column 2: Spectrum of cycles
        ax2 = axes[i, 1]
        from scipy.fft import rfft, rfftfreq
        yf = np.abs(rfft(result['dynamic']))
        xf = rfftfreq(len(result['dynamic']), 1.0)
        ax2.plot(1/xf[1:len(yf)//4], yf[1:len(yf)//4], 'b-', linewidth=1.5)  # Plot periods
        ax2.axvline(T, color='r', linestyle='--', linewidth=2, label=f"Target T = {T}")
        ax2.set_title('Frequency Content', fontsize=10)
        ax2.set_xlabel('Period (bars)')
        ax2.set_ylabel('Magnitude')
        ax2.legend(fontsize=8)
        ax2.grid(True, alpha=0.3)
        ax2.set_xlim(T*0.5, T*1.5)  # Focus around target period

        # Column 3: Error Analysis
        ax3 = axes[i, 2]
        error = result['dynamic'] - result['theoretical']
        ax3.plot(t, error, 'purple', linewidth=1)
        ax3.axhline(0, color='black', linestyle='-', linewidth=0.5)
        ax3.fill_between(t, 0, error, alpha=0.3, color='purple')
        ax3.set_title(f'Error (Dynamic - Theoretical)\nError Ratio: {result["metrics"]["error_ratio"]:.4f}', fontsize=10)
        ax3.set_xlabel('Time (bars)')
        ax3.set_ylabel('Error')
        ax3.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('stability_validation_test.png', dpi=150, bbox_inches='tight')
    print(f"✅ Visualization saved: stability_validation_test.png")
    plt.show()


if __name__ == "__main__":
    np.random.seed(42)  # Reproducible results
    results = run_test()
