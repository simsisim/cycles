"""
NVDA Cycle Phasing Analysis - Complete Phase Interaction Study
Author: Claude Code
Description: Analyzes how cycles interact through their phases - reinforcing vs canceling
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')

import sys
sys.path.insert(0, '/home/imagda/_invest2024/python/cycles')
from nvda_cycle_activity_detector import (
    load_data, detrend_data, detect_candidate_cycles_fft,
    analyze_cycle_activity, filter_active_cycles
)


def calculate_phase_position(cycle, current_time):
    """
    Calculate current phase position of a cycle

    Returns:
        phase_angle: Current phase angle (0 to 2π)
        phase_degrees: Phase in degrees (0 to 360)
        phase_name: Description (Rising, Peak, Falling, Trough)
        phase_pct: Percentage through cycle (0-100)
    """
    period = cycle['period_days']
    freq = cycle['frequency']
    phase_shift = cycle['optimal_phase']

    # Calculate where we are in the cycle
    time_in_cycle = current_time % period
    phase_angle = (2 * np.pi * freq * current_time + phase_shift) % (2 * np.pi)
    phase_degrees = np.degrees(phase_angle)
    phase_pct = (time_in_cycle / period) * 100

    # Classify phase
    if phase_degrees < 45:
        phase_name = "Rising from Trough"
    elif phase_degrees < 135:
        phase_name = "Near Peak"
    elif phase_degrees < 225:
        phase_name = "Falling from Peak"
    else:
        phase_name = "Near Trough"

    # Calculate amplitude at current position
    amplitude = np.sin(phase_angle)

    return {
        'phase_angle': phase_angle,
        'phase_degrees': phase_degrees,
        'phase_name': phase_name,
        'phase_pct': phase_pct,
        'time_in_cycle': time_in_cycle,
        'amplitude': amplitude
    }


def calculate_phase_alignment(cycle1, cycle2, current_time):
    """
    Calculate how two cycles are aligned

    Returns:
        alignment_score: 1.0 = perfectly in phase, -1.0 = perfectly out of phase, 0 = 90° apart
        interaction: Description of interaction
    """
    phase1 = calculate_phase_position(cycle1, current_time)
    phase2 = calculate_phase_position(cycle2, current_time)

    # Phase difference
    phase_diff = abs(phase1['phase_angle'] - phase2['phase_angle'])
    if phase_diff > np.pi:
        phase_diff = 2 * np.pi - phase_diff

    # Alignment score (cosine of phase difference)
    alignment_score = np.cos(phase_diff)

    # Classify interaction
    phase_diff_degrees = np.degrees(phase_diff)

    if phase_diff_degrees < 30:
        interaction = "Strongly Reinforcing"
        effect = "Amplified moves"
    elif phase_diff_degrees < 60:
        interaction = "Reinforcing"
        effect = "Enhanced moves"
    elif phase_diff_degrees < 120:
        interaction = "Neutral"
        effect = "Independent moves"
    elif phase_diff_degrees < 150:
        interaction = "Canceling"
        effect = "Dampened moves"
    else:
        interaction = "Strongly Canceling"
        effect = "Opposing forces"

    return {
        'phase_diff': phase_diff,
        'phase_diff_degrees': phase_diff_degrees,
        'alignment_score': alignment_score,
        'interaction': interaction,
        'effect': effect
    }


def project_phase_evolution(cycle, current_time, forecast_days):
    """
    Project how phase will evolve over forecast period

    Returns:
        times: Array of time points
        phases: Array of phase angles
        amplitudes: Array of cycle amplitudes
        turning_points: Dict of peaks and troughs
    """
    times = np.arange(current_time, current_time + forecast_days)
    phases = []
    amplitudes = []

    freq = cycle['frequency']
    phase_shift = cycle['optimal_phase']

    for t in times:
        phase_angle = (2 * np.pi * freq * t + phase_shift) % (2 * np.pi)
        amplitude = np.sin(phase_angle)
        phases.append(phase_angle)
        amplitudes.append(amplitude)

    phases = np.array(phases)
    amplitudes = np.array(amplitudes)

    # Find turning points
    peaks = []
    troughs = []

    for i in range(1, len(amplitudes) - 1):
        if amplitudes[i] > amplitudes[i-1] and amplitudes[i] > amplitudes[i+1]:
            if amplitudes[i] > 0.7:  # Significant peak
                peaks.append((i, times[i], amplitudes[i]))

        if amplitudes[i] < amplitudes[i-1] and amplitudes[i] < amplitudes[i+1]:
            if amplitudes[i] < -0.7:  # Significant trough
                troughs.append((i, times[i], amplitudes[i]))

    return {
        'times': times,
        'phases': phases,
        'amplitudes': amplitudes,
        'peaks': peaks,
        'troughs': troughs
    }


def create_phasing_visualization(dates, prices, detrended, active_cycles, forecast_horizon_months, forecast_days=60):
    """
    Create comprehensive phasing analysis visualization
    """
    n_cycles = len(active_cycles)
    current_time = len(prices)

    # Create figure with optimal layout
    fig = plt.figure(figsize=(24, 8 * (n_cycles + 3)))

    colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']

    # ============================================================================
    # Row 1: Overall Phase Interaction Overview
    # ============================================================================

    # Panel 1: Phase Clock Diagram - Current Position
    ax1 = plt.subplot(n_cycles + 3, 3, 1)
    ax1.set_xlim(-1.5, 1.5)
    ax1.set_ylim(-1.5, 1.5)
    ax1.set_aspect('equal')

    # Draw clock circle
    circle = Circle((0, 0), 1, fill=False, color='black', linewidth=2)
    ax1.add_patch(circle)

    # Add quadrant labels
    ax1.text(1.2, 0, 'Peak\n(0°/360°)', ha='left', va='center', fontsize=10, fontweight='bold')
    ax1.text(0, 1.2, 'Rising\n(90°)', ha='center', va='bottom', fontsize=10, fontweight='bold')
    ax1.text(-1.2, 0, 'Trough\n(180°)', ha='right', va='center', fontsize=10, fontweight='bold')
    ax1.text(0, -1.2, 'Falling\n(270°)', ha='center', va='top', fontsize=10, fontweight='bold')

    # Plot each cycle's current phase
    for i, cycle in enumerate(active_cycles):
        phase_info = calculate_phase_position(cycle, current_time)
        angle = phase_info['phase_angle']

        x = np.cos(angle)
        y = np.sin(angle)

        # Arrow from center to current position
        ax1.arrow(0, 0, x*0.9, y*0.9, head_width=0.1, head_length=0.1,
                 fc=colors[i % len(colors)], ec=colors[i % len(colors)], linewidth=2)

        # Label
        period = cycle['period_days']
        ax1.text(x*1.1, y*1.1, f"{period:.0f}d",
                ha='center', va='center', fontsize=9,
                color=colors[i % len(colors)], fontweight='bold',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

    ax1.set_title('Phase Clock - Current Positions', fontsize=14, fontweight='bold')
    ax1.axis('off')

    # Panel 2: Phase Alignment Matrix
    ax2 = plt.subplot(n_cycles + 3, 3, 2)

    if n_cycles > 1:
        # Create alignment matrix
        alignment_matrix = np.zeros((n_cycles, n_cycles))

        for i in range(n_cycles):
            for j in range(n_cycles):
                if i == j:
                    alignment_matrix[i, j] = 1.0
                else:
                    alignment = calculate_phase_alignment(
                        active_cycles[i], active_cycles[j], current_time
                    )
                    alignment_matrix[i, j] = alignment['alignment_score']

        # Plot heatmap
        im = ax2.imshow(alignment_matrix, cmap='RdYlGn', vmin=-1, vmax=1, aspect='auto')

        # Labels
        cycle_labels = [f"{c['period_days']:.0f}d" for c in active_cycles]
        ax2.set_xticks(range(n_cycles))
        ax2.set_yticks(range(n_cycles))
        ax2.set_xticklabels(cycle_labels, fontsize=10)
        ax2.set_yticklabels(cycle_labels, fontsize=10)

        # Add text annotations
        for i in range(n_cycles):
            for j in range(n_cycles):
                if i != j:
                    text = ax2.text(j, i, f'{alignment_matrix[i, j]:.2f}',
                                   ha='center', va='center', color='black', fontsize=9)

        plt.colorbar(im, ax=ax2, label='Alignment Score')
        ax2.set_title('Phase Alignment Matrix\n(1=In Phase, -1=Out of Phase)',
                     fontsize=14, fontweight='bold')
    else:
        ax2.text(0.5, 0.5, 'Need 2+ cycles\nfor alignment analysis',
                ha='center', va='center', fontsize=12,
                transform=ax2.transAxes)
        ax2.axis('off')

    # Panel 3: Phase Interaction Summary
    ax3 = plt.subplot(n_cycles + 3, 3, 3)
    ax3.axis('off')

    summary_lines = []
    summary_lines.append("═══ CURRENT PHASE POSITIONS ═══\n")

    for i, cycle in enumerate(active_cycles):
        phase_info = calculate_phase_position(cycle, current_time)
        period = cycle['period_days']

        summary_lines.append(f"Cycle {i+1}: {period:.0f} days")
        summary_lines.append(f"  Phase: {phase_info['phase_degrees']:.0f}°")
        summary_lines.append(f"  Position: {phase_info['phase_name']}")
        summary_lines.append(f"  Progress: {phase_info['phase_pct']:.0f}%")
        summary_lines.append(f"  Amplitude: {phase_info['amplitude']:+.2f}")
        summary_lines.append("")

    if n_cycles > 1:
        summary_lines.append("═══ PHASE INTERACTIONS ═══\n")
        for i in range(n_cycles):
            for j in range(i+1, n_cycles):
                alignment = calculate_phase_alignment(
                    active_cycles[i], active_cycles[j], current_time
                )

                p1 = active_cycles[i]['period_days']
                p2 = active_cycles[j]['period_days']

                summary_lines.append(f"{p1:.0f}d ↔ {p2:.0f}d:")
                summary_lines.append(f"  {alignment['interaction']}")
                summary_lines.append(f"  Diff: {alignment['phase_diff_degrees']:.0f}°")
                summary_lines.append(f"  Effect: {alignment['effect']}")
                summary_lines.append("")

    summary_text = '\n'.join(summary_lines)

    ax3.text(0.05, 0.95, summary_text,
            transform=ax3.transAxes,
            verticalalignment='top',
            fontsize=9,
            fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    # ============================================================================
    # Row 2: Combined Phase Evolution
    # ============================================================================

    ax4 = plt.subplot(n_cycles + 3, 3, 4)

    # Plot combined amplitude over time
    historical_time = np.arange(len(prices))
    combined_signal = np.zeros(len(historical_time))

    for cycle in active_cycles:
        freq = cycle['frequency']
        phase = cycle['optimal_phase']
        amp = cycle['fft_amplitude']

        cycle_signal = amp * np.sin(2 * np.pi * freq * historical_time + phase)
        combined_signal += cycle_signal

    combined_signal = combined_signal / len(historical_time) * 2

    ax4.plot(dates, combined_signal, 'purple', linewidth=2, label='Combined Cycles')
    ax4.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # Mark current position
    ax4.axvline(x=dates[-1], color='red', linestyle='--', linewidth=2, label='Now')

    ax4.set_title('Combined Cycle Amplitude (All Phases)', fontsize=14, fontweight='bold')
    ax4.set_xlabel('Date', fontsize=12)
    ax4.set_ylabel('Combined Amplitude', fontsize=12)
    ax4.legend(loc='best')
    ax4.grid(True, alpha=0.3)

    # Panel 5: Phase Evolution Forecast
    ax5 = plt.subplot(n_cycles + 3, 3, 5)

    # Project forward
    forecast_time = np.arange(current_time, current_time + forecast_days)
    forecast_combined = np.zeros(len(forecast_time))

    for cycle in active_cycles:
        freq = cycle['frequency']
        phase = cycle['optimal_phase']
        amp = cycle['fft_amplitude']

        cycle_signal = amp * np.sin(2 * np.pi * freq * forecast_time + phase)
        forecast_combined += cycle_signal

    forecast_combined = forecast_combined / len(forecast_time) * 2

    # Create forecast dates
    last_date = dates[-1]
    forecast_dates = pd.date_range(start=last_date, periods=forecast_days+1, freq='D')[1:]

    # Plot recent + forecast
    recent_days = min(60, len(dates))
    ax5.plot(dates[-recent_days:], combined_signal[-recent_days:],
            'purple', linewidth=2, label='Recent Actual')
    ax5.plot(forecast_dates, forecast_combined,
            'red', linewidth=2, linestyle='--', label='Forecast')
    ax5.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax5.axvline(x=dates[-1], color='black', linestyle='--', linewidth=2)

    ax5.set_title(f'Phase-Based Forecast: Next {forecast_days} Days', fontsize=14, fontweight='bold')
    ax5.set_xlabel('Date', fontsize=12)
    ax5.set_ylabel('Combined Amplitude', fontsize=12)
    ax5.legend(loc='best')
    ax5.grid(True, alpha=0.3)

    # Panel 6: Reinforcement/Cancellation Zones
    ax6 = plt.subplot(n_cycles + 3, 3, 6)

    if n_cycles > 1:
        # Calculate alignment over forecast period
        alignment_over_time = []

        for t in forecast_time:
            total_alignment = 0
            pair_count = 0

            for i in range(n_cycles):
                for j in range(i+1, n_cycles):
                    alignment = calculate_phase_alignment(
                        active_cycles[i], active_cycles[j], t
                    )
                    total_alignment += alignment['alignment_score']
                    pair_count += 1

            avg_alignment = total_alignment / pair_count if pair_count > 0 else 0
            alignment_over_time.append(avg_alignment)

        alignment_over_time = np.array(alignment_over_time)

        ax6.plot(forecast_dates, alignment_over_time, 'navy', linewidth=2)
        ax6.fill_between(forecast_dates, 0, alignment_over_time,
                        where=alignment_over_time > 0,
                        color='green', alpha=0.3, label='Reinforcing')
        ax6.fill_between(forecast_dates, alignment_over_time, 0,
                        where=alignment_over_time < 0,
                        color='red', alpha=0.3, label='Canceling')

        ax6.axhline(y=0, color='black', linestyle='-', linewidth=1)
        ax6.set_ylim(-1, 1)

        ax6.set_title('Phase Alignment Forecast\n(Reinforcement vs Cancellation)',
                     fontsize=14, fontweight='bold')
        ax6.set_xlabel('Date', fontsize=12)
        ax6.set_ylabel('Avg Alignment Score', fontsize=12)
        ax6.legend(loc='best')
        ax6.grid(True, alpha=0.3)
    else:
        ax6.text(0.5, 0.5, 'Need 2+ cycles\nfor alignment forecast',
                ha='center', va='center', fontsize=12,
                transform=ax6.transAxes)
        ax6.axis('off')

    # ============================================================================
    # Rows 3+: Individual Cycle Phase Evolution
    # ============================================================================

    for i, cycle in enumerate(active_cycles):
        row_idx = i + 3
        period = cycle['period_days']

        # Panel 1: Full Cycle Visualization
        ax_left = plt.subplot(n_cycles + 3, 3, (row_idx - 1) * 3 + 1)

        # Draw two complete cycles
        cycle_x = np.linspace(0, period * 2, 1000)
        cycle_y = np.sin(2 * np.pi * cycle_x / period)

        ax_left.plot(cycle_x, cycle_y, color=colors[i % len(colors)], linewidth=2)
        ax_left.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # Mark current position
        phase_info = calculate_phase_position(cycle, current_time)
        current_x = phase_info['time_in_cycle']
        current_y = phase_info['amplitude']

        ax_left.plot(current_x, current_y, 'ro', markersize=20,
                    markeredgecolor='black', markeredgewidth=2, label='Current Position')

        # Shade quadrants
        ax_left.axvspan(0, period*0.25, alpha=0.1, color='green', label='Rising')
        ax_left.axvspan(period*0.25, period*0.75, alpha=0.1, color='yellow', label='Falling')
        ax_left.axvspan(period*0.75, period, alpha=0.1, color='green')

        ax_left.set_title(f'Cycle {i+1}: {period:.0f}d - Current Phase Position',
                         fontsize=12, fontweight='bold', color=colors[i % len(colors)])
        ax_left.set_xlabel('Days into Cycle', fontsize=10)
        ax_left.set_ylabel('Amplitude', fontsize=10)
        ax_left.legend(loc='upper right', fontsize=9)
        ax_left.grid(True, alpha=0.3)

        # Add phase info
        phase_text = f"Phase: {phase_info['phase_degrees']:.0f}°\n"
        phase_text += f"{phase_info['phase_name']}\n"
        phase_text += f"Progress: {phase_info['phase_pct']:.0f}%"

        ax_left.text(0.02, 0.98, phase_text,
                    transform=ax_left.transAxes,
                    verticalalignment='top',
                    fontsize=9,
                    bbox=dict(boxstyle='round', facecolor=colors[i % len(colors)], alpha=0.3))

        # Panel 2: Phase Evolution Over History
        ax_mid = plt.subplot(n_cycles + 3, 3, (row_idx - 1) * 3 + 2)

        # Calculate phase over historical period
        freq = cycle['frequency']
        phase_shift = cycle['optimal_phase']

        historical_phases = []
        for t in historical_time:
            phase = (2 * np.pi * freq * t + phase_shift) % (2 * np.pi)
            historical_phases.append(np.degrees(phase))

        historical_phases = np.array(historical_phases)

        # Plot phase evolution
        ax_mid.plot(dates, historical_phases, color=colors[i % len(colors)], linewidth=1.5)

        # Shade phase regions
        ax_mid.axhspan(0, 90, alpha=0.1, color='green', label='Rising')
        ax_mid.axhspan(90, 180, alpha=0.1, color='red', label='Falling')
        ax_mid.axhspan(180, 270, alpha=0.1, color='green')
        ax_mid.axhspan(270, 360, alpha=0.1, color='red')

        ax_mid.axhline(y=0, color='black', linestyle='--', linewidth=0.5, alpha=0.5)
        ax_mid.axhline(y=180, color='black', linestyle='--', linewidth=0.5, alpha=0.5)

        ax_mid.set_title(f'Cycle {i+1}: Phase Evolution Over Time',
                        fontsize=12, fontweight='bold')
        ax_mid.set_xlabel('Date', fontsize=10)
        ax_mid.set_ylabel('Phase (degrees)', fontsize=10)
        ax_mid.set_ylim(0, 360)
        ax_mid.grid(True, alpha=0.3)

        # Panel 3: Future Phase Evolution
        ax_right = plt.subplot(n_cycles + 3, 3, (row_idx - 1) * 3 + 3)

        # Project phase forward
        projection = project_phase_evolution(cycle, current_time, forecast_days)

        future_phases = [np.degrees(p) for p in projection['phases']]

        ax_right.plot(forecast_dates, future_phases, color=colors[i % len(colors)],
                     linewidth=2, linestyle='--')

        # Mark turning points
        for peak_idx, peak_time, peak_amp in projection['peaks']:
            peak_date = forecast_dates[peak_idx]
            ax_right.plot(peak_date, np.degrees(projection['phases'][peak_idx]),
                         'rv', markersize=12, markeredgecolor='darkred', markeredgewidth=2)
            ax_right.annotate('Peak', xy=(peak_date, np.degrees(projection['phases'][peak_idx])),
                            xytext=(0, 10), textcoords='offset points',
                            fontsize=8, ha='center',
                            bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7))

        for trough_idx, trough_time, trough_amp in projection['troughs']:
            trough_date = forecast_dates[trough_idx]
            ax_right.plot(trough_date, np.degrees(projection['phases'][trough_idx]),
                         'g^', markersize=12, markeredgecolor='darkgreen', markeredgewidth=2)
            ax_right.annotate('Trough', xy=(trough_date, np.degrees(projection['phases'][trough_idx])),
                            xytext=(0, -15), textcoords='offset points',
                            fontsize=8, ha='center',
                            bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.7))

        # Shade phase regions
        ax_right.axhspan(0, 90, alpha=0.1, color='green')
        ax_right.axhspan(90, 180, alpha=0.1, color='red')
        ax_right.axhspan(180, 270, alpha=0.1, color='green')
        ax_right.axhspan(270, 360, alpha=0.1, color='red')

        ax_right.set_title(f'Cycle {i+1}: Forecast Phase Evolution ({forecast_days}d)',
                          fontsize=12, fontweight='bold')
        ax_right.set_xlabel('Date', fontsize=10)
        ax_right.set_ylabel('Phase (degrees)', fontsize=10)
        ax_right.set_ylim(0, 360)
        ax_right.grid(True, alpha=0.3)

        # Add turning point count
        tp_text = f"Peaks: {len(projection['peaks'])}\n"
        tp_text += f"Troughs: {len(projection['troughs'])}"

        ax_right.text(0.02, 0.98, tp_text,
                     transform=ax_right.transAxes,
                     verticalalignment='top',
                     fontsize=9,
                     bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5))

    plt.tight_layout()

    save_path = f'/home/imagda/_invest2024/python/cycles/nvda_phasing_analysis_{forecast_horizon_months}month.png'
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Phasing analysis saved to: nvda_phasing_analysis_{forecast_horizon_months}month.png")

    return save_path


def run_phasing_analysis(forecast_horizon_months):
    """Run complete phasing analysis"""

    print("="*80)
    print(f"NVDA CYCLE PHASING ANALYSIS - {forecast_horizon_months}-MONTH FORECAST")
    print("="*80)

    forecast_days = forecast_horizon_months * 21

    # Load data
    print("\n[1/4] Loading data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df_full = load_data(filepath)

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

    # Detect and analyze cycles
    print("\n[3/4] Detecting and analyzing cycles...")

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

    # Analyze phasing
    print("\n[4/4] Analyzing phase interactions...")

    current_time = len(prices)

    for i, cycle in enumerate(active_cycles, 1):
        phase_info = calculate_phase_position(cycle, current_time)
        print(f"\n  Cycle {i}: {cycle['period_days']:.0f} days")
        print(f"    Phase: {phase_info['phase_degrees']:.0f}° ({phase_info['phase_name']})")
        print(f"    Amplitude: {phase_info['amplitude']:+.2f}")

    if len(active_cycles) > 1:
        print(f"\n  Phase Interactions:")
        for i in range(len(active_cycles)):
            for j in range(i+1, len(active_cycles)):
                alignment = calculate_phase_alignment(
                    active_cycles[i], active_cycles[j], current_time
                )
                p1 = active_cycles[i]['period_days']
                p2 = active_cycles[j]['period_days']

                print(f"    {p1:.0f}d ↔ {p2:.0f}d: {alignment['interaction']} "
                      f"(diff: {alignment['phase_diff_degrees']:.0f}°)")

    # Create visualization
    save_path = create_phasing_visualization(
        dates, prices, detrended, active_cycles,
        forecast_horizon_months, forecast_days
    )

    print("\n" + "="*80)
    print("PHASING ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nVisualization: {save_path}")
    print("\nShows:")
    print("  ✓ Current phase position of each cycle (clock diagram)")
    print("  ✓ Phase alignment matrix (reinforcing vs canceling)")
    print("  ✓ Historical and forecast phase evolution")
    print("  ✓ Predicted turning points based on phase")
    print("  ✓ Phase interaction effects over time")
    print("="*80)

    return active_cycles, save_path


def main():
    """Generate phasing analysis for both forecasts"""

    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    NVDA CYCLE PHASING ANALYSIS - COMPLETE PHASE STUDY".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80 + "\n")

    # 3-month
    print("\n" + "▓"*80)
    print("▓  PART 1: 3-MONTH FORECAST PHASING")
    print("▓"*80)

    active_3m, path_3m = run_phasing_analysis(forecast_horizon_months=3)

    print("\n\n")

    # 6-month
    print("▓"*80)
    print("▓  PART 2: 6-MONTH FORECAST PHASING")
    print("▓"*80)

    active_6m, path_6m = run_phasing_analysis(forecast_horizon_months=6)

    # Summary
    print("\n\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    SUMMARY".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80)

    print(f"\n✓ Phasing analysis complete for both forecasts")
    print(f"\n  3-Month: {path_3m}")
    print(f"  6-Month: {path_6m}")

    print("\n" + "█"*80)


if __name__ == "__main__":
    main()
