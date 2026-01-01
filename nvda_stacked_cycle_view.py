"""
NVDA Stacked Cycle View - Vertical Layout
Author: Claude Code
Description: Creates a vertically stacked visualization showing:
             - Original price
             - Detrended price
             - Each cycle signal + its phase (paired)
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')

import sys
sys.path.insert(0, '/home/imagda/_invest2024/python/cycles')
from nvda_cycle_activity_detector import (
    load_data, detrend_data, detect_candidate_cycles_fft,
    analyze_cycle_activity, filter_active_cycles
)


def calculate_phase_degrees(cycle, time_points):
    """
    Calculate phase in degrees for visualization

    Args:
        cycle: Cycle dict with frequency and phase
        time_points: Array of time indices

    Returns:
        Array of phase angles in degrees (0-360)
    """
    freq = cycle['frequency']
    phase_shift = cycle['optimal_phase']

    # Calculate phase at each time point
    phase_radians = (2 * np.pi * freq * time_points + phase_shift) % (2 * np.pi)
    phase_degrees = np.degrees(phase_radians)

    return phase_degrees


def define_segment_scores():
    """
    Define scoring system for each of the 16 phase segments
    Based on Dynamic Cycle Phasing methodology
    """
    segment_scores = {
        0: -100, 1: -100, 2: -80,   # Bottom zone
        3: -60, 4: -30, 5: 0,        # Early uptrend
        6: 30, 7: 50, 8: 60,         # Mid uptrend
        9: 80, 10: 95,               # Approaching top
        11: 100, 12: 100,            # Top zone
        13: 60, 14: 0,               # Early downtrend
        15: -60                       # Late downtrend
    }
    return segment_scores


def calculate_phasing_oscillator(cycles, time_points):
    """
    Calculate combined dynamic cycle phasing score

    Args:
        cycles: List of cycle dicts
        time_points: Array of time indices

    Returns:
        Array of combined phasing scores for each time point

    Note: Phase is shifted by 90° (π/2) to align segment scoring with cycle amplitude.
    When cycle amplitude peaks (sin=+1 at 90°), oscillator should read 180° (top segment = +100).
    """
    segment_scores = define_segment_scores()
    n_points = len(time_points)
    combined_score = np.zeros(n_points)

    for cycle in cycles:
        freq = cycle['frequency']
        phase_shift = cycle['optimal_phase']

        # Add π/2 (90°) to shift: sin(90°)=peak → oscillator reads 180°=top segment
        phase_radians = (2 * np.pi * freq * time_points + phase_shift + np.pi/2) % (2 * np.pi)

        # Convert to segment and score
        for i, phase in enumerate(phase_radians):
            seg_size = 2 * np.pi / 16
            segment = int(phase // seg_size) % 16
            score = segment_scores.get(segment, 0)
            combined_score[i] += score

    return combined_score


def reconstruct_single_cycle(cycle, time_points, n_total):
    """
    Reconstruct a single cycle signal

    Args:
        cycle: Cycle dict
        time_points: Time indices
        n_total: Total number of points (for normalization)

    Returns:
        Reconstructed cycle signal
    """
    freq = cycle['frequency']
    amp = cycle['fft_amplitude']
    phase = cycle['optimal_phase']

    signal = amp * np.sin(2 * np.pi * freq * time_points + phase)
    signal = signal / n_total * 2

    return signal


def create_stacked_cycle_view(dates, prices, detrended, active_cycles,
                              forecast_horizon_months):
    """
    Create vertically stacked view of all cycles with their phases

    Layout:
    - Panel 1: Original Price
    - Panel 2: Detrended Price
    - Panel 3: Phasing Oscillator
    - For each cycle:
      - Panel N: Cycle signal
      - Panel N+1: Cycle phase (0-360°)
    """
    n_cycles = len(active_cycles)

    # Calculate number of rows: 3 (price + detrended + oscillator) + 2*n_cycles (signal + phase per cycle)
    n_rows = 3 + (2 * n_cycles)

    # Create figure with appropriate height
    fig, axes = plt.subplots(n_rows, 1, figsize=(20, 4 * n_rows),
                            sharex=True)

    # Ensure axes is always a list
    if n_rows == 1:
        axes = [axes]

    time_points = np.arange(len(prices))
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']

    # ========================================================================
    # Panel 1: Original Price
    # ========================================================================
    ax_idx = 0
    axes[ax_idx].plot(dates, prices, 'b-', linewidth=2, alpha=0.8)

    # Add trend line
    X = np.arange(len(prices)).reshape(-1, 1)
    model = LinearRegression()
    model.fit(X, prices.reshape(-1, 1))
    trend = model.predict(X).flatten()
    axes[ax_idx].plot(dates, trend, 'r--', linewidth=1.5, alpha=0.6, label='Trend')

    axes[ax_idx].set_title('Original NVDA Price', fontsize=14, fontweight='bold')
    axes[ax_idx].set_ylabel('Price ($)', fontsize=12)
    axes[ax_idx].legend(loc='upper left', fontsize=10)
    axes[ax_idx].grid(True, alpha=0.3)

    # ========================================================================
    # Panel 2: Detrended Price
    # ========================================================================
    ax_idx = 1
    axes[ax_idx].plot(dates, detrended, 'g-', linewidth=2, alpha=0.8)
    axes[ax_idx].axhline(y=0, color='black', linestyle='-', linewidth=1)
    axes[ax_idx].fill_between(dates, detrended, 0, alpha=0.2, color='green')

    axes[ax_idx].set_title('Detrended Price (Pure Cycles)', fontsize=14, fontweight='bold')
    axes[ax_idx].set_ylabel('Detrended ($)', fontsize=12)
    axes[ax_idx].grid(True, alpha=0.3)

    # Add statistics box
    stats_text = f'Mean: {np.mean(detrended):.2f}\n'
    stats_text += f'Std: {np.std(detrended):.2f}\n'
    stats_text += f'Range: [{np.min(detrended):.2f}, {np.max(detrended):.2f}]'
    axes[ax_idx].text(0.02, 0.98, stats_text,
                     transform=axes[ax_idx].transAxes,
                     verticalalignment='top',
                     fontsize=9,
                     bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    # ========================================================================
    # Panel 3: Phasing Oscillator
    # ========================================================================
    ax_idx = 2

    # Calculate phasing oscillator
    phasing_score = calculate_phasing_oscillator(active_cycles, time_points)

    # Plot oscillator
    axes[ax_idx].plot(dates, phasing_score, 'purple', linewidth=2.5, alpha=0.8, label='Phasing Score')
    axes[ax_idx].axhline(y=0, color='black', linestyle='-', linewidth=1)

    # Threshold lines
    max_score = len(active_cycles) * 100
    threshold_high = max_score * 0.75  # 75% of max
    threshold_low = -max_score * 0.75  # 75% of min

    axes[ax_idx].axhline(y=threshold_high, color='green', linestyle='--',
                        linewidth=1.5, alpha=0.6, label=f'Bullish Threshold (+{threshold_high:.0f})')
    axes[ax_idx].axhline(y=threshold_low, color='red', linestyle='--',
                        linewidth=1.5, alpha=0.6, label=f'Bearish Threshold ({threshold_low:.0f})')

    # Shade bullish/bearish zones
    axes[ax_idx].fill_between(dates, phasing_score, 0,
                             where=phasing_score >= 0,
                             alpha=0.2, color='green', label='Bullish Zone')
    axes[ax_idx].fill_between(dates, phasing_score, 0,
                             where=phasing_score < 0,
                             alpha=0.2, color='red', label='Bearish Zone')

    axes[ax_idx].set_title('Dynamic Cycle Phasing Oscillator', fontsize=14, fontweight='bold')
    axes[ax_idx].set_ylabel('Phasing Score', fontsize=12)
    axes[ax_idx].legend(loc='upper left', fontsize=10)
    axes[ax_idx].grid(True, alpha=0.3)

    # Add current score indicator
    current_score = phasing_score[-1]
    if current_score > threshold_high:
        score_zone = "STRONG BULLISH"
        zone_color = 'darkgreen'
    elif current_score > 0:
        score_zone = "Bullish"
        zone_color = 'green'
    elif current_score < threshold_low:
        score_zone = "STRONG BEARISH"
        zone_color = 'darkred'
    else:
        score_zone = "Bearish"
        zone_color = 'red'

    score_text = f'Current: {current_score:.0f}\n{score_zone}'
    axes[ax_idx].text(0.98, 0.98, score_text,
                     transform=axes[ax_idx].transAxes,
                     verticalalignment='top',
                     horizontalalignment='right',
                     fontsize=11,
                     color=zone_color,
                     fontweight='bold',
                     bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

    # Add range indicator
    range_text = f'Range: [{-max_score:.0f}, +{max_score:.0f}]'
    axes[ax_idx].text(0.02, 0.02, range_text,
                     transform=axes[ax_idx].transAxes,
                     verticalalignment='bottom',
                     fontsize=9,
                     bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.5))

    # ========================================================================
    # For Each Cycle: Signal + Phase
    # ========================================================================
    for i, cycle in enumerate(active_cycles):
        period = cycle['period_days']
        persistence = cycle['recent_persistence']
        correlation = cycle['phase_correlation']
        color = colors[i % len(colors)]

        # ====================================================================
        # Cycle Signal Panel
        # ====================================================================
        ax_idx = 3 + (i * 2)  # 3, 5, 7, ...

        # Reconstruct cycle
        cycle_signal = reconstruct_single_cycle(cycle, time_points, len(prices))

        # Plot cycle signal
        axes[ax_idx].plot(dates, cycle_signal, color=color, linewidth=2.5, alpha=0.8)
        axes[ax_idx].axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # Shade positive/negative
        axes[ax_idx].fill_between(dates, cycle_signal, 0,
                                 where=cycle_signal >= 0,
                                 alpha=0.2, color='green', label='Bullish')
        axes[ax_idx].fill_between(dates, cycle_signal, 0,
                                 where=cycle_signal < 0,
                                 alpha=0.2, color='red', label='Bearish')

        # Title with cycle info
        title = f'Cycle {i+1}: {period:.0f} days '
        title += f'(Persistence: {persistence*100:.0f}%, Correlation: {correlation:.2f})'
        axes[ax_idx].set_title(title, fontsize=13, fontweight='bold', color=color)
        axes[ax_idx].set_ylabel('Amplitude', fontsize=11)
        axes[ax_idx].legend(loc='upper right', fontsize=9)
        axes[ax_idx].grid(True, alpha=0.3)

        # Add current amplitude value
        current_amp = cycle_signal[-1]
        amp_text = f'Current: {current_amp:+.2f}'
        axes[ax_idx].text(0.02, 0.98, amp_text,
                         transform=axes[ax_idx].transAxes,
                         verticalalignment='top',
                         fontsize=10,
                         bbox=dict(boxstyle='round',
                                 facecolor='lightgreen' if current_amp > 0 else 'lightcoral',
                                 alpha=0.6))

        # ====================================================================
        # Cycle Phase Panel
        # ====================================================================
        ax_idx = 4 + (i * 2)  # 4, 6, 8, ...

        # Calculate phase
        phase_degrees = calculate_phase_degrees(cycle, time_points)

        # Plot phase evolution
        axes[ax_idx].plot(dates, phase_degrees, color=color, linewidth=2, alpha=0.8)

        # Phase zone shading
        axes[ax_idx].axhspan(0, 90, alpha=0.1, color='green', label='Rising')
        axes[ax_idx].axhspan(90, 180, alpha=0.1, color='red', label='Falling')
        axes[ax_idx].axhspan(180, 270, alpha=0.1, color='green')
        axes[ax_idx].axhspan(270, 360, alpha=0.1, color='red')

        # Reference lines
        axes[ax_idx].axhline(y=0, color='black', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Bottom (0°/360°)')
        axes[ax_idx].axhline(y=90, color='blue', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Rising (90°)')
        axes[ax_idx].axhline(y=180, color='black', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Top (180°)')
        axes[ax_idx].axhline(y=270, color='blue', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Falling (270°)')

        # Title
        axes[ax_idx].set_title(f'Cycle {i+1} Phase - {period:.0f} days',
                              fontsize=13, fontweight='bold', color=color)
        axes[ax_idx].set_ylabel('Phase (degrees)', fontsize=11)
        axes[ax_idx].set_ylim(0, 360)
        axes[ax_idx].legend(loc='upper right', fontsize=8, ncol=2)
        axes[ax_idx].grid(True, alpha=0.3)

        # Current phase indicator
        current_phase = phase_degrees[-1]

        # Determine phase zone
        if current_phase < 45 or current_phase >= 315:
            phase_zone = "Bottom (Trough)"
            zone_color = 'darkred'
        elif 45 <= current_phase < 135:
            phase_zone = "Rising"
            zone_color = 'darkgreen'
        elif 135 <= current_phase < 225:
            phase_zone = "Top (Peak)"
            zone_color = 'darkblue'
        else:
            phase_zone = "Falling"
            zone_color = 'darkorange'

        phase_text = f'Current: {current_phase:.1f}°\n{phase_zone}'
        axes[ax_idx].text(0.02, 0.98, phase_text,
                         transform=axes[ax_idx].transAxes,
                         verticalalignment='top',
                         fontsize=10,
                         color=zone_color,
                         fontweight='bold',
                         bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        # Mark current position on the plot
        axes[ax_idx].plot(dates[-1], current_phase, 'o',
                         color=color, markersize=12,
                         markeredgecolor='black', markeredgewidth=2)

    # ========================================================================
    # Final touches
    # ========================================================================
    axes[-1].set_xlabel('Date', fontsize=12, fontweight='bold')

    # Add overall title
    fig.suptitle(f'NVDA Stacked Cycle View with Phasing Oscillator - {forecast_horizon_months}-Month Analysis ({n_cycles} Active Cycles)',
                fontsize=16, fontweight='bold', y=0.995)

    plt.tight_layout()

    save_path = f'/home/imagda/_invest2024/python/cycles/nvda_stacked_view_{forecast_horizon_months}month.png'
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Stacked cycle view saved to: nvda_stacked_view_{forecast_horizon_months}month.png")

    return save_path


def run_stacked_view(forecast_horizon_months):
    """Run stacked cycle view analysis"""

    print("="*80)
    print(f"NVDA STACKED CYCLE VIEW - {forecast_horizon_months}-MONTH")
    print("="*80)

    # Load data
    print("\n[1/4] Loading data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df_full = load_data(filepath)

    # Select data window
    if forecast_horizon_months == 3:
        optimal_days = 250
    else:
        optimal_days = 450

    if len(df_full) > optimal_days:
        df_selected = df_full.iloc[-optimal_days:]
    else:
        df_selected = df_full

    dates = df_selected['Date'].values
    prices = df_selected['Close'].values

    print(f"  ✓ Using {len(df_selected)} days")

    # Detrend
    print("\n[2/4] Detrending...")
    detrended, trend, model = detrend_data(prices)

    # Detect cycles
    print("\n[3/4] Detecting cycles...")

    if forecast_horizon_months == 3:
        min_period, max_period = 30, 150
    else:
        min_period, max_period = 40, 300

    candidates = detect_candidate_cycles_fft(
        detrended, n_cycles=5,
        min_period=min_period, max_period=max_period
    )

    cycle_analyses = []
    for candidate in candidates:
        analysis = analyze_cycle_activity(detrended, candidate)
        cycle_analyses.append(analysis)

    active_cycles = filter_active_cycles(
        cycle_analyses,
        min_persistence=0.4,
        min_recent_persistence=0.5,
        require_currently_active=True
    )

    print(f"  ✓ Active cycles: {len(active_cycles)}")
    for i, cycle in enumerate(active_cycles, 1):
        print(f"    {i}. {cycle['period_days']:.0f} days")

    # Create visualization
    print("\n[4/4] Creating stacked visualization...")
    save_path = create_stacked_cycle_view(
        dates, prices, detrended, active_cycles, forecast_horizon_months
    )

    print("\n" + "="*80)
    print("STACKED VIEW COMPLETE")
    print("="*80)
    print(f"\nFile: {save_path}")
    print(f"\nLayout:")
    print(f"  1. Original Price")
    print(f"  2. Detrended Price")
    print(f"  3. Phasing Oscillator")
    for i, cycle in enumerate(active_cycles, 1):
        print(f"  {3 + (i-1)*2 + 1}. Cycle {i} Signal ({cycle['period_days']:.0f}d)")
        print(f"  {3 + (i-1)*2 + 2}. Cycle {i} Phase")
    print("="*80)

    return active_cycles, save_path


def main():
    """Generate stacked views for both forecasts"""

    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    NVDA STACKED CYCLE VIEW - COMPREHENSIVE LAYOUT".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80 + "\n")

    # 3-month
    print("\n" + "▓"*80)
    print("▓  PART 1: 3-MONTH STACKED VIEW")
    print("▓"*80)

    active_3m, path_3m = run_stacked_view(forecast_horizon_months=3)

    print("\n\n")

    # 6-month
    print("▓"*80)
    print("▓  PART 2: 6-MONTH STACKED VIEW")
    print("▓"*80)

    active_6m, path_6m = run_stacked_view(forecast_horizon_months=6)

    # Summary
    print("\n\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    SUMMARY".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80)

    print(f"\n✓ Stacked views generated:")
    print(f"\n  3-Month: {path_3m}")
    print(f"    Cycles: {len(active_3m)}")
    print(f"    Panels: {3 + len(active_3m)*2} (1 price + 1 detrended + 1 oscillator + {len(active_3m)} cycles × 2)")

    print(f"\n  6-Month: {path_6m}")
    print(f"    Cycles: {len(active_6m)}")
    print(f"    Panels: {3 + len(active_6m)*2} (1 price + 1 detrended + 1 oscillator + {len(active_6m)} cycles × 2)")

    print("\n" + "█"*80)
    print("\nThis layout shows:")
    print("  ✓ Dynamic phasing oscillator (combined cycle score)")
    print("  ✓ Each cycle's signal (amplitude over time)")
    print("  ✓ Each cycle's phase (where it is in 0-360° rotation)")
    print("  ✓ Easy visual comparison of all cycles")
    print("  ✓ Phase zones: 0°=Bottom, 90°=Rising, 180°=Top, 270°=Falling")
    print("  ✓ Oscillator range: -100 to +100 per cycle (summed)")
    print("\n" + "█"*80)


if __name__ == "__main__":
    main()
