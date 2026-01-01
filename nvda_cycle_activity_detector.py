"""
NVDA Cycle Activity Detection - Lars von Thienen Method
Author: Claude Code
Description: Implements cycle activity detection using the Cycle Highlighter method
             to determine if cycles are currently active or dormant.

Key Concepts:
1. Cycle Highlighter: Compare theoretical sinusoidal cycles with extracted cyclic components
2. Persistence: Measure how long cycles have been active
3. Activity Validation: Only use currently active cycles for forecasting
4. Data Window: Limit analysis to 3x longest cycle length
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.fft import fft, fftfreq
from scipy.signal import butter, filtfilt, correlate
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')


def load_data(filepath):
    """Load NVDA stock data from CSV file"""
    df = pd.read_csv(filepath)
    df['Date'] = pd.to_datetime(df['Date'], utc=True)
    df = df.sort_values('Date')
    return df


def detrend_data(prices):
    """Remove linear trend from price data"""
    X = np.arange(len(prices)).reshape(-1, 1)
    y = prices.reshape(-1, 1)

    model = LinearRegression()
    model.fit(X, y)
    trend = model.predict(X).flatten()
    detrended = prices - trend

    return detrended, trend, model


def detect_candidate_cycles_fft(data, n_cycles=5, min_period=20, max_period=600):
    """
    Step 1: Detect candidate cycles using FFT (Frequency Domain)

    Args:
        data: Detrended price data
        n_cycles: Number of candidate cycles to identify
        min_period: Minimum cycle period in trading days
        max_period: Maximum cycle period in trading days

    Returns:
        List of candidate cycle information
    """
    n = len(data)

    # Apply Hamming window
    window = np.hamming(n)
    windowed_data = data * window

    # Compute FFT
    fft_values = fft(windowed_data)
    frequencies = fftfreq(n, d=1.0)

    # Only positive frequencies
    positive_idx = frequencies > 0
    frequencies_pos = frequencies[positive_idx]
    fft_values_pos = fft_values[positive_idx]

    # Calculate amplitude
    amplitudes = np.abs(fft_values_pos)

    # Convert to periods and filter by valid range
    periods = 1.0 / frequencies_pos
    valid_range = (periods >= min_period) & (periods <= max_period)

    valid_periods = periods[valid_range]
    valid_amplitudes = amplitudes[valid_range]
    valid_frequencies = frequencies_pos[valid_range]

    # Find top N by amplitude
    if len(valid_amplitudes) < n_cycles:
        n_cycles = len(valid_amplitudes)

    top_indices = np.argsort(valid_amplitudes)[-n_cycles:][::-1]

    candidates = []
    for idx in top_indices:
        candidates.append({
            'period_days': valid_periods[idx],
            'frequency': valid_frequencies[idx],
            'amplitude': valid_amplitudes[idx],
            'strength_normalized': valid_amplitudes[idx] / np.max(valid_amplitudes)
        })

    return candidates


def bandpass_filter(data, target_period, bandwidth_factor=0.3, fs=1.0):
    """
    Step 2: Extract cyclic component using bandpass filter

    Args:
        data: Input time series
        target_period: Target cycle period in days
        bandwidth_factor: Bandwidth as fraction of target frequency (0.3 = ±30%)
        fs: Sampling frequency (1.0 for daily data)

    Returns:
        Filtered cyclic component
    """
    target_freq = 1.0 / target_period

    # Calculate frequency band
    bandwidth = target_freq * bandwidth_factor
    low_freq = max(target_freq - bandwidth, 0.001)  # Avoid zero
    high_freq = target_freq + bandwidth

    # Normalize frequencies for Butterworth filter (Nyquist frequency = fs/2)
    nyquist = fs / 2.0
    low_normalized = low_freq / nyquist
    high_normalized = high_freq / nyquist

    # Ensure normalized frequencies are in valid range (0, 1)
    low_normalized = np.clip(low_normalized, 0.001, 0.999)
    high_normalized = np.clip(high_normalized, 0.001, 0.999)

    # Design bandpass filter
    try:
        b, a = butter(N=3, Wn=[low_normalized, high_normalized], btype='band')
        filtered = filtfilt(b, a, data)
        return filtered
    except Exception as e:
        print(f"  Warning: Filter failed for period {target_period:.1f} days: {e}")
        return np.zeros_like(data)


def generate_theoretical_cycle(period, n_points, phase_shift=0):
    """
    Step 3: Generate theoretical sinusoidal cycle

    Args:
        period: Cycle period in days
        n_points: Number of data points
        phase_shift: Phase shift in radians

    Returns:
        Theoretical cycle signal
    """
    t = np.arange(n_points)
    theoretical = np.sin(2 * np.pi * t / period + phase_shift)
    return theoretical


def calculate_cycle_activity(extracted_cycle, theoretical_cycle, window_size=None):
    """
    Step 4: Cycle Highlighter - Calculate activity by comparing
    theoretical cycle with extracted cycle

    Uses rolling correlation to determine when cycle is "active" (in sync)

    Args:
        extracted_cycle: Cyclic component extracted from data
        theoretical_cycle: Pure sinusoidal wave
        window_size: Window size for rolling correlation (defaults to 1 cycle period)

    Returns:
        activity_score: Rolling correlation (1 = perfect alignment, -1 = inverse, 0 = no correlation)
        is_active: Boolean array indicating active periods
        activity_threshold: Threshold used to determine activity
    """
    if window_size is None:
        window_size = len(extracted_cycle) // 10  # Default to 10% of data length

    window_size = max(window_size, 20)  # Minimum window
    window_size = min(window_size, len(extracted_cycle) // 2)  # Maximum window

    # Calculate rolling correlation
    n = len(extracted_cycle)
    activity_score = np.zeros(n)

    for i in range(window_size, n):
        start_idx = i - window_size

        window_extracted = extracted_cycle[start_idx:i]
        window_theoretical = theoretical_cycle[start_idx:i]

        # Normalize windows
        if np.std(window_extracted) > 0 and np.std(window_theoretical) > 0:
            corr = np.corrcoef(window_extracted, window_theoretical)[0, 1]
            activity_score[i] = corr
        else:
            activity_score[i] = 0

    # Fill initial values
    activity_score[:window_size] = activity_score[window_size]

    # Determine activity threshold (correlation > 0.5 means active)
    activity_threshold = 0.5
    is_active = activity_score > activity_threshold

    return activity_score, is_active, activity_threshold


def optimize_phase_alignment(extracted_cycle, period):
    """
    Find optimal phase shift for theoretical cycle to maximize correlation

    Args:
        extracted_cycle: Extracted cyclic component
        period: Cycle period

    Returns:
        optimal_phase: Best phase shift in radians
        max_correlation: Maximum correlation achieved
    """
    n = len(extracted_cycle)
    phases = np.linspace(0, 2*np.pi, 36)  # Try 36 different phases (every 10 degrees)

    max_corr = -1
    optimal_phase = 0

    for phase in phases:
        theoretical = generate_theoretical_cycle(period, n, phase)

        # Calculate correlation
        if np.std(extracted_cycle) > 0 and np.std(theoretical) > 0:
            corr = np.corrcoef(extracted_cycle, theoretical)[0, 1]

            if corr > max_corr:
                max_corr = corr
                optimal_phase = phase

    return optimal_phase, max_corr


def calculate_persistence(is_active, recent_fraction=0.3):
    """
    Step 5: Calculate persistence - how long the cycle has been active

    Args:
        is_active: Boolean array of activity over time
        recent_fraction: Fraction of recent data to emphasize (0.3 = last 30%)

    Returns:
        overall_persistence: Percentage of time cycle was active (0-1)
        recent_persistence: Percentage in recent period (0-1)
        currently_active: Is cycle active in most recent data
    """
    overall_persistence = np.mean(is_active)

    # Recent persistence (last 30% of data by default)
    recent_window = int(len(is_active) * recent_fraction)
    if recent_window > 0:
        recent_persistence = np.mean(is_active[-recent_window:])
    else:
        recent_persistence = overall_persistence

    # Currently active (last 10% of data)
    current_window = max(int(len(is_active) * 0.1), 5)
    currently_active = np.mean(is_active[-current_window:]) > 0.5

    return overall_persistence, recent_persistence, currently_active


def analyze_cycle_activity(data, candidate_cycle):
    """
    Complete cycle activity analysis pipeline

    Args:
        data: Detrended price data
        candidate_cycle: Candidate cycle info from FFT

    Returns:
        Activity analysis results
    """
    period = candidate_cycle['period_days']

    # Step 1: Extract cyclic component via bandpass filter
    extracted_cycle = bandpass_filter(data, period, bandwidth_factor=0.25)

    # Step 2: Optimize phase alignment
    optimal_phase, phase_correlation = optimize_phase_alignment(extracted_cycle, period)

    # Step 3: Generate theoretical cycle with optimal phase
    theoretical_cycle = generate_theoretical_cycle(period, len(data), optimal_phase)

    # Step 4: Calculate activity over time
    window_size = int(period)  # Use one full cycle as window
    activity_score, is_active, threshold = calculate_cycle_activity(
        extracted_cycle, theoretical_cycle, window_size
    )

    # Step 5: Calculate persistence
    overall_pers, recent_pers, currently_active = calculate_persistence(is_active)

    return {
        'period_days': period,
        'frequency': candidate_cycle['frequency'],
        'fft_amplitude': candidate_cycle['amplitude'],
        'fft_strength_normalized': candidate_cycle['strength_normalized'],
        'extracted_cycle': extracted_cycle,
        'theoretical_cycle': theoretical_cycle,
        'optimal_phase': optimal_phase,
        'phase_correlation': phase_correlation,
        'activity_score': activity_score,
        'is_active': is_active,
        'activity_threshold': threshold,
        'overall_persistence': overall_pers,
        'recent_persistence': recent_pers,
        'currently_active': currently_active
    }


def filter_active_cycles(cycle_analyses, min_persistence=0.4, min_recent_persistence=0.5,
                        require_currently_active=True):
    """
    Filter cycles to only keep those that are active

    Args:
        cycle_analyses: List of cycle analysis results
        min_persistence: Minimum overall persistence (0-1)
        min_recent_persistence: Minimum recent persistence (0-1)
        require_currently_active: Must be active in most recent data

    Returns:
        List of active cycles only
    """
    active_cycles = []

    for analysis in cycle_analyses:
        # Check persistence criteria
        passes_overall = analysis['overall_persistence'] >= min_persistence
        passes_recent = analysis['recent_persistence'] >= min_recent_persistence
        passes_current = analysis['currently_active'] if require_currently_active else True

        if passes_overall and passes_recent and passes_current:
            active_cycles.append(analysis)

    return active_cycles


def validate_data_window(data_length, longest_cycle_period, max_factor=3.0):
    """
    Step 6: Validate data window size (should not exceed 3x longest cycle)

    Args:
        data_length: Number of data points
        longest_cycle_period: Period of longest cycle in days
        max_factor: Maximum factor (default 3x)

    Returns:
        is_valid: Whether data window is appropriate
        recommended_length: Recommended maximum data length
        warning_message: Warning if data is too long
    """
    recommended_length = int(longest_cycle_period * max_factor)
    is_valid = data_length <= recommended_length

    warning_message = None
    if not is_valid:
        excess = data_length - recommended_length
        warning_message = (
            f"⚠ Data window ({data_length} days) exceeds recommended maximum "
            f"({recommended_length} days = {max_factor}x longest cycle of {longest_cycle_period:.0f} days).\n"
            f"  Excess: {excess} days. Consider using only recent {recommended_length} days."
        )

    return is_valid, recommended_length, warning_message


def create_activity_visualization(dates, detrended, cycle_analyses, active_cycles):
    """
    Create comprehensive visualization of cycle activity analysis
    """
    n_cycles = len(cycle_analyses)

    fig = plt.figure(figsize=(20, 4 * n_cycles))

    for i, analysis in enumerate(cycle_analyses):
        period = analysis['period_days']
        is_active_cycle = analysis in active_cycles

        # Row for each cycle
        base_idx = i * 3

        # 1. Extracted vs Theoretical Cycle
        ax1 = plt.subplot(n_cycles, 3, base_idx + 1)
        ax1.plot(dates, analysis['extracted_cycle'],
                label=f'Extracted (bandpass filtered)',
                color='blue', linewidth=1.5, alpha=0.7)
        ax1.plot(dates, analysis['theoretical_cycle'],
                label=f'Theoretical (phase optimized)',
                color='red', linewidth=1, linestyle='--', alpha=0.7)

        status = "✓ ACTIVE" if is_active_cycle else "✗ INACTIVE"
        color = 'green' if is_active_cycle else 'red'

        ax1.set_title(
            f'Cycle {i+1}: {period:.0f} days - {status}',
            fontsize=12, fontweight='bold', color=color
        )
        ax1.set_ylabel('Amplitude')
        ax1.legend(loc='upper right')
        ax1.grid(True, alpha=0.3)
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # 2. Activity Score Over Time
        ax2 = plt.subplot(n_cycles, 3, base_idx + 2)
        ax2.plot(dates, analysis['activity_score'],
                color='purple', linewidth=2, label='Activity Score')
        ax2.axhline(y=analysis['activity_threshold'],
                   color='red', linestyle='--', linewidth=2,
                   label=f'Activity Threshold ({analysis["activity_threshold"]})')
        ax2.fill_between(dates, analysis['activity_threshold'], 1.0,
                        where=analysis['is_active'],
                        color='green', alpha=0.2, label='Active Periods')

        ax2.set_title(f'Activity Score (Correlation)', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Correlation')
        ax2.set_ylim(-1, 1)
        ax2.legend(loc='upper right')
        ax2.grid(True, alpha=0.3)
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # 3. Statistics Panel
        ax3 = plt.subplot(n_cycles, 3, base_idx + 3)
        ax3.axis('off')

        stats_text = f"""
