"""
NVDA Cycle Analysis - Lookback Period Comparison & Evolution
Author: Claude Code
Description: Compares cycle detection across different lookback periods and shows
             how cycles evolve over time

Features:
- Compare 1 year vs all data cycle detection
- Adjustable lookback parameter
- Rolling window analysis showing cycle evolution
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.fft import fft, fftfreq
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

    return detrended, trend


def perform_fft_analysis(data, n_dominant=10, max_period=300, min_period=5):
    """
    Perform FFT with artifact filtering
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

    # Calculate amplitude and phase
    amplitudes = np.abs(fft_values_pos)
    phases = np.angle(fft_values_pos)

    # Calculate periods
    periods = np.zeros_like(frequencies_pos)
    valid_freq_idx = frequencies_pos > 0
    periods[valid_freq_idx] = 1.0 / frequencies_pos[valid_freq_idx]

    # Filter out artifacts
    valid_mask = (periods >= min_period) & (periods <= max_period)

    # Filter data-length harmonics
    data_length_harmonics = [n, n/2, n/3, n/4]
    for harmonic in data_length_harmonics:
        tolerance = harmonic * 0.05
        harmonic_mask = np.abs(periods - harmonic) > tolerance
        valid_mask = valid_mask & harmonic_mask

    # Apply filters
    filtered_amplitudes = amplitudes[valid_mask]
    filtered_frequencies = frequencies_pos[valid_mask]
    filtered_phases = phases[valid_mask]
    filtered_periods = periods[valid_mask]

    if len(filtered_amplitudes) == 0:
        # Fallback if no cycles pass filter
        filtered_amplitudes = amplitudes
        filtered_frequencies = frequencies_pos
        filtered_phases = phases
        filtered_periods = periods

    # Sort by amplitude and take top N
    n_to_extract = min(n_dominant, len(filtered_amplitudes))
    top_indices = np.argsort(filtered_amplitudes)[-n_to_extract:][::-1]

    dominant_cycles = []
    for idx in top_indices:
        freq = filtered_frequencies[idx]
        amp = filtered_amplitudes[idx]
        phase = filtered_phases[idx]
        period = filtered_periods[idx]

        dominant_cycles.append({
            'frequency': freq,
            'amplitude': amp,
            'phase': phase,
            'period_days': period
        })

    return dominant_cycles


def analyze_with_lookback(df, lookback_days=None, label="Analysis"):
    """
    Analyze cycles with specific lookback period

    Args:
        df: Full dataframe
        lookback_days: Number of calendar days to look back (None = use all)
        label: Label for this analysis

    Returns:
        Dict with analysis results
    """
    if lookback_days is not None:
        # Get most recent lookback_days of calendar days
        cutoff_date = df['Date'].max() - pd.Timedelta(days=lookback_days)
        df_subset = df[df['Date'] >= cutoff_date].copy()
    else:
        df_subset = df.copy()

    dates = df_subset['Date'].values
    prices = df_subset['Close'].values

    # Detrend
    detrended, trend = detrend_data(prices)

    # FFT Analysis
    dominant_cycles = perform_fft_analysis(detrended, n_dominant=10)

    # Calculate statistics
    n_trading_days = len(prices)
    date_range = (df_subset['Date'].min(), df_subset['Date'].max())

    # Categorize cycles
    short_term = [c for c in dominant_cycles if 15 <= c['period_days'] <= 70]
    medium_term = [c for c in dominant_cycles if 70 <= c['period_days'] <= 120]
    long_term = [c for c in dominant_cycles if 120 <= c['period_days'] <= 180]

    return {
        'label': label,
        'lookback_days': lookback_days,
        'n_trading_days': n_trading_days,
        'n_calendar_days': (date_range[1] - date_range[0]).days,
        'date_range': date_range,
        'dates': dates,
        'prices': prices,
        'detrended': detrended,
        'dominant_cycles': dominant_cycles,
        'short_term': short_term,
        'medium_term': medium_term,
        'long_term': long_term
    }


