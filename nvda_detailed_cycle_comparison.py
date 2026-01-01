"""
NVDA Detailed Cycle Comparison - Enhanced Visualization
Author: Claude Code
Description: Creates detailed visualizations comparing detrended price with each individual cycle
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import argrelextrema
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')

import sys
sys.path.insert(0, '/home/imagda/_invest2024/python/cycles')
from nvda_cycle_activity_detector import (
    load_data, detrend_data, detect_candidate_cycles_fft,
    analyze_cycle_activity, filter_active_cycles
)


def create_detailed_detrended_visualization(dates, prices, detrended, active_cycles, forecast_horizon_months):
    """
    Create comprehensive detrended price analysis with individual cycle comparisons
    """
    n_cycles = len(active_cycles)

    # Calculate layout: 3 columns, enough rows for all visualizations
    n_rows = max(4, n_cycles + 2)  # At least 4 rows

    fig = plt.figure(figsize=(24, 6 * n_rows))

    colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']

    # Row 1: Original Price with Trend
    ax1 = plt.subplot(n_rows, 3, 1)

    # Reconstruct trend
    X = np.arange(len(prices)).reshape(-1, 1)
    model = LinearRegression()
    model.fit(X, prices.reshape(-1, 1))
    trend = model.predict(X).flatten()

    ax1.plot(dates, prices, 'b-', linewidth=2, label='Actual Price', alpha=0.7)
    ax1.plot(dates, trend, 'r--', linewidth=2, label='Linear Trend', alpha=0.8)
    ax1.fill_between(dates, prices, trend, alpha=0.2, color='blue',
                     label='Detrended Component')

    ax1.set_title(f'Original Price with Linear Trend', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Date', fontsize=12)
    ax1.set_ylabel('Price ($)', fontsize=12)
    ax1.legend(loc='best', fontsize=10)
    ax1.grid(True, alpha=0.3)

    # Row 1, Col 2: Detrended Price Only
    ax2 = plt.subplot(n_rows, 3, 2)
    ax2.plot(dates, detrended, 'g-', linewidth=2, label='Detrended Price', alpha=0.8)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)
    ax2.fill_between(dates, detrended, 0, alpha=0.3, color='green')

    ax2.set_title(f'Detrended Price (Pure Cycles)', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Date', fontsize=12)
    ax2.set_ylabel('Detrended Price ($)', fontsize=12)
    ax2.legend(loc='best', fontsize=10)
    ax2.grid(True, alpha=0.3)

    # Add statistics
    stats_text = f'Mean: {np.mean(detrended):.2f}\nStd: {np.std(detrended):.2f}\n'
    stats_text += f'Min: {np.min(detrended):.2f}\nMax: {np.max(detrended):.2f}'
    ax2.text(0.02, 0.98, stats_text, transform=ax2.transAxes,
            verticalalignment='top', fontsize=9,
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    # Row 1, Col 3: All Cycles Combined vs Detrended
    ax3 = plt.subplot(n_rows, 3, 3)

    # Reconstruct combined signal from all active cycles
    time_points = np.arange(len(prices))
    combined_signal = np.zeros(len(time_points))

    for cycle in active_cycles:
        period = cycle['period_days']
        frequency = cycle['frequency']
        phase = cycle['optimal_phase']
        amplitude = cycle['fft_amplitude']

        cycle_signal = amplitude * np.sin(2 * np.pi * frequency * time_points + phase)
        combined_signal += cycle_signal

    # Normalize
    combined_signal = combined_signal / len(time_points) * 2

    ax3.plot(dates, detrended, 'gray', linewidth=1.5, label='Actual Detrended', alpha=0.6)
    ax3.plot(dates, combined_signal, 'r-', linewidth=2.5, label='Combined Cycles', alpha=0.9)
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=1)

    # Calculate fit quality
    correlation = np.corrcoef(detrended, combined_signal)[0, 1]
    rmse = np.sqrt(np.mean((detrended - combined_signal)**2))

    ax3.set_title(f'Combined Cycles vs Actual Detrended (R={correlation:.3f})',
                  fontsize=14, fontweight='bold')
    ax3.set_xlabel('Date', fontsize=12)
    ax3.set_ylabel('Detrended Price ($)', fontsize=12)
    ax3.legend(loc='best', fontsize=10)
    ax3.grid(True, alpha=0.3)

    fit_text = f'Correlation: {correlation:.3f}\nRMSE: ${rmse:.2f}'
    ax3.text(0.02, 0.98, fit_text, transform=ax3.transAxes,
            verticalalignment='top', fontsize=10,
            bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.6))

    # Row 2: Individual Cycle Comparisons (each cycle gets its own row)
    for i, cycle in enumerate(active_cycles):
        row_idx = i + 2  # Start from row 2

        period = cycle['period_days']
        frequency = cycle['frequency']
        phase = cycle['optimal_phase']
        amplitude = cycle['fft_amplitude']
        persistence = cycle['recent_persistence']
        correlation = cycle['phase_correlation']

        # Reconstruct this single cycle
        single_cycle = amplitude * np.sin(2 * np.pi * frequency * time_points + phase)
        single_cycle = single_cycle / len(time_points) * 2

        # Get extracted cycle from bandpass filter
        extracted_cycle = cycle['extracted_cycle']

        # Col 1: Detrended Price vs This Cycle
        ax_left = plt.subplot(n_rows, 3, (row_idx - 1) * 3 + 1)
        ax_left.plot(dates, detrended, 'gray', linewidth=1, label='Actual Detrended', alpha=0.5)
        ax_left.plot(dates, single_cycle, color=colors[i % len(colors)], linewidth=2.5,
                    label=f'Cycle {i+1}: {period:.0f}d', alpha=0.9)
        ax_left.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        ax_left.set_title(f'Cycle {i+1}: {period:.0f} days - Reconstructed vs Actual',
                         fontsize=12, fontweight='bold', color=colors[i % len(colors)])
        ax_left.set_xlabel('Date', fontsize=10)
        ax_left.set_ylabel('Amplitude ($)', fontsize=10)
        ax_left.legend(loc='upper right', fontsize=9)
        ax_left.grid(True, alpha=0.3)

        # Add cycle stats
        cycle_stats = f'Period: {period:.0f}d\nAmplitude: {amplitude:.0f}\n'
        cycle_stats += f'Persistence: {persistence*100:.0f}%\nCorrelation: {correlation:.2f}'
        ax_left.text(0.02, 0.98, cycle_stats, transform=ax_left.transAxes,
                    verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle='round', facecolor=colors[i % len(colors)], alpha=0.3))

        # Col 2: Extracted Cycle (Bandpass) vs Theoretical
        ax_mid = plt.subplot(n_rows, 3, (row_idx - 1) * 3 + 2)
        ax_mid.plot(dates, extracted_cycle, color='darkgreen', linewidth=2,
                   label=f'Extracted (Bandpass)', alpha=0.8)
        ax_mid.plot(dates, cycle['theoretical_cycle'], color=colors[i % len(colors)],
                   linewidth=1.5, linestyle='--', label='Theoretical', alpha=0.7)
        ax_mid.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # Highlight active periods
        if 'is_active' in cycle and len(cycle['is_active']) == len(dates):
            ax_mid.fill_between(dates, -100, 100, where=cycle['is_active'],
                               color='green', alpha=0.1, label='Active Periods')

        ax_mid.set_title(f'Cycle {i+1}: Bandpass Filter vs Theoretical (Activity Validation)',
                        fontsize=12, fontweight='bold')
        ax_mid.set_xlabel('Date', fontsize=10)
        ax_mid.set_ylabel('Amplitude', fontsize=10)
        ax_mid.legend(loc='upper right', fontsize=9)
        ax_mid.grid(True, alpha=0.3)
        ax_mid.set_ylim(-np.max(np.abs(extracted_cycle)) * 1.2,
                        np.max(np.abs(extracted_cycle)) * 1.2)

        # Col 3: Activity Score Over Time
        ax_right = plt.subplot(n_rows, 3, (row_idx - 1) * 3 + 3)

        if 'activity_score' in cycle:
            ax_right.plot(dates, cycle['activity_score'], color='purple',
                         linewidth=2, label='Activity Score')
            ax_right.axhline(y=cycle['activity_threshold'], color='red',
                           linestyle='--', linewidth=2, label=f'Threshold ({cycle["activity_threshold"]})')
            ax_right.fill_between(dates, cycle['activity_threshold'], 1.0,
                                 where=cycle['is_active'],
                                 color='green', alpha=0.2, label='Active')
            ax_right.fill_between(dates, -1.0, cycle['activity_threshold'],
                                 where=~cycle['is_active'],
                                 color='red', alpha=0.1, label='Inactive')

        ax_right.set_title(f'Cycle {i+1}: Activity Score (Correlation Over Time)',
                          fontsize=12, fontweight='bold')
        ax_right.set_xlabel('Date', fontsize=10)
        ax_right.set_ylabel('Correlation', fontsize=10)
        ax_right.set_ylim(-1, 1)
        ax_right.legend(loc='upper right', fontsize=9)
        ax_right.grid(True, alpha=0.3)
        ax_right.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # Add persistence stats
        if 'overall_persistence' in cycle:
            persist_text = f'Overall: {cycle["overall_persistence"]*100:.0f}%\n'
            persist_text += f'Recent: {cycle["recent_persistence"]*100:.0f}%\n'
            persist_text += f'Active Now: {"YES" if cycle["currently_active"] else "NO"}'

            bg_color = 'lightgreen' if cycle['currently_active'] else 'lightcoral'
            ax_right.text(0.02, 0.98, persist_text, transform=ax_right.transAxes,
                         verticalalignment='top', fontsize=8,
                         bbox=dict(boxstyle='round', facecolor=bg_color, alpha=0.5))

    plt.tight_layout()

    save_path = f'/home/imagda/_invest2024/python/cycles/nvda_detailed_cycle_comparison_{forecast_horizon_months}month.png'
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Detailed cycle comparison saved to: nvda_detailed_cycle_comparison_{forecast_horizon_months}month.png")

    return save_path


def run_detailed_comparison(forecast_horizon_months):
    """Run detailed cycle comparison analysis"""

    print("="*80)
    print(f"NVDA DETAILED CYCLE COMPARISON - {forecast_horizon_months}-MONTH FORECAST")
    print("="*80)

    # Load data
    print("\n[1/5] Loading data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df_full = load_data(filepath)

    # Select data window
    if forecast_horizon_months == 3:
        optimal_days = 250
    else:  # 6 months
        optimal_days = 450

    if len(df_full) > optimal_days:
        df_selected = df_full.iloc[-optimal_days:]
        print(f"  ✓ Using last {optimal_days} days")
    else:
        df_selected = df_full
        print(f"  ✓ Using all {len(df_full)} days")

    dates = df_selected['Date'].values
    prices = df_selected['Close'].values

    # Detrend
    print("\n[2/5] Detrending data...")
    detrended, trend, model = detrend_data(prices)
    print(f"  ✓ Detrended: mean={np.mean(detrended):.2f}, std={np.std(detrended):.2f}")

    # Detect cycles
    print("\n[3/5] Detecting candidate cycles...")

    if forecast_horizon_months == 3:
        min_period, max_period = 30, 150
    else:
        min_period, max_period = 40, 300

    candidates = detect_candidate_cycles_fft(
        detrended,
        n_cycles=5,
        min_period=min_period,
        max_period=max_period
    )

    print(f"  ✓ Found {len(candidates)} candidates")

    # Analyze activity
    print("\n[4/5] Analyzing cycle activity...")
    cycle_analyses = []
    for candidate in candidates:
        analysis = analyze_cycle_activity(detrended, candidate)
        cycle_analyses.append(analysis)

    # Filter active
    active_cycles = filter_active_cycles(
        cycle_analyses,
        min_persistence=0.4,
        min_recent_persistence=0.5,
        require_currently_active=True
    )

    print(f"  ✓ Active cycles: {len(active_cycles)} of {len(cycle_analyses)}")
    for i, cycle in enumerate(active_cycles, 1):
        print(f"    {i}. {cycle['period_days']:.0f} days - "
              f"Persistence: {cycle['recent_persistence']*100:.0f}%, "
              f"Correlation: {cycle['phase_correlation']:.2f}")

    # Create visualization
    print("\n[5/5] Creating detailed visualization...")
    save_path = create_detailed_detrended_visualization(
        dates, prices, detrended, active_cycles, forecast_horizon_months
    )

    print("\n" + "="*80)
    print("DETAILED COMPARISON COMPLETE")
    print("="*80)
    print(f"\nVisualization saved to:")
    print(f"  {save_path}")
    print(f"\nThis visualization shows:")
    print(f"  - Original price with trend decomposition")
    print(f"  - Pure detrended price (cycles only)")
    print(f"  - Combined cycle reconstruction vs actual")
    print(f"  - Individual comparison for each of {len(active_cycles)} active cycle(s)")
    print(f"  - Bandpass filtered vs theoretical for each cycle")
    print(f"  - Activity scores showing when each cycle was active/inactive")
    print("="*80)

    return active_cycles, save_path


def main():
    """Generate detailed comparisons for both forecasts"""

    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    NVDA DETAILED CYCLE COMPARISON - ENHANCED VISUALIZATION".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80 + "\n")

    # 3-month
    print("\n" + "▓"*80)
    print("▓  PART 1: 3-MONTH FORECAST CYCLE COMPARISON")
    print("▓"*80)

    active_3m, path_3m = run_detailed_comparison(forecast_horizon_months=3)

    print("\n\n")

    # 6-month
    print("▓"*80)
    print("▓  PART 2: 6-MONTH FORECAST CYCLE COMPARISON")
    print("▓"*80)

    active_6m, path_6m = run_detailed_comparison(forecast_horizon_months=6)

    # Summary
    print("\n\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    SUMMARY".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80)

    print(f"\n✓ Generated detailed cycle comparisons:")
    print(f"\n  3-Month Forecast:")
    print(f"    - File: {path_3m}")
    print(f"    - Active Cycles: {len(active_3m)}")
    periods_3m = ', '.join([f"{c['period_days']:.0f}d" for c in active_3m])
    print(f"    - Periods: {periods_3m}")

    print(f"\n  6-Month Forecast:")
    print(f"    - File: {path_6m}")
    print(f"    - Active Cycles: {len(active_6m)}")
    periods_6m = ', '.join([f"{c['period_days']:.0f}d" for c in active_6m])
    print(f"    - Periods: {periods_6m}")

    print("\n" + "█"*80)
    print("\nThese visualizations show:")
    print("  ✓ Detrended price (cycles without trend)")
    print("  ✓ Each cycle compared individually to actual data")
    print("  ✓ Bandpass filtered vs theoretical cycle for validation")
    print("  ✓ Activity scores showing when cycles are active/inactive")
    print("  ✓ Persistence metrics and correlation quality")
    print("\n" + "█"*80)


if __name__ == "__main__":
    main()