Cycle Statistics
{'='*40}

Period: {period:.1f} trading days
        ({period*7/5:.1f} calendar days)

FFT Analysis:
  Amplitude: {analysis['fft_amplitude']:.2f}
  Strength: {analysis['fft_strength_normalized']*100:.1f}%

Phase Alignment:
  Optimal Phase: {np.degrees(analysis['optimal_phase']):.1f}°
  Correlation: {analysis['phase_correlation']:.3f}

Activity & Persistence:
  Overall: {analysis['overall_persistence']*100:.1f}%
  Recent: {analysis['recent_persistence']*100:.1f}%
  Currently Active: {'YES' if analysis['currently_active'] else 'NO'}

Status: {'ACTIVE - Use for forecast' if is_active_cycle else 'INACTIVE - Exclude from forecast'}
        """

        bg_color = 'lightgreen' if is_active_cycle else 'lightcoral'
        ax3.text(0.1, 0.95, stats_text.strip(),
                transform=ax3.transAxes,
                fontsize=10,
                verticalalignment='top',
                fontfamily='monospace',
                bbox=dict(boxstyle='round', facecolor=bg_color, alpha=0.3))

    plt.tight_layout()
    plt.savefig('/home/imagda/_invest2024/python/cycles/nvda_cycle_activity_analysis.png',
                dpi=300, bbox_inches='tight')
    print("\n✓ Cycle activity visualization saved to: nvda_cycle_activity_analysis.png")


def main():
    """Main analysis pipeline"""

    print("="*80)
    print("NVDA CYCLE ACTIVITY DETECTION - Lars von Thienen Method")
    print("="*80)

    # Load data
    print("\n[1/7] Loading data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df = load_data(filepath)
    dates = df['Date'].values
    prices = df['Close'].values

    print(f"  ✓ Loaded {len(prices)} trading days")
    print(f"  ✓ Date range: {dates[0]} to {dates[-1]}")

    # Detrend
    print("\n[2/7] Detrending data...")
    detrended, trend, model = detrend_data(prices)
    print(f"  ✓ Linear trend removed")

    # Detect candidate cycles using FFT
    print("\n[3/7] Detecting candidate cycles (FFT - Frequency Domain)...")
    candidates = detect_candidate_cycles_fft(detrended, n_cycles=5)

    print(f"\n  Found {len(candidates)} candidate cycles:")
    for i, cand in enumerate(candidates, 1):
        print(f"  {i}. Period: {cand['period_days']:.1f} days, "
              f"Amplitude: {cand['amplitude']:.2f}, "
              f"Strength: {cand['strength_normalized']*100:.1f}%")

    # Validate data window
    print("\n[4/7] Validating data window size...")
    longest_period = max(c['period_days'] for c in candidates)
    is_valid, recommended_len, warning = validate_data_window(
        len(detrended), longest_period, max_factor=3.0
    )

    if is_valid:
        print(f"  ✓ Data window size ({len(detrended)} days) is appropriate")
        print(f"    (≤ {recommended_len} days = 3x longest cycle)")
    else:
        print(f"\n{warning}\n")

    # Analyze cycle activity
    print("\n[5/7] Analyzing cycle activity (Time Domain Validation)...")
    cycle_analyses = []

    for i, candidate in enumerate(candidates, 1):
        print(f"\n  Analyzing Cycle {i}: {candidate['period_days']:.1f} days...")
        analysis = analyze_cycle_activity(detrended, candidate)
        cycle_analyses.append(analysis)

        print(f"    Phase correlation: {analysis['phase_correlation']:.3f}")
        print(f"    Overall persistence: {analysis['overall_persistence']*100:.1f}%")
        print(f"    Recent persistence: {analysis['recent_persistence']*100:.1f}%")
        print(f"    Currently active: {'YES' if analysis['currently_active'] else 'NO'}")

    # Filter to active cycles only
    print("\n[6/7] Filtering to active cycles only...")
    active_cycles = filter_active_cycles(
        cycle_analyses,
        min_persistence=0.4,          # 40% overall
        min_recent_persistence=0.5,   # 50% recent
        require_currently_active=True
    )

    print(f"\n  Active cycles: {len(active_cycles)} of {len(cycle_analyses)}")

    if len(active_cycles) > 0:
        print("\n  ✓ Active Cycles for Forecasting:")
        for i, cycle in enumerate(active_cycles, 1):
            print(f"    {i}. Period: {cycle['period_days']:.1f} days "
                  f"(persistence: {cycle['recent_persistence']*100:.1f}%)")
    else:
        print("\n  ⚠ WARNING: No cycles meet activity criteria!")
        print("    Consider relaxing persistence thresholds or investigating data quality.")

    # Visualization
    print("\n[7/7] Creating visualizations...")
    create_activity_visualization(dates, detrended, cycle_analyses, active_cycles)

    # Summary
    print("\n" + "="*80)
    print("ANALYSIS SUMMARY")
    print("="*80)

    print(f"\nCandidate Cycles (from FFT): {len(candidates)}")
    print(f"Active Cycles (validated): {len(active_cycles)}")
    print(f"Inactive Cycles (filtered out): {len(cycle_analyses) - len(active_cycles)}")

    if len(active_cycles) < len(cycle_analyses):
        print("\n⚠ Key Insight:")
        print(f"  {len(cycle_analyses) - len(active_cycles)} cycle(s) were strong in FFT")
        print("  but are NOT currently active in the time domain.")
        print("  Using them for forecasting would reduce accuracy!")

    print("\n" + "="*80)
    print("RECOMMENDATIONS")
    print("="*80)

    if len(active_cycles) >= 2:
        print("\n✓ Good: Multiple active cycles detected")
        print("  → Use these cycles for forecasting")
        print("  → Confidence: MEDIUM to HIGH")
    elif len(active_cycles) == 1:
        print("\n⚠ Caution: Only 1 active cycle detected")
        print("  → Single-cycle forecasts have higher uncertainty")
        print("  → Confidence: MEDIUM")
    else:
        print("\n✗ Warning: No active cycles detected")
        print("  → Market may be in transition or trending phase")
        print("  → Cycle-based forecasting not recommended")
        print("  → Consider other analysis methods")

    print("\n" + "="*80)

    return cycle_analyses, active_cycles


if __name__ == "__main__":
    main()