def compare_lookback_periods(df):
    """
    Compare cycle detection for different lookback periods

    Returns:
        List of analysis results for different periods
    """
    print("="*80)
    print("LOOKBACK PERIOD COMPARISON")
    print("="*80)

    # Define lookback periods to compare
    comparisons = [
        {'days': None, 'label': 'All Data'},
        {'days': 730, 'label': '2 Years'},
        {'days': 545, 'label': '1.5 Years'},
        {'days': 365, 'label': '1 Year'},
        {'days': 180, 'label': '6 Months'}
    ]

    results = []

    for comp in comparisons:
        print(f"\n{'='*80}")
        print(f"Analyzing: {comp['label']}")
        print(f"{'='*80}")

        result = analyze_with_lookback(df, comp['days'], comp['label'])
        results.append(result)

        print(f"\nData Period:")
        print(f"  Calendar days: {result['n_calendar_days']}")
        print(f"  Trading days: {result['n_trading_days']}")
        print(f"  Date range: {result['date_range'][0].strftime('%Y-%m-%d')} to "
              f"{result['date_range'][1].strftime('%Y-%m-%d')}")

        print(f"\nCycles Detected: {len(result['dominant_cycles'])}")
        print(f"  Short-term (15-70d): {len(result['short_term'])}")
        print(f"  Medium-term (70-120d): {len(result['medium_term'])}")
        print(f"  Long-term (120-180d): {len(result['long_term'])}")

        print(f"\nTop 5 Cycles:")
        for i, cycle in enumerate(result['dominant_cycles'][:5], 1):
            print(f"  {i}. {cycle['period_days']:6.1f} days "
                  f"(amp: {cycle['amplitude']:7.2f})")

    return results


def rolling_window_analysis(df, window_days=365, step_days=30):
    """
    Analyze how cycles evolve over time using rolling windows

    Args:
        df: Full dataframe
        window_days: Size of rolling window in calendar days
        step_days: Step size for moving window

    Returns:
        List of analysis results for each window
    """
    print("\n" + "="*80)
    print("ROLLING WINDOW CYCLE EVOLUTION")
    print("="*80)
    print(f"Window size: {window_days} days")
    print(f"Step size: {step_days} days")

    min_date = df['Date'].min()
    max_date = df['Date'].max()

    results = []
    window_end = min_date + pd.Timedelta(days=window_days)
    window_num = 1

    while window_end <= max_date:
        window_start = window_end - pd.Timedelta(days=window_days)

        # Get data for this window
        df_window = df[(df['Date'] >= window_start) & (df['Date'] < window_end)].copy()

        if len(df_window) < 100:  # Need minimum data
            window_end += pd.Timedelta(days=step_days)
            continue

        dates = df_window['Date'].values
        prices = df_window['Close'].values

        # Detrend
        detrended, trend = detrend_data(prices)

        # FFT Analysis
        dominant_cycles = perform_fft_analysis(detrended, n_dominant=5)

        result = {
            'window_num': window_num,
            'window_start': window_start,
            'window_end': window_end,
            'window_center': window_start + (window_end - window_start) / 2,
            'n_trading_days': len(prices),
            'dominant_cycles': dominant_cycles,
            'top_period': dominant_cycles[0]['period_days'] if len(dominant_cycles) > 0 else np.nan
        }

        results.append(result)

        print(f"\nWindow {window_num}: {window_start.strftime('%Y-%m-%d')} to "
              f"{window_end.strftime('%Y-%m-%d')}")
        print(f"  Trading days: {len(prices)}")
        print(f"  Top cycle: {result['top_period']:.1f} days" if not np.isnan(result['top_period']) else "  No cycles detected")

        window_end += pd.Timedelta(days=step_days)
        window_num += 1

    print(f"\nTotal windows analyzed: {len(results)}")

    return results


