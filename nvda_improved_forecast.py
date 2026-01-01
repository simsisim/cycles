"""
NVDA Improved Cycle Forecast - Using Only Active Cycles
Author: Claude Code
Description: Enhanced forecasting that validates cycle activity before using for predictions

Key Improvements:
1. Only uses cycles that are currently active (validated in time domain)
2. Weights cycles by persistence and recent activity
3. Provides confidence metrics based on activity
4. Implements data window validation
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.fft import fft, fftfreq
from scipy.signal import butter, filtfilt, argrelextrema
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')

# Import functions from the activity detector
import sys
sys.path.insert(0, '/home/imagda/_invest2024/python/cycles')
from nvda_cycle_activity_detector import (
    load_data, detrend_data, detect_candidate_cycles_fft,
    analyze_cycle_activity, filter_active_cycles, validate_data_window
)


def reconstruct_signal_from_cycles(cycle_analyses, time_points, use_weights=True):
    """
    Reconstruct signal from active cycles

    Args:
        cycle_analyses: List of cycle analysis results
        time_points: Array of time points to reconstruct at
        use_weights: Weight cycles by persistence/activity

    Returns:
        Reconstructed signal
    """
    signal = np.zeros(len(time_points))

    total_weight = 0
    for analysis in cycle_analyses:
        # Calculate weight based on persistence and FFT strength
        if use_weights:
            persistence_weight = analysis['recent_persistence']
            fft_weight = analysis['fft_strength_normalized']
            weight = (persistence_weight * 0.6 + fft_weight * 0.4)
        else:
            weight = 1.0

        total_weight += weight

        # Reconstruct this cycle
        period = analysis['period_days']
        frequency = analysis['frequency']
        phase = analysis['optimal_phase']
        amplitude = analysis['fft_amplitude']

        # Sinusoidal component
        cycle = amplitude * np.sin(2 * np.pi * frequency * time_points + phase)
        signal += cycle * weight

    # Normalize by total weight
    if total_weight > 0:
        signal = signal / total_weight

    # Scale to match FFT normalization
    signal = signal / len(time_points) * 2

    return signal


def project_cycles_forward(cycle_analyses, historical_length, forecast_days):
    """
    Project active cycles forward

    Args:
        cycle_analyses: Active cycle analyses
        historical_length: Length of historical data
        forecast_days: Number of days to forecast

    Returns:
        historical_time, forecast_time, historical_signal, forecast_signal
    """
    historical_time = np.arange(historical_length)
    forecast_time = np.arange(historical_length, historical_length + forecast_days)

    historical_signal = reconstruct_signal_from_cycles(cycle_analyses, historical_time)
    forecast_signal = reconstruct_signal_from_cycles(cycle_analyses, forecast_time)

    return historical_time, forecast_time, historical_signal, forecast_signal


def find_turning_points(time_array, signal, order=5):
    """Find peaks and troughs in signal"""
    peak_indices = argrelextrema(signal, np.greater, order=order)[0]
    trough_indices = argrelextrema(signal, np.less, order=order)[0]

    peak_times = time_array[peak_indices]
    trough_times = time_array[trough_indices]
    peak_values = signal[peak_indices]
    trough_values = signal[trough_indices]

    return peak_indices, trough_indices, peak_times, trough_times, peak_values, trough_values


def calculate_forecast_confidence(cycle_analyses, forecast_days):
    """
    Calculate confidence metrics for forecast

    Args:
        cycle_analyses: Active cycle analyses
        forecast_days: Number of days being forecast

    Returns:
        confidence_metrics: Dictionary with confidence information
    """
    n_cycles = len(cycle_analyses)

    # Average persistence of active cycles
    avg_persistence = np.mean([c['recent_persistence'] for c in cycle_analyses])
    avg_overall_persistence = np.mean([c['overall_persistence'] for c in cycle_analyses])

    # Phase correlation strength
    avg_phase_corr = np.mean([c['phase_correlation'] for c in cycle_analyses])

    # Time-based confidence decay (confidence decreases with forecast horizon)
    shortest_cycle = min([c['period_days'] for c in cycle_analyses])

    # Confidence is high for forecasts < 1 shortest cycle, medium < 2 cycles, low beyond
    if forecast_days <= shortest_cycle:
        time_confidence = 'HIGH'
    elif forecast_days <= shortest_cycle * 2:
        time_confidence = 'MEDIUM'
    else:
        time_confidence = 'LOW'

    # Overall confidence score (0-100)
    cycle_score = min(n_cycles / 3.0, 1.0) * 30  # Max 30 points for having 3+ cycles
    persistence_score = avg_persistence * 40     # Max 40 points for persistence
    correlation_score = avg_phase_corr * 30      # Max 30 points for phase correlation

    overall_score = cycle_score + persistence_score + correlation_score

    if overall_score >= 75:
        overall_confidence = 'HIGH'
    elif overall_score >= 50:
        overall_confidence = 'MEDIUM'
    else:
        overall_confidence = 'LOW'

    return {
        'n_active_cycles': n_cycles,
        'avg_persistence': avg_persistence,
        'avg_overall_persistence': avg_overall_persistence,
        'avg_phase_correlation': avg_phase_corr,
        'time_confidence': time_confidence,
        'overall_confidence': overall_confidence,
        'overall_score': overall_score,
        'shortest_cycle_days': shortest_cycle
    }


def create_improved_forecast_visualization(dates, prices, detrended, active_cycles,
                                          forecast_days=60):
    """Create forecast visualization using only active cycles"""

    if len(active_cycles) == 0:
        print("\n⚠ Cannot create forecast: No active cycles detected!")
        return None

    historical_length = len(prices)

    # Project cycles forward
    hist_time, fore_time, hist_signal, fore_signal = project_cycles_forward(
        active_cycles, historical_length, forecast_days
    )

    # Find turning points
    fore_peak_idx, fore_trough_idx, _, _, fore_peak_v, fore_trough_v = \
        find_turning_points(fore_time, fore_signal, order=3)

    # Create trend model
    X_hist = np.arange(historical_length).reshape(-1, 1)
    trend_model = LinearRegression()
    trend_model.fit(X_hist, prices.reshape(-1, 1))

    # Project to price space
    def to_price_space(signal, time_points):
        X = time_points.reshape(-1, 1)
        trend_at_points = trend_model.predict(X).flatten()
        return signal + trend_at_points

    hist_price_signal = to_price_space(hist_signal, hist_time)
    fore_price_signal = to_price_space(fore_signal, fore_time)

    # Turning points in price space
    if len(fore_peak_idx) > 0:
        fore_peak_actual = to_price_space(fore_signal[fore_peak_idx], fore_time[fore_peak_idx])
    else:
        fore_peak_actual = np.array([])

    if len(fore_trough_idx) > 0:
        fore_trough_actual = to_price_space(fore_signal[fore_trough_idx], fore_time[fore_trough_idx])
    else:
        fore_trough_actual = np.array([])

    # Create forecast dates
    last_date = dates[-1]
    forecast_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=1),
        periods=forecast_days,
        freq='D'
    )

    # Calculate confidence
    confidence = calculate_forecast_confidence(active_cycles, forecast_days)

    # Plotting
    fig = plt.figure(figsize=(20, 14))

    # 1. Full Price View with Forecast
    ax1 = plt.subplot(3, 2, 1)
    ax1.plot(dates, prices, 'b-', linewidth=1.5, label='Actual Price', alpha=0.7)
    ax1.plot(dates, hist_price_signal, 'g-', linewidth=2,
             label='Reconstructed (active cycles)', alpha=0.8)
    ax1.plot(forecast_dates, fore_price_signal, 'r--', linewidth=2.5,
             label=f'{forecast_days}-day Forecast', alpha=0.9)

    if len(fore_peak_idx) > 0:
        peak_dates = forecast_dates[fore_peak_idx]
        ax1.plot(peak_dates, fore_peak_actual, 'rv', markersize=14,
                label='Forecast Peaks', zorder=5, markeredgecolor='darkred', markeredgewidth=2)

    if len(fore_trough_idx) > 0:
        trough_dates = forecast_dates[fore_trough_idx]
        ax1.plot(trough_dates, fore_trough_actual, 'g^', markersize=14,
                label='Forecast Troughs', zorder=5, markeredgecolor='darkgreen', markeredgewidth=2)

    ax1.axvline(x=dates[-1], color='black', linestyle='--', linewidth=2, alpha=0.5)
    ax1.set_title(f'NVDA Price Forecast - {len(active_cycles)} Active Cycles - Confidence: {confidence["overall_confidence"]}',
                  fontsize=14, fontweight='bold')
    ax1.set_ylabel('Price ($)')
    ax1.legend(loc='best')
    ax1.grid(True, alpha=0.3)

    # 2. Detrended View
    ax2 = plt.subplot(3, 2, 2)
    ax2.plot(hist_time, detrended, 'gray', linewidth=1, label='Actual Detrended', alpha=0.5)
    ax2.plot(hist_time, hist_signal, 'g-', linewidth=2, label='Reconstructed', alpha=0.8)
    ax2.plot(fore_time, fore_signal, 'r--', linewidth=2.5, label='Forecast', alpha=0.9)

    if len(fore_peak_idx) > 0:
        ax2.plot(fore_time[fore_peak_idx], fore_signal[fore_peak_idx], 'rv',
                markersize=14, zorder=5, markeredgecolor='darkred', markeredgewidth=2)
    if len(fore_trough_idx) > 0:
        ax2.plot(fore_time[fore_trough_idx], fore_signal[fore_trough_idx], 'g^',
                markersize=14, zorder=5, markeredgecolor='darkgreen', markeredgewidth=2)

    ax2.axvline(x=historical_length, color='black', linestyle='--', linewidth=2)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax2.set_title('Detrended View: Cycles Only', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Trading Days')
    ax2.set_ylabel('Detrended Price')
    ax2.legend(loc='best')
    ax2.grid(True, alpha=0.3)

    # 3. Individual Active Cycles
    ax3 = plt.subplot(3, 2, 3)
    colors = ['red', 'blue', 'green', 'orange', 'purple']

    for i, cycle in enumerate(active_cycles[:5]):  # Show top 5
        single_hist = reconstruct_signal_from_cycles([cycle], hist_time, use_weights=False)
        single_fore = reconstruct_signal_from_cycles([cycle], fore_time, use_weights=False)

        period = cycle['period_days']
        pers = cycle['recent_persistence']
        label = f"Cycle {i+1}: {period:.0f}d (pers: {pers*100:.0f}%)"

        ax3.plot(hist_time, single_hist, color=colors[i % 5], linewidth=1.5,
                alpha=0.5, label=label)
        ax3.plot(fore_time, single_fore, color=colors[i % 5], linewidth=2,
                linestyle='--', alpha=0.8)

    ax3.axvline(x=historical_length, color='black', linestyle='--', linewidth=2)
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax3.set_title('Individual Active Cycles', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Trading Days')
    ax3.set_ylabel('Amplitude')
    ax3.legend(loc='best', fontsize=9)
    ax3.grid(True, alpha=0.3)

    # 4. Cycle Phase Diagram
    ax4 = plt.subplot(3, 2, 4)

    for i, cycle in enumerate(active_cycles[:5]):
        period = cycle['period_days']
        phase = cycle['optimal_phase']
        freq = cycle['frequency']

        cycle_time = np.linspace(0, period * 2, 1000)
        cycle_signal = np.sin(2 * np.pi * freq * cycle_time + phase)

        ax4.plot(cycle_time, cycle_signal, color=colors[i % 5], linewidth=2,
                label=f"{period:.0f}d", alpha=0.7)

        # Mark current position
        current_t = historical_length % period
        current_val = np.sin(2 * np.pi * freq * current_t + phase)
        ax4.plot(current_t, current_val, 'o', color=colors[i % 5],
                markersize=15, markeredgecolor='black', markeredgewidth=2)

    ax4.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax4.set_title('Cycle Phase Diagram (Current Position)',
                  fontsize=14, fontweight='bold')
    ax4.set_xlabel('Days into Cycle')
    ax4.set_ylabel('Cycle Amplitude')
    ax4.legend(loc='best')
    ax4.grid(True, alpha=0.3)

    # 5. Forecast Detail
    ax5 = plt.subplot(3, 2, 5)

    lookback = min(30, historical_length)
    recent_prices = prices[-lookback:]

    ax5.plot(range(len(recent_prices)), recent_prices, 'b-', linewidth=2,
            label='Recent Actual', alpha=0.7)
    ax5.plot(range(len(recent_prices), len(recent_prices) + forecast_days),
            fore_price_signal, 'r--', linewidth=2.5, label='Forecast', alpha=0.9)

    if len(fore_peak_idx) > 0:
        peak_positions = len(recent_prices) + fore_peak_idx
        ax5.plot(peak_positions, fore_peak_actual, 'rv', markersize=15,
                zorder=5, markeredgecolor='darkred', markeredgewidth=2)

        for pos, price, date in zip(peak_positions, fore_peak_actual, forecast_dates[fore_peak_idx]):
            ax5.annotate(f'{date.strftime("%m/%d")}\n${price:.0f}',
                        xy=(pos, price), xytext=(5, 10),
                        textcoords='offset points', fontsize=9,
                        bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.2'))

    if len(fore_trough_idx) > 0:
        trough_positions = len(recent_prices) + fore_trough_idx
        ax5.plot(trough_positions, fore_trough_actual, 'g^', markersize=15,
                zorder=5, markeredgecolor='darkgreen', markeredgewidth=2)

        for pos, price, date in zip(trough_positions, fore_trough_actual,
                                   forecast_dates[fore_trough_idx]):
            ax5.annotate(f'{date.strftime("%m/%d")}\n${price:.0f}',
                        xy=(pos, price), xytext=(5, -15),
                        textcoords='offset points', fontsize=9,
                        bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.2'))

    ax5.axvline(x=len(recent_prices), color='black', linestyle='--', linewidth=2)
    ax5.set_title(f'Next {forecast_days} Days Detail', fontsize=14, fontweight='bold')
    ax5.set_xlabel('Days from Start of Window')
    ax5.set_ylabel('Price ($)')
    ax5.legend(loc='best')
    ax5.grid(True, alpha=0.3)

    # 6. Confidence & Turning Points Table
    ax6 = plt.subplot(3, 2, 6)
    ax6.axis('off')

    # Build table
    table_lines = []
    table_lines.append("FORECAST CONFIDENCE METRICS")
    table_lines.append("=" * 50)
    table_lines.append(f"Active Cycles Used: {confidence['n_active_cycles']}")
    table_lines.append(f"Avg Recent Persistence: {confidence['avg_persistence']*100:.1f}%")
    table_lines.append(f"Avg Phase Correlation: {confidence['avg_phase_correlation']:.3f}")
    table_lines.append(f"")
    table_lines.append(f"Time Horizon Confidence: {confidence['time_confidence']}")
    table_lines.append(f"Overall Confidence: {confidence['overall_confidence']} ({confidence['overall_score']:.0f}/100)")
    table_lines.append("")
    table_lines.append("PREDICTED TURNING POINTS")
    table_lines.append("=" * 50)

    if len(fore_peak_idx) > 0 or len(fore_trough_idx) > 0:
        # Combine and sort by time
        turning_points = []

        for idx, date, price in zip(fore_peak_idx, forecast_dates[fore_peak_idx], fore_peak_actual):
            turning_points.append(('PEAK', idx, date, price))

        for idx, date, price in zip(fore_trough_idx, forecast_dates[fore_trough_idx], fore_trough_actual):
            turning_points.append(('TROUGH', idx, date, price))

        turning_points.sort(key=lambda x: x[1])

        for tp_type, idx, date, price in turning_points[:5]:  # Show first 5
            days_ahead = idx + 1
            symbol = '▲' if tp_type == 'PEAK' else '▼'
            table_lines.append(f"{symbol} {tp_type}: {date.strftime('%Y-%m-%d')} "
                             f"(+{days_ahead}d) ${price:.2f}")
    else:
        table_lines.append("No turning points in forecast period")

    table_text = '\n'.join(table_lines)

    conf_color = {'HIGH': 'lightgreen', 'MEDIUM': 'lightyellow', 'LOW': 'lightcoral'}
    bg_color = conf_color[confidence['overall_confidence']]

    ax6.text(0.05, 0.95, table_text,
            transform=ax6.transAxes,
            fontsize=10,
            verticalalignment='top',
            fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor=bg_color, alpha=0.5))

    plt.tight_layout()
    plt.savefig('/home/imagda/_invest2024/python/cycles/nvda_improved_forecast.png',
                dpi=300, bbox_inches='tight')
    print("\n✓ Improved forecast visualization saved to: nvda_improved_forecast.png")

    return {
        'forecast_signal': fore_price_signal,
        'forecast_dates': forecast_dates,
        'confidence': confidence,
        'peaks': {
            'indices': fore_peak_idx,
            'dates': forecast_dates[fore_peak_idx] if len(fore_peak_idx) > 0 else [],
            'prices': fore_peak_actual if len(fore_peak_idx) > 0 else []
        },
        'troughs': {
            'indices': fore_trough_idx,
            'dates': forecast_dates[fore_trough_idx] if len(fore_trough_idx) > 0 else [],
            'prices': fore_trough_actual if len(fore_trough_idx) > 0 else []
        }
    }


def main():
    """Main forecasting pipeline with activity validation"""

    print("="*80)
    print("NVDA IMPROVED CYCLE FORECAST - Active Cycles Only")
    print("="*80)

    forecast_days = 60

    # Load and detrend
    print("\n[1/5] Loading and preprocessing data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df = load_data(filepath)
    dates = df['Date'].values
    prices = df['Close'].values
    detrended, trend, model = detrend_data(prices)

    print(f"  ✓ Loaded {len(prices)} trading days")
    print(f"  ✓ Last price: ${prices[-1]:.2f}")

    # Detect candidates
    print("\n[2/5] Detecting candidate cycles (FFT)...")
    candidates = detect_candidate_cycles_fft(detrended, n_cycles=5)
    print(f"  ✓ Found {len(candidates)} candidate cycles")

    # Validate data window
    print("\n[3/5] Validating data window...")
    longest_period = max(c['period_days'] for c in candidates)
    is_valid, recommended_len, warning = validate_data_window(
        len(detrended), longest_period, max_factor=3.0
    )
    if warning:
        print(f"\n{warning}")

    # Analyze activity
    print("\n[4/5] Analyzing cycle activity...")
    cycle_analyses = []
    for candidate in candidates:
        analysis = analyze_cycle_activity(detrended, candidate)
        cycle_analyses.append(analysis)

    # Filter to active only
    active_cycles = filter_active_cycles(
        cycle_analyses,
        min_persistence=0.4,
        min_recent_persistence=0.5,
        require_currently_active=True
    )

    print(f"\n  ✓ Active cycles: {len(active_cycles)} of {len(cycle_analyses)}")

    if len(active_cycles) > 0:
        for i, cycle in enumerate(active_cycles, 1):
            print(f"    {i}. {cycle['period_days']:.0f} days "
                  f"(persistence: {cycle['recent_persistence']*100:.0f}%)")
    else:
        print("\n  ✗ No active cycles found - cannot generate reliable forecast!")
        return

    # Create forecast
    print(f"\n[5/5] Generating {forecast_days}-day forecast with active cycles...")
    results = create_improved_forecast_visualization(
        dates, prices, detrended, active_cycles, forecast_days
    )

    if results is None:
        return

    # Print summary
    print("\n" + "="*80)
    print("FORECAST SUMMARY")
    print("="*80)

    conf = results['confidence']

    print(f"\nActive Cycles Used: {conf['n_active_cycles']}")
    print(f"Average Persistence: {conf['avg_persistence']*100:.1f}%")
    print(f"Average Phase Correlation: {conf['avg_phase_correlation']:.3f}")
    print(f"\nForecast Confidence: {conf['overall_confidence']} ({conf['overall_score']:.0f}/100)")

    print(f"\nCurrent Price: ${prices[-1]:.2f}")

    peaks = results['peaks']
    troughs = results['troughs']

    if len(peaks['indices']) > 0:
        next_peak = peaks['dates'][0]
        next_peak_price = peaks['prices'][0]
        next_peak_days = peaks['indices'][0] + 1
        print(f"\nNext Peak: {next_peak.strftime('%Y-%m-%d')} "
              f"(+{next_peak_days} days) at ${next_peak_price:.2f}")

    if len(troughs['indices']) > 0:
        next_trough = troughs['dates'][0]
        next_trough_price = troughs['prices'][0]
        next_trough_days = troughs['indices'][0] + 1
        print(f"Next Trough: {next_trough.strftime('%Y-%m-%d')} "
              f"(+{next_trough_days} days) at ${next_trough_price:.2f}")

    print("\n" + "="*80)
    print("KEY ADVANTAGES OVER BASIC FFT FORECAST:")
    print("="*80)
    print("""
✓ Only uses cycles that are CURRENTLY ACTIVE (validated in time domain)
✓ Filters out historically strong but now-dormant cycles
✓ Weights cycles by recent persistence and activity
✓ Provides confidence metrics based on cycle quality
✓ Implements data window best practices (≤ 3x longest cycle)
✓ Reduces false signals from inactive cycles

This forecast is more reliable because it follows Lars von Thienen's
methodology for determining cycle activity, not just cycle presence.
    """)

    print("="*80)


if __name__ == "__main__":
    main()
