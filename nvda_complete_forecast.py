"""
NVDA Complete Forecast - 3-Month and 6-Month Predictions
Author: Claude Code
Description: Generates optimal forecasts for both 3-month and 6-month horizons
             using appropriate historical data windows for each

Based on research:
- 3-month forecast: Use last 250-300 days (12-14 months)
- 6-month forecast: Use last 375-500 days (18-24 months) or full dataset
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import argrelextrema
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')

# Import from our cycle activity detector
import sys
sys.path.insert(0, '/home/imagda/_invest2024/python/cycles')
from nvda_cycle_activity_detector import (
    load_data, detrend_data, detect_candidate_cycles_fft,
    analyze_cycle_activity, filter_active_cycles
)


def select_optimal_data_window(full_data, forecast_horizon_months):
    """
    Select optimal historical data window based on forecast horizon

    Args:
        full_data: Complete dataset
        forecast_horizon_months: 3 or 6 month forecast

    Returns:
        selected_data, window_info
    """
    total_days = len(full_data)

    if forecast_horizon_months == 3:
        # 3-month forecast: Use last 12 months (250 days) optimal
        optimal_days = 250
        max_days = 300
        min_days = 200

        recommended_days = min(optimal_days, total_days)

        info = {
            'horizon': '3-month',
            'recommended_days': recommended_days,
            'optimal_range': f'{min_days}-{max_days} days',
            'reasoning': 'Focus on recent regime, capture 2-3 repetitions of 60-120 day cycles'
        }

    elif forecast_horizon_months == 6:
        # 6-month forecast: Use last 18-24 months (375-500 days) optimal
        optimal_days = 450
        max_days = 500
        min_days = 375

        recommended_days = min(optimal_days, total_days)

        info = {
            'horizon': '6-month',
            'recommended_days': recommended_days,
            'optimal_range': f'{min_days}-{max_days} days',
            'reasoning': 'Capture longer structural cycles, 2-4 repetitions of 150-250 day cycles'
        }
    else:
        raise ValueError("forecast_horizon_months must be 3 or 6")

    # Select the data window
    if total_days > recommended_days:
        selected_data = full_data[-recommended_days:]
        info['actual_days_used'] = recommended_days
        info['data_truncated'] = True
    else:
        selected_data = full_data
        info['actual_days_used'] = total_days
        info['data_truncated'] = False

    return selected_data, info


def reconstruct_signal_from_cycles(cycle_analyses, time_points, use_weights=True):
    """Reconstruct signal from active cycles with optional weighting"""
    signal = np.zeros(len(time_points))
    total_weight = 0

    for analysis in cycle_analyses:
        if use_weights:
            persistence_weight = analysis['recent_persistence']
            fft_weight = analysis['fft_strength_normalized']
            weight = (persistence_weight * 0.6 + fft_weight * 0.4)
        else:
            weight = 1.0

        total_weight += weight

        period = analysis['period_days']
        frequency = analysis['frequency']
        phase = analysis['optimal_phase']
        amplitude = analysis['fft_amplitude']

        cycle = amplitude * np.sin(2 * np.pi * frequency * time_points + phase)
        signal += cycle * weight

    if total_weight > 0:
        signal = signal / total_weight

    signal = signal / len(time_points) * 2
    return signal


def project_forecast(cycle_analyses, historical_length, forecast_days):
    """Project cycles forward"""
    historical_time = np.arange(historical_length)
    forecast_time = np.arange(historical_length, historical_length + forecast_days)

    historical_signal = reconstruct_signal_from_cycles(cycle_analyses, historical_time)
    forecast_signal = reconstruct_signal_from_cycles(cycle_analyses, forecast_time)

    return historical_time, forecast_time, historical_signal, forecast_signal


def find_turning_points(time_array, signal, order=5):
    """Find peaks and troughs"""
    peak_indices = argrelextrema(signal, np.greater, order=order)[0]
    trough_indices = argrelextrema(signal, np.less, order=order)[0]

    return (peak_indices, trough_indices,
            time_array[peak_indices], time_array[trough_indices],
            signal[peak_indices], signal[trough_indices])


def calculate_confidence(cycle_analyses, forecast_days):
    """Calculate forecast confidence metrics"""
    n_cycles = len(cycle_analyses)
    avg_persistence = np.mean([c['recent_persistence'] for c in cycle_analyses])
    avg_phase_corr = np.mean([c['phase_correlation'] for c in cycle_analyses])
    shortest_cycle = min([c['period_days'] for c in cycle_analyses])

    # Time-based confidence
    if forecast_days <= shortest_cycle:
        time_conf = 'HIGH'
    elif forecast_days <= shortest_cycle * 2:
        time_conf = 'MEDIUM'
    else:
        time_conf = 'LOW'

    # Overall score
    cycle_score = min(n_cycles / 3.0, 1.0) * 30
    persistence_score = avg_persistence * 40
    correlation_score = avg_phase_corr * 30
    overall_score = cycle_score + persistence_score + correlation_score

    if overall_score >= 75:
        overall_conf = 'HIGH'
    elif overall_score >= 50:
        overall_conf = 'MEDIUM'
    else:
        overall_conf = 'LOW'

    return {
        'n_active_cycles': n_cycles,
        'avg_persistence': avg_persistence,
        'avg_phase_correlation': avg_phase_corr,
        'time_confidence': time_conf,
        'overall_confidence': overall_conf,
        'overall_score': overall_score,
        'shortest_cycle_days': shortest_cycle
    }


def run_complete_forecast(forecast_horizon_months, min_cycle_period=20, max_cycle_period=600):
    """
    Run complete forecast pipeline

    Args:
        forecast_horizon_months: 3 or 6
        min_cycle_period: Minimum cycle period to detect
        max_cycle_period: Maximum cycle period to detect

    Returns:
        results dictionary
    """
    print("="*80)
    print(f"NVDA {forecast_horizon_months}-MONTH FORECAST - OPTIMIZED DATA WINDOW")
    print("="*80)

    # Forecast days
    forecast_days = forecast_horizon_months * 21  # ~21 trading days per month

    # Load full data
    print("\n[1/7] Loading full dataset...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df_full = load_data(filepath)

    print(f"  ✓ Full dataset: {len(df_full)} trading days")
    print(f"  ✓ Date range: {df_full['Date'].iloc[0].strftime('%Y-%m-%d')} to "
          f"{df_full['Date'].iloc[-1].strftime('%Y-%m-%d')}")

    # Select optimal data window
    print(f"\n[2/7] Selecting optimal data window for {forecast_horizon_months}-month forecast...")
    df_selected, window_info = select_optimal_data_window(df_full, forecast_horizon_months)

    print(f"  ✓ Optimal window: {window_info['optimal_range']}")
    print(f"  ✓ Using: {window_info['actual_days_used']} days")
    print(f"  ✓ Reasoning: {window_info['reasoning']}")

    if window_info['data_truncated']:
        print(f"  ✓ Data truncated from {len(df_full)} to {len(df_selected)} days")
        print(f"  ✓ New date range: {df_selected['Date'].iloc[0].strftime('%Y-%m-%d')} to "
              f"{df_selected['Date'].iloc[-1].strftime('%Y-%m-%d')}")

    dates = df_selected['Date'].values
    prices = df_selected['Close'].values

    # Detrend
    print("\n[3/7] Detrending data...")
    detrended, trend, model = detrend_data(prices)
    print(f"  ✓ Linear trend removed")

    # Adjust cycle detection range based on forecast horizon
    if forecast_horizon_months == 3:
        # For 3-month: Focus on shorter/medium cycles
        min_cycle_period = 30
        max_cycle_period = 150
        n_candidates = 5
        print(f"\n[4/7] Detecting candidate cycles (optimized for 3-month forecast)...")
        print(f"  ✓ Cycle range: {min_cycle_period}-{max_cycle_period} days")
    else:
        # For 6-month: Include longer cycles
        min_cycle_period = 40
        max_cycle_period = 300
        n_candidates = 5
        print(f"\n[4/7] Detecting candidate cycles (optimized for 6-month forecast)...")
        print(f"  ✓ Cycle range: {min_cycle_period}-{max_cycle_period} days")

    candidates = detect_candidate_cycles_fft(
        detrended,
        n_cycles=n_candidates,
        min_period=min_cycle_period,
        max_period=max_cycle_period
    )

    print(f"  ✓ Found {len(candidates)} candidate cycles:")
    for i, cand in enumerate(candidates, 1):
        print(f"    {i}. {cand['period_days']:.0f} days (amplitude: {cand['amplitude']:.0f})")

    # Analyze activity
    print(f"\n[5/7] Analyzing cycle activity...")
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

    if len(active_cycles) == 0:
        print("\n  ✗ ERROR: No active cycles found!")
        print("    Try relaxing persistence thresholds or checking data quality")
        return None

    for i, cycle in enumerate(active_cycles, 1):
        print(f"    {i}. {cycle['period_days']:.0f} days "
              f"(persistence: {cycle['recent_persistence']*100:.0f}%, "
              f"correlation: {cycle['phase_correlation']:.2f})")

    # Generate forecast
    print(f"\n[6/7] Generating {forecast_days}-day forecast...")
    hist_time, fore_time, hist_signal, fore_signal = project_forecast(
        active_cycles, len(prices), forecast_days
    )

    # Find turning points
    fore_peak_idx, fore_trough_idx, _, _, _, _ = find_turning_points(
        fore_time, fore_signal, order=3
    )

    # Convert to price space
    X_hist = np.arange(len(prices)).reshape(-1, 1)
    trend_model = LinearRegression()
    trend_model.fit(X_hist, prices.reshape(-1, 1))

    def to_price_space(signal, time_points):
        X = time_points.reshape(-1, 1)
        trend_at_points = trend_model.predict(X).flatten()
        return signal + trend_at_points

    hist_price_signal = to_price_space(hist_signal, hist_time)
    fore_price_signal = to_price_space(fore_signal, fore_time)

    # Turning points in price space
    fore_peak_prices = to_price_space(fore_signal[fore_peak_idx],
                                      fore_time[fore_peak_idx]) if len(fore_peak_idx) > 0 else np.array([])
    fore_trough_prices = to_price_space(fore_signal[fore_trough_idx],
                                        fore_time[fore_trough_idx]) if len(fore_trough_idx) > 0 else np.array([])

    # Create forecast dates
    last_date = dates[-1]
    forecast_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=1),
        periods=forecast_days,
        freq='D'
    )

    # Calculate confidence
    print(f"\n[7/7] Calculating confidence metrics...")
    confidence = calculate_confidence(active_cycles, forecast_days)

    print(f"  ✓ Confidence: {confidence['overall_confidence']} ({confidence['overall_score']:.0f}/100)")
    print(f"  ✓ Active cycles: {confidence['n_active_cycles']}")
    print(f"  ✓ Avg persistence: {confidence['avg_persistence']*100:.0f}%")

    return {
        'horizon_months': forecast_horizon_months,
        'forecast_days': forecast_days,
        'window_info': window_info,
        'dates': dates,
        'prices': prices,
        'detrended': detrended,
        'active_cycles': active_cycles,
        'hist_time': hist_time,
        'fore_time': fore_time,
        'hist_signal': hist_signal,
        'fore_signal': fore_signal,
        'hist_price_signal': hist_price_signal,
        'fore_price_signal': fore_price_signal,
        'forecast_dates': forecast_dates,
        'peak_indices': fore_peak_idx,
        'trough_indices': fore_trough_idx,
        'peak_prices': fore_peak_prices,
        'trough_prices': fore_trough_prices,
        'confidence': confidence
    }


def create_forecast_visualization(results, save_suffix):
    """Create detailed forecast visualization"""

    fig = plt.figure(figsize=(20, 14))

    dates = results['dates']
    prices = results['prices']
    detrended = results['detrended']
    hist_price_signal = results['hist_price_signal']
    fore_price_signal = results['fore_price_signal']
    forecast_dates = results['forecast_dates']
    peak_idx = results['peak_indices']
    trough_idx = results['trough_indices']
    peak_prices = results['peak_prices']
    trough_prices = results['trough_prices']
    active_cycles = results['active_cycles']
    confidence = results['confidence']
    horizon = results['horizon_months']

    # 1. Main Price Chart with Forecast
    ax1 = plt.subplot(3, 2, 1)
    ax1.plot(dates, prices, 'b-', linewidth=2, label='Actual Price', alpha=0.7)
    ax1.plot(dates, hist_price_signal, 'g-', linewidth=2,
             label='Reconstructed', alpha=0.8)
    ax1.plot(forecast_dates, fore_price_signal, 'r--', linewidth=3,
             label=f'{horizon}-Month Forecast', alpha=0.9)

    if len(peak_idx) > 0:
        ax1.plot(forecast_dates[peak_idx], peak_prices, 'rv', markersize=16,
                label='Predicted Peaks', zorder=5, markeredgecolor='darkred', markeredgewidth=2)

    if len(trough_idx) > 0:
        ax1.plot(forecast_dates[trough_idx], trough_prices, 'g^', markersize=16,
                label='Predicted Troughs', zorder=5, markeredgecolor='darkgreen', markeredgewidth=2)

    ax1.axvline(x=dates[-1], color='black', linestyle='--', linewidth=2, alpha=0.5)
    ax1.set_title(f'NVDA {horizon}-Month Forecast | Confidence: {confidence["overall_confidence"]} ({confidence["overall_score"]:.0f}/100)',
                  fontsize=14, fontweight='bold')
    ax1.set_ylabel('Price ($)', fontsize=12)
    ax1.legend(loc='best', fontsize=10)
    ax1.grid(True, alpha=0.3)

    # 2. Detrended View
    ax2 = plt.subplot(3, 2, 2)
    hist_time = results['hist_time']
    fore_time = results['fore_time']
    hist_signal = results['hist_signal']
    fore_signal = results['fore_signal']

    ax2.plot(hist_time, detrended, 'gray', linewidth=1, label='Actual Detrended', alpha=0.5)
    ax2.plot(hist_time, hist_signal, 'g-', linewidth=2, label='Reconstructed', alpha=0.8)
    ax2.plot(fore_time, fore_signal, 'r--', linewidth=2.5, label='Forecast', alpha=0.9)

    if len(peak_idx) > 0:
        ax2.plot(fore_time[peak_idx], fore_signal[peak_idx], 'rv', markersize=14, zorder=5)
    if len(trough_idx) > 0:
        ax2.plot(fore_time[trough_idx], fore_signal[trough_idx], 'g^', markersize=14, zorder=5)

    ax2.axvline(x=len(prices), color='black', linestyle='--', linewidth=2)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax2.set_title('Detrended View: Pure Cycles', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Trading Days', fontsize=12)
    ax2.set_ylabel('Detrended Price', fontsize=12)
    ax2.legend(loc='best', fontsize=10)
    ax2.grid(True, alpha=0.3)

    # 3. Individual Cycles
    ax3 = plt.subplot(3, 2, 3)
    colors = ['red', 'blue', 'green', 'orange', 'purple']

    for i, cycle in enumerate(active_cycles[:5]):
        single_hist = reconstruct_signal_from_cycles([cycle], hist_time, use_weights=False)
        single_fore = reconstruct_signal_from_cycles([cycle], fore_time, use_weights=False)

        period = cycle['period_days']
        pers = cycle['recent_persistence']
        label = f"{period:.0f}d (pers:{pers*100:.0f}%)"

        ax3.plot(hist_time, single_hist, color=colors[i%5], linewidth=1.5,
                alpha=0.5, label=label)
        ax3.plot(fore_time, single_fore, color=colors[i%5], linewidth=2,
                linestyle='--', alpha=0.8)

    ax3.axvline(x=len(prices), color='black', linestyle='--', linewidth=2)
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax3.set_title(f'Individual Active Cycles ({len(active_cycles)} total)',
                  fontsize=14, fontweight='bold')
    ax3.set_xlabel('Trading Days', fontsize=12)
    ax3.set_ylabel('Amplitude', fontsize=12)
    ax3.legend(loc='best', fontsize=9)
    ax3.grid(True, alpha=0.3)

    # 4. Cycle Phase Positions
    ax4 = plt.subplot(3, 2, 4)

    for i, cycle in enumerate(active_cycles[:5]):
        period = cycle['period_days']
        phase = cycle['optimal_phase']
        freq = cycle['frequency']

        cycle_time = np.linspace(0, period * 2, 1000)
        cycle_signal = np.sin(2 * np.pi * freq * cycle_time + phase)

        ax4.plot(cycle_time, cycle_signal, color=colors[i%5], linewidth=2,
                label=f"{period:.0f}d", alpha=0.7)

        current_t = len(prices) % period
        current_val = np.sin(2 * np.pi * freq * current_t + phase)
        ax4.plot(current_t, current_val, 'o', color=colors[i%5],
                markersize=15, markeredgecolor='black', markeredgewidth=2)

    ax4.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax4.set_title('Current Phase Position', fontsize=14, fontweight='bold')
    ax4.set_xlabel('Days into Cycle', fontsize=12)
    ax4.set_ylabel('Cycle Amplitude', fontsize=12)
    ax4.legend(loc='best', fontsize=9)
    ax4.grid(True, alpha=0.3)

    # 5. Detailed Forecast Window
    ax5 = plt.subplot(3, 2, 5)

    lookback = min(30, len(prices))
    recent_prices = prices[-lookback:]

    ax5.plot(range(len(recent_prices)), recent_prices, 'b-', linewidth=2.5,
            label='Recent Actual', alpha=0.7)
    ax5.plot(range(len(recent_prices), len(recent_prices) + len(fore_price_signal)),
            fore_price_signal, 'r--', linewidth=3, label='Forecast', alpha=0.9)

    if len(peak_idx) > 0:
        peak_pos = len(recent_prices) + peak_idx
        ax5.plot(peak_pos, peak_prices, 'rv', markersize=16, zorder=5,
                markeredgecolor='darkred', markeredgewidth=2)

        for pos, price, date in zip(peak_pos, peak_prices, forecast_dates[peak_idx]):
            ax5.annotate(f'{date.strftime("%m/%d")}\n${price:.0f}',
                        xy=(pos, price), xytext=(5, 10),
                        textcoords='offset points', fontsize=9,
                        bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.2'))

    if len(trough_idx) > 0:
        trough_pos = len(recent_prices) + trough_idx
        ax5.plot(trough_pos, trough_prices, 'g^', markersize=16, zorder=5,
                markeredgecolor='darkgreen', markeredgewidth=2)

        for pos, price, date in zip(trough_pos, trough_prices, forecast_dates[trough_idx]):
            ax5.annotate(f'{date.strftime("%m/%d")}\n${price:.0f}',
                        xy=(pos, price), xytext=(5, -15),
                        textcoords='offset points', fontsize=9,
                        bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.2'))

    ax5.axvline(x=len(recent_prices), color='black', linestyle='--', linewidth=2)
    ax5.set_title(f'Forecast Detail: Next {results["forecast_days"]} Trading Days (~{horizon} months)',
                  fontsize=14, fontweight='bold')
    ax5.set_xlabel('Days from Window Start', fontsize=12)
    ax5.set_ylabel('Price ($)', fontsize=12)
    ax5.legend(loc='best', fontsize=10)
    ax5.grid(True, alpha=0.3)

    # 6. Summary Table
    ax6 = plt.subplot(3, 2, 6)
    ax6.axis('off')

    table_lines = []
    table_lines.append(f"═══ {horizon}-MONTH FORECAST SUMMARY ═══")
    table_lines.append("")
    table_lines.append(f"Data Window Used: {results['window_info']['actual_days_used']} days")
    table_lines.append(f"Forecast Horizon: {results['forecast_days']} trading days (~{horizon} months)")
    table_lines.append(f"Current Price: ${prices[-1]:.2f}")
    table_lines.append("")
    table_lines.append("CONFIDENCE METRICS:")
    table_lines.append(f"  Overall: {confidence['overall_confidence']} ({confidence['overall_score']:.0f}/100)")
    table_lines.append(f"  Time Horizon: {confidence['time_confidence']}")
    table_lines.append(f"  Active Cycles: {confidence['n_active_cycles']}")
    table_lines.append(f"  Avg Persistence: {confidence['avg_persistence']*100:.0f}%")
    table_lines.append(f"  Avg Correlation: {confidence['avg_phase_correlation']:.2f}")
    table_lines.append("")
    table_lines.append("ACTIVE CYCLES:")
    for i, cycle in enumerate(active_cycles, 1):
        table_lines.append(f"  {i}. {cycle['period_days']:.0f} days "
                          f"(pers:{cycle['recent_persistence']*100:.0f}%)")
    table_lines.append("")
    table_lines.append("PREDICTED TURNING POINTS:")
    table_lines.append("─" * 45)

    # Combine turning points
    turning_points = []
    for idx, date, price in zip(peak_idx, forecast_dates[peak_idx], peak_prices):
        turning_points.append(('PEAK', idx, date, price))
    for idx, date, price in zip(trough_idx, forecast_dates[trough_idx], trough_prices):
        turning_points.append(('TROUGH', idx, date, price))

    turning_points.sort(key=lambda x: x[1])

    if len(turning_points) > 0:
        for tp_type, idx, date, price in turning_points[:6]:  # Show first 6
            days_ahead = idx + 1
            change = price - prices[-1]
            change_pct = (change / prices[-1]) * 100
            symbol = '▲' if tp_type == 'PEAK' else '▼'
            table_lines.append(f"{symbol} {tp_type}: {date.strftime('%Y-%m-%d')} "
                             f"(+{days_ahead}d)")
            table_lines.append(f"   Price: ${price:.2f} ({change:+.2f}, {change_pct:+.1f}%)")
    else:
        table_lines.append("No clear turning points detected")

    table_text = '\n'.join(table_lines)

    conf_colors = {'HIGH': 'lightgreen', 'MEDIUM': 'lightyellow', 'LOW': 'lightcoral'}
    bg_color = conf_colors[confidence['overall_confidence']]

    ax6.text(0.05, 0.95, table_text,
            transform=ax6.transAxes,
            fontsize=9,
            verticalalignment='top',
            fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor=bg_color, alpha=0.5))

    plt.tight_layout()

    filename = f'/home/imagda/_invest2024/python/cycles/nvda_forecast_{save_suffix}.png'
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    print(f"\n✓ Forecast visualization saved to: nvda_forecast_{save_suffix}.png")

    return filename


def print_detailed_summary(results):
    """Print detailed text summary"""

    horizon = results['horizon_months']
    forecast_days = results['forecast_days']
    prices = results['prices']
    forecast_dates = results['forecast_dates']
    peak_idx = results['peak_indices']
    trough_idx = results['trough_indices']
    peak_prices = results['peak_prices']
    trough_prices = results['trough_prices']
    confidence = results['confidence']

    print("\n" + "="*80)
    print(f"{horizon}-MONTH FORECAST SUMMARY")
    print("="*80)

    print(f"\nForecast Period: {forecast_days} trading days (~{horizon} months)")
    print(f"Current Price: ${prices[-1]:.2f}")
    print(f"Forecast End Date: {forecast_dates[-1].strftime('%Y-%m-%d')}")

    print(f"\nConfidence Assessment:")
    print(f"  Overall: {confidence['overall_confidence']} ({confidence['overall_score']:.0f}/100)")
    print(f"  Time Horizon: {confidence['time_confidence']}")
    print(f"  Active Cycles: {confidence['n_active_cycles']}")
    print(f"  Average Persistence: {confidence['avg_persistence']*100:.1f}%")

    # Next turning point
    print(f"\n" + "="*80)
    print("NEXT IMMEDIATE TURNING POINT")
    print("="*80)

    next_peak = (peak_idx[0], forecast_dates[peak_idx[0]], peak_prices[0]) if len(peak_idx) > 0 else None
    next_trough = (trough_idx[0], forecast_dates[trough_idx[0]], trough_prices[0]) if len(trough_idx) > 0 else None

    if next_peak and next_trough:
        if next_peak[0] < next_trough[0]:
            print(f"\n🎯 NEXT: PEAK on {next_peak[1].strftime('%Y-%m-%d')}")
            print(f"   Est. Price: ${next_peak[2]:.2f}")
            print(f"   Days Ahead: {next_peak[0] + 1}")
            print(f"   Change: ${next_peak[2] - prices[-1]:+.2f} ({(next_peak[2]/prices[-1]-1)*100:+.1f}%)")
            print(f"   📊 Action: Consider taking profits / reduce long positions")
        else:
            print(f"\n🎯 NEXT: TROUGH on {next_trough[1].strftime('%Y-%m-%d')}")
            print(f"   Est. Price: ${next_trough[2]:.2f}")
            print(f"   Days Ahead: {next_trough[0] + 1}")
            print(f"   Change: ${next_trough[2] - prices[-1]:+.2f} ({(next_trough[2]/prices[-1]-1)*100:+.1f}%)")
            print(f"   📊 Action: Consider buying opportunity / add to positions")
    elif next_peak:
        print(f"\n🎯 NEXT: PEAK on {next_peak[1].strftime('%Y-%m-%d')}")
        print(f"   Est. Price: ${next_peak[2]:.2f}")
        print(f"   Days Ahead: {next_peak[0] + 1}")
    elif next_trough:
        print(f"\n🎯 NEXT: TROUGH on {next_trough[1].strftime('%Y-%m-%d')}")
        print(f"   Est. Price: ${next_trough[2]:.2f}")
        print(f"   Days Ahead: {next_trough[0] + 1}")
    else:
        print("\n  No clear turning point in near-term forecast")

    # All turning points
    if len(peak_idx) > 0 or len(trough_idx) > 0:
        print(f"\n" + "="*80)
        print(f"ALL PREDICTED TURNING POINTS ({horizon}-MONTH HORIZON)")
        print("="*80)

        turning_points = []
        for idx, date, price in zip(peak_idx, forecast_dates[peak_idx], peak_prices):
            turning_points.append(('PEAK', idx, date, price))
        for idx, date, price in zip(trough_idx, forecast_dates[trough_idx], trough_prices):
            turning_points.append(('TROUGH', idx, date, price))

        turning_points.sort(key=lambda x: x[1])

        for tp_type, idx, date, price in turning_points:
            days_ahead = idx + 1
            change = price - prices[-1]
            change_pct = (change / prices[-1]) * 100
            symbol = '▲' if tp_type == 'PEAK' else '▼'

            print(f"\n{symbol} {tp_type}: {date.strftime('%Y-%m-%d')} (+{days_ahead} trading days)")
            print(f"   Estimated Price: ${price:.2f}")
            print(f"   Change from current: ${change:+.2f} ({change_pct:+.1f}%)")

    print("\n" + "="*80)


def main():
    """Main execution: Generate both 3-month and 6-month forecasts"""

    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    NVDA COMPLETE FORECAST - 3-MONTH AND 6-MONTH PREDICTIONS".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80 + "\n")

    # Generate 3-month forecast
    print("\n" + "▓"*80)
    print("▓  PART 1: 3-MONTH FORECAST (SHORT-TERM)")
    print("▓"*80)

    results_3m = run_complete_forecast(forecast_horizon_months=3)

    if results_3m:
        create_forecast_visualization(results_3m, '3month')
        print_detailed_summary(results_3m)

    print("\n\n")

    # Generate 6-month forecast
    print("▓"*80)
    print("▓  PART 2: 6-MONTH FORECAST (MEDIUM-TERM)")
    print("▓"*80)

    results_6m = run_complete_forecast(forecast_horizon_months=6)

    if results_6m:
        create_forecast_visualization(results_6m, '6month')
        print_detailed_summary(results_6m)

    # Comparison summary
    if results_3m and results_6m:
        print("\n\n" + "█"*80)
        print("█" + " "*78 + "█")
        print("█" + "    FORECAST COMPARISON SUMMARY".center(78) + "█")
        print("█" + " "*78 + "█")
        print("█"*80)

        print(f"\n{'Metric':<30} {'3-Month':<25} {'6-Month':<25}")
        print("─"*80)
        print(f"{'Data Window Used':<30} {results_3m['window_info']['actual_days_used']:>10} days {'':>14} {results_6m['window_info']['actual_days_used']:>10} days")
        print(f"{'Forecast Days':<30} {results_3m['forecast_days']:>10} days {'':>14} {results_6m['forecast_days']:>10} days")
        print(f"{'Active Cycles':<30} {results_3m['confidence']['n_active_cycles']:>10} {'':>14} {results_6m['confidence']['n_active_cycles']:>10}")
        print(f"{'Avg Persistence':<30} {results_3m['confidence']['avg_persistence']*100:>10.1f}% {'':>14} {results_6m['confidence']['avg_persistence']*100:>10.1f}%")
        print(f"{'Overall Confidence':<30} {results_3m['confidence']['overall_confidence']:>10} ({results_3m['confidence']['overall_score']:.0f}) {'':>5} {results_6m['confidence']['overall_confidence']:>10} ({results_6m['confidence']['overall_score']:.0f})")
        print(f"{'Predicted Peaks':<30} {len(results_3m['peak_indices']):>10} {'':>14} {len(results_6m['peak_indices']):>10}")
        print(f"{'Predicted Troughs':<30} {len(results_3m['trough_indices']):>10} {'':>14} {len(results_6m['trough_indices']):>10}")

        print("\n" + "█"*80)
        print("\n✓ Both forecasts generated successfully!")
        print("  - nvda_forecast_3month.png")
        print("  - nvda_forecast_6month.png")
        print("\n" + "█"*80)


if __name__ == "__main__":
    main()