def plot_lookback_comparison(comparison_results):
    """
    Visualize comparison of different lookback periods
    """
    fig = plt.figure(figsize=(20, 12))

    n_comparisons = len(comparison_results)

    # Plot 1: Cycle period comparison
    ax1 = plt.subplot(2, 3, 1)

    labels = [r['label'] for r in comparison_results]
    x_pos = np.arange(len(labels))

    # For each comparison, plot top 3 cycle periods
    colors = ['red', 'orange', 'blue']
    for i in range(3):
        periods = []
        for result in comparison_results:
            if i < len(result['dominant_cycles']):
                periods.append(result['dominant_cycles'][i]['period_days'])
            else:
                periods.append(0)

        ax1.bar(x_pos + i*0.25, periods, 0.25, label=f'Cycle {i+1}',
                color=colors[i], alpha=0.7)

    ax1.set_xlabel('Lookback Period')
    ax1.set_ylabel('Period (trading days)')
    ax1.set_title('Top 3 Cycle Periods by Lookback', fontsize=12, fontweight='bold')
    ax1.set_xticks(x_pos + 0.25)
    ax1.set_xticklabels(labels, rotation=45, ha='right')
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis='y')

    # Plot 2: Number of cycles detected
    ax2 = plt.subplot(2, 3, 2)

    short_counts = [len(r['short_term']) for r in comparison_results]
    medium_counts = [len(r['medium_term']) for r in comparison_results]
    long_counts = [len(r['long_term']) for r in comparison_results]

    width = 0.25
    ax2.bar(x_pos - width, short_counts, width, label='Short (15-70d)', color='red', alpha=0.7)
    ax2.bar(x_pos, medium_counts, width, label='Medium (70-120d)', color='orange', alpha=0.7)
    ax2.bar(x_pos + width, long_counts, width, label='Long (120-180d)', color='blue', alpha=0.7)

    ax2.set_xlabel('Lookback Period')
    ax2.set_ylabel('Number of Cycles')
    ax2.set_title('Cycles Detected by Category', fontsize=12, fontweight='bold')
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(labels, rotation=45, ha='right')
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')

    # Plot 3: Trading days available
    ax3 = plt.subplot(2, 3, 3)

    trading_days = [r['n_trading_days'] for r in comparison_results]
    calendar_days = [r['n_calendar_days'] for r in comparison_results]

    ax3.bar(x_pos - 0.2, trading_days, 0.4, label='Trading Days', color='green', alpha=0.7)
    ax3.bar(x_pos + 0.2, calendar_days, 0.4, label='Calendar Days', color='blue', alpha=0.7)

    ax3.set_xlabel('Lookback Period')
    ax3.set_ylabel('Days')
    ax3.set_title('Data Availability', fontsize=12, fontweight='bold')
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels(labels, rotation=45, ha='right')
    ax3.legend()
    ax3.grid(True, alpha=0.3, axis='y')

    # Plots 4-6: Price charts for select comparisons
    select_indices = [0, 2, 3]  # All data, 1.5 years, 1 year
    colors_price = ['blue', 'green', 'red']

    for i, idx in enumerate(select_indices):
        ax = plt.subplot(2, 3, 4 + i)
        result = comparison_results[idx]

        ax.plot(result['dates'], result['prices'], color=colors_price[i],
                linewidth=1.5, alpha=0.8)

        ax.set_title(f"{result['label']} - {result['n_trading_days']} trading days",
                    fontsize=12, fontweight='bold')
        ax.set_ylabel('Price ($)')
        ax.grid(True, alpha=0.3)

        # Add cycle info text
        info_text = f"Top cycles:\n"
        for j, cycle in enumerate(result['dominant_cycles'][:3], 1):
            info_text += f"{j}. {cycle['period_days']:.0f}d\n"

        ax.text(0.02, 0.98, info_text, transform=ax.transAxes,
                fontsize=9, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.tight_layout()
    return fig


def plot_cycle_evolution(rolling_results):
    """
    Visualize how cycles evolve over time
    """
    fig, axes = plt.subplots(3, 1, figsize=(18, 12))

    # Extract data
    window_centers = [r['window_center'] for r in rolling_results]

    # Plot 1: Top cycle period over time
    ax1 = axes[0]
    top_periods = [r['top_period'] for r in rolling_results]

    ax1.plot(window_centers, top_periods, 'b-o', linewidth=2, markersize=6, alpha=0.7)
    ax1.set_title('Dominant Cycle Period Evolution', fontsize=14, fontweight='bold')
    ax1.set_ylabel('Period (trading days)', fontsize=12)
    ax1.grid(True, alpha=0.3)
    ax1.axhline(y=65, color='red', linestyle='--', alpha=0.5, label='Quarterly (~65d)')
    ax1.axhline(y=90, color='orange', linestyle='--', alpha=0.5, label='Quarterly (~90d)')
    ax1.legend()

    # Plot 2: Top 3 cycles over time
    ax2 = axes[1]

    # Collect top 3 periods for each window
    cycle1_periods = []
    cycle2_periods = []
    cycle3_periods = []

    for result in rolling_results:
        cycles = result['dominant_cycles']
        cycle1_periods.append(cycles[0]['period_days'] if len(cycles) > 0 else np.nan)
        cycle2_periods.append(cycles[1]['period_days'] if len(cycles) > 1 else np.nan)
        cycle3_periods.append(cycles[2]['period_days'] if len(cycles) > 2 else np.nan)

    ax2.plot(window_centers, cycle1_periods, 'r-o', linewidth=2, markersize=4,
             alpha=0.7, label='Cycle #1 (strongest)')
    ax2.plot(window_centers, cycle2_periods, 'orange', linewidth=2, markersize=4,
             alpha=0.7, label='Cycle #2')
    ax2.plot(window_centers, cycle3_periods, 'b-o', linewidth=2, markersize=4,
             alpha=0.7, label='Cycle #3')

    ax2.set_title('Top 3 Cycle Periods Over Time', fontsize=14, fontweight='bold')
    ax2.set_ylabel('Period (trading days)', fontsize=12)
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    # Plot 3: Cycle amplitude evolution
    ax3 = axes[2]

    cycle1_amps = []
    cycle2_amps = []
    cycle3_amps = []

    for result in rolling_results:
        cycles = result['dominant_cycles']
        cycle1_amps.append(cycles[0]['amplitude'] if len(cycles) > 0 else np.nan)
        cycle2_amps.append(cycles[1]['amplitude'] if len(cycles) > 1 else np.nan)
        cycle3_amps.append(cycles[2]['amplitude'] if len(cycles) > 2 else np.nan)

    ax3.plot(window_centers, cycle1_amps, 'r-o', linewidth=2, markersize=4,
             alpha=0.7, label='Cycle #1 amplitude')
    ax3.plot(window_centers, cycle2_amps, 'orange', linewidth=2, markersize=4,
             alpha=0.7, label='Cycle #2 amplitude')
    ax3.plot(window_centers, cycle3_amps, 'b-o', linewidth=2, markersize=4,
             alpha=0.7, label='Cycle #3 amplitude')

    ax3.set_title('Cycle Amplitude Evolution', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Time (Window Center)', fontsize=12)
    ax3.set_ylabel('Amplitude', fontsize=12)
    ax3.legend()
    ax3.grid(True, alpha=0.3)

    plt.tight_layout()
    return fig


def main():
    """Main analysis pipeline"""

    print("="*80)
    print("NVDA CYCLE ANALYSIS - LOOKBACK COMPARISON & EVOLUTION")
    print("="*80)

    # Load data
    print("\n[1/4] Loading NVDA data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df = load_data(filepath)

    print(f"  ✓ Total data: {len(df)} trading days")
    print(f"  ✓ Date range: {df['Date'].min()} to {df['Date'].max()}")
    print(f"  ✓ Calendar span: {(df['Date'].max() - df['Date'].min()).days} days")

    # Compare different lookback periods
    print("\n[2/4] Comparing lookback periods...")
    comparison_results = compare_lookback_periods(df)

    # Rolling window analysis
    print("\n[3/4] Performing rolling window analysis...")
    rolling_results = rolling_window_analysis(df, window_days=365, step_days=30)

    # Create visualizations
    print("\n[4/4] Creating visualizations...")

    fig1 = plot_lookback_comparison(comparison_results)
    fig1.savefig('/home/imagda/_invest2024/python/cycles/nvda_lookback_comparison.png',
                dpi=300, bbox_inches='tight')
    print("  ✓ Saved: nvda_lookback_comparison.png")

    fig2 = plot_cycle_evolution(rolling_results)
    fig2.savefig('/home/imagda/_invest2024/python/cycles/nvda_cycle_evolution.png',
                dpi=300, bbox_inches='tight')
    print("  ✓ Saved: nvda_cycle_evolution.png")

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    print("\nKey Findings:")
    print("\n1. Lookback Period Impact:")
    all_data = comparison_results[0]
    one_year = comparison_results[3]

    print(f"   All Data: {len(all_data['dominant_cycles'])} cycles detected")
    print(f"   1 Year:   {len(one_year['dominant_cycles'])} cycles detected")

    print("\n2. Cycle Stability:")
    if len(rolling_results) > 0:
        top_periods = [r['top_period'] for r in rolling_results]
        top_periods_clean = [p for p in top_periods if not np.isnan(p)]
        if len(top_periods_clean) > 0:
            avg_period = np.mean(top_periods_clean)
            std_period = np.std(top_periods_clean)
            print(f"   Dominant cycle: {avg_period:.1f} ± {std_period:.1f} days")
            print(f"   Stability: {'High' if std_period < 10 else 'Moderate' if std_period < 20 else 'Low'}")

    print("\n3. Recommendations:")
    print(f"   • For SHORT-term cycles (<60d): 1 year lookback is sufficient")
    print(f"   • For MEDIUM-term cycles (60-120d): 1.5-2 years recommended")
    print(f"   • For LONG-term cycles (>120d): Need 2+ years of data")

    print("\n" + "="*80)

    return comparison_results, rolling_results


if __name__ == "__main__":
    comparison_results, rolling_results = main()
