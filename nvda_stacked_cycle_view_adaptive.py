"""
NVDA Stacked Cycle View - Adaptive Detrending Version
Author: Claude Code
Description: Improved version with better detrending methods and reconstructed price validation.
             This version uses adaptive detrending (moving average, polynomial, or HP filter)
             instead of simple linear trend, so cycles better align with actual price movements.

Improvements:
- Multiple detrending options (moving average, polynomial, HP filter)
- Reconstructed price panel (Trend + Cycles) vs Actual to validate fit
- Cycles now align better with actual price tops and bottoms
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from scipy.signal import savgol_filter
import warnings
warnings.filterwarnings('ignore')

import sys
sys.path.insert(0, '/home/imagda/_invest2024/python/cycles')
from nvda_cycle_activity_detector import (
    load_data, detect_candidate_cycles_fft,
    analyze_cycle_activity, filter_active_cycles
)


# ============================================================================
# IMPROVED DETRENDING METHODS
# ============================================================================

def detrend_moving_average(prices, window=100):
    """
    Detrend using moving average as trend

    Args:
        prices: Array of prices
        window: Moving average window (default 100 days)

    Returns:
        detrended: Detrended prices
        trend: Moving average trend
    """
    # Use centered moving average where possible
    trend = pd.Series(prices).rolling(window=window, center=True).mean().values

    # Fill edges with regular moving average
    trend[:window//2] = pd.Series(prices).rolling(window=window, center=False).mean().values[:window//2]
    trend[-(window//2):] = pd.Series(prices[::-1]).rolling(window=window, center=False).mean().values[:window//2][::-1]

    # Fill any remaining NaN with linear interpolation
    trend = pd.Series(trend).interpolate(method='linear').fillna(method='bfill').fillna(method='ffill').values

    detrended = prices - trend

    return detrended, trend


def detrend_polynomial(prices, order=2):
    """
    Detrend using polynomial fit

    Args:
        prices: Array of prices
        order: Polynomial order (2=quadratic, 3=cubic)

    Returns:
        detrended: Detrended prices
        trend: Polynomial trend
    """
    x = np.arange(len(prices))
    coeffs = np.polyfit(x, prices, order)
    trend = np.polyval(coeffs, x)
    detrended = prices - trend

    return detrended, trend


def detrend_hp_filter(prices, lamb=1600):
    """
    Detrend using Hodrick-Prescott filter

    Args:
        prices: Array of prices
        lamb: Smoothing parameter (1600 for quarterly data, 100-400 for daily)

    Returns:
        detrended: Detrended prices (cycle component)
        trend: HP trend component
    """
    try:
        from statsmodels.tsa.filters.hp_filter import hpfilter
        cycle, trend = hpfilter(prices, lamb=lamb)
        return cycle, trend
    except ImportError:
        print("  ⚠ statsmodels not available, falling back to polynomial detrending")
        return detrend_polynomial(prices, order=2)


def detrend_savgol(prices, window=101, polyorder=3):
    """
    Detrend using Savitzky-Golay filter (polynomial smoothing)

    Args:
        prices: Array of prices
        window: Window length (must be odd, default 101)
        polyorder: Polynomial order (default 3)

    Returns:
        detrended: Detrended prices
        trend: Smoothed trend
    """
    # Ensure window is odd
    if window % 2 == 0:
        window += 1

    # Ensure window is not larger than data
    window = min(window, len(prices) - 1)
    if window % 2 == 0:
        window -= 1

    trend = savgol_filter(prices, window_length=window, polyorder=polyorder)
    detrended = prices - trend

    return detrended, trend


def detrend_data_adaptive(prices, method='moving_average', **kwargs):
    """
    Adaptive detrending with multiple method options

    Args:
        prices: Array of prices
        method: 'moving_average', 'polynomial', 'hp_filter', 'savgol'
        **kwargs: Method-specific parameters

    Returns:
        detrended: Detrended prices
        trend: Trend component
        method_name: Name of method used
    """
    if method == 'moving_average':
        window = kwargs.get('window', 100)
        detrended, trend = detrend_moving_average(prices, window=window)
        method_name = f"Moving Average ({window}d)"

    elif method == 'polynomial':
        order = kwargs.get('order', 2)
        detrended, trend = detrend_polynomial(prices, order=order)
        method_name = f"Polynomial (order {order})"

    elif method == 'hp_filter':
        lamb = kwargs.get('lamb', 1600)
        detrended, trend = detrend_hp_filter(prices, lamb=lamb)
        method_name = f"HP Filter (λ={lamb})"

    elif method == 'savgol':
        window = kwargs.get('window', 101)
        polyorder = kwargs.get('polyorder', 3)
        detrended, trend = detrend_savgol(prices, window=window, polyorder=polyorder)
        method_name = f"Savitzky-Golay ({window}d)"

    else:
        raise ValueError(f"Unknown detrending method: {method}")

    return detrended, trend, method_name


# ============================================================================
# CYCLE RECONSTRUCTION
# ============================================================================

def calculate_phase_degrees(cycle, time_points):
    """Calculate phase in degrees for visualization"""
    freq = cycle['frequency']
    phase_shift = cycle['optimal_phase']
    phase_radians = (2 * np.pi * freq * time_points + phase_shift) % (2 * np.pi)
    phase_degrees = np.degrees(phase_radians)
    return phase_degrees


def reconstruct_single_cycle(cycle, time_points, n_total):
    """Reconstruct a single cycle signal"""
    freq = cycle['frequency']
    amp = cycle['fft_amplitude']
    phase = cycle['optimal_phase']
    signal = amp * np.sin(2 * np.pi * freq * time_points + phase)
    signal = signal / n_total * 2
    return signal


def reconstruct_all_cycles(active_cycles, time_points, n_total):
    """
    Reconstruct combined signal from all cycles

    Returns:
        combined_cycles: Sum of all cycle signals
    """
    combined = np.zeros(len(time_points))
    for cycle in active_cycles:
        cycle_signal = reconstruct_single_cycle(cycle, time_points, n_total)
        combined += cycle_signal
    return combined


# ============================================================================
# PHASING OSCILLATOR
# ============================================================================

def define_segment_scores():
    """Define scoring system for 16 phase segments"""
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

        for i, phase in enumerate(phase_radians):
            seg_size = 2 * np.pi / 16
            segment = int(phase // seg_size) % 16
            score = segment_scores.get(segment, 0)
            combined_score[i] += score

    return combined_score


# ============================================================================
# VISUALIZATION
# ============================================================================

def create_stacked_cycle_view_adaptive(dates, prices, detrended, trend, active_cycles,
                                       forecast_horizon_months, detrend_method_name):
    """
    Create vertically stacked view with adaptive detrending

    Layout:
    - Panel 1: Original Price with Trend
    - Panel 2: Reconstructed Price (Trend + Cycles) vs Actual Price
    - Panel 3: Detrended Price
    - Panel 4: Phasing Oscillator
    - For each cycle:
      - Panel N: Cycle signal
      - Panel N+1: Cycle phase (0-360°)
    """
    n_cycles = len(active_cycles)
    n_rows = 4 + (2 * n_cycles)  # price + reconstructed + detrended + oscillator + 2*cycles

    fig, axes = plt.subplots(n_rows, 1, figsize=(20, 4 * n_rows), sharex=True)
    if n_rows == 1:
        axes = [axes]

    time_points = np.arange(len(prices))
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']

    # ========================================================================
    # Panel 1: Original Price with Adaptive Trend
    # ========================================================================
    ax_idx = 0
    axes[ax_idx].plot(dates, prices, 'b-', linewidth=2, alpha=0.8, label='Actual Price')
    axes[ax_idx].plot(dates, trend, 'r--', linewidth=2, alpha=0.7, label=f'Trend ({detrend_method_name})')

    axes[ax_idx].set_title('Original NVDA Price with Adaptive Trend', fontsize=14, fontweight='bold')
    axes[ax_idx].set_ylabel('Price ($)', fontsize=12)
    axes[ax_idx].legend(loc='upper left', fontsize=10)
    axes[ax_idx].grid(True, alpha=0.3)

    # ========================================================================
    # Panel 2: Reconstructed Price vs Actual (VALIDATION)
    # ========================================================================
    ax_idx = 1

    # Reconstruct combined cycles
    combined_cycles = reconstruct_all_cycles(active_cycles, time_points, len(prices))

    # Reconstructed price = Trend + Cycles
    reconstructed_price = trend + combined_cycles

    # Plot actual vs reconstructed
    axes[ax_idx].plot(dates, prices, 'gray', linewidth=2, alpha=0.6, label='Actual Price')
    axes[ax_idx].plot(dates, reconstructed_price, 'purple', linewidth=2.5, alpha=0.8, label='Reconstructed (Trend + Cycles)')

    # Calculate fit quality
    correlation = np.corrcoef(prices, reconstructed_price)[0, 1]
    rmse = np.sqrt(np.mean((prices - reconstructed_price)**2))

    axes[ax_idx].set_title(f'Reconstructed Price Validation (R={correlation:.3f}, RMSE=${rmse:.2f})',
                          fontsize=14, fontweight='bold')
    axes[ax_idx].set_ylabel('Price ($)', fontsize=12)
    axes[ax_idx].legend(loc='upper left', fontsize=10)
    axes[ax_idx].grid(True, alpha=0.3)

    # Add fit quality box
    fit_text = f'Correlation: {correlation:.3f}\n'
    fit_text += f'RMSE: ${rmse:.2f}\n'
    if correlation > 0.85:
        fit_text += 'Fit Quality: EXCELLENT'
        box_color = 'lightgreen'
    elif correlation > 0.70:
        fit_text += 'Fit Quality: GOOD'
        box_color = 'lightyellow'
    else:
        fit_text += 'Fit Quality: POOR'
        box_color = 'lightcoral'

    axes[ax_idx].text(0.02, 0.98, fit_text,
                     transform=axes[ax_idx].transAxes,
                     verticalalignment='top',
                     fontsize=10,
                     bbox=dict(boxstyle='round', facecolor=box_color, alpha=0.7))

    # ========================================================================
    # Panel 3: Detrended Price
    # ========================================================================
    ax_idx = 2
    axes[ax_idx].plot(dates, detrended, 'g-', linewidth=2, alpha=0.8)
    axes[ax_idx].axhline(y=0, color='black', linestyle='-', linewidth=1)
    axes[ax_idx].fill_between(dates, detrended, 0, alpha=0.2, color='green')

    axes[ax_idx].set_title('Detrended Price (Pure Cycles)', fontsize=14, fontweight='bold')
    axes[ax_idx].set_ylabel('Detrended ($)', fontsize=12)
    axes[ax_idx].grid(True, alpha=0.3)

    stats_text = f'Mean: {np.mean(detrended):.2f}\n'
    stats_text += f'Std: {np.std(detrended):.2f}\n'
    stats_text += f'Range: [{np.min(detrended):.2f}, {np.max(detrended):.2f}]'
    axes[ax_idx].text(0.02, 0.98, stats_text,
                     transform=axes[ax_idx].transAxes,
                     verticalalignment='top',
                     fontsize=9,
                     bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    # ========================================================================
    # Panel 4: Phasing Oscillator
    # ========================================================================
    ax_idx = 3

    phasing_score = calculate_phasing_oscillator(active_cycles, time_points)

    axes[ax_idx].plot(dates, phasing_score, 'purple', linewidth=2.5, alpha=0.8, label='Phasing Score')
    axes[ax_idx].axhline(y=0, color='black', linestyle='-', linewidth=1)

    max_score = len(active_cycles) * 100
    threshold_high = max_score * 0.75
    threshold_low = -max_score * 0.75

    axes[ax_idx].axhline(y=threshold_high, color='green', linestyle='--',
                        linewidth=1.5, alpha=0.6, label=f'Bullish Threshold (+{threshold_high:.0f})')
    axes[ax_idx].axhline(y=threshold_low, color='red', linestyle='--',
                        linewidth=1.5, alpha=0.6, label=f'Bearish Threshold ({threshold_low:.0f})')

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
        ax_idx = 4 + (i * 2)

        cycle_signal = reconstruct_single_cycle(cycle, time_points, len(prices))

        axes[ax_idx].plot(dates, cycle_signal, color=color, linewidth=2.5, alpha=0.8)
        axes[ax_idx].axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        axes[ax_idx].fill_between(dates, cycle_signal, 0,
                                 where=cycle_signal >= 0,
                                 alpha=0.2, color='green', label='Bullish')
        axes[ax_idx].fill_between(dates, cycle_signal, 0,
                                 where=cycle_signal < 0,
                                 alpha=0.2, color='red', label='Bearish')

        title = f'Cycle {i+1}: {period:.0f} days '
        title += f'(Persistence: {persistence*100:.0f}%, Correlation: {correlation:.2f})'
        axes[ax_idx].set_title(title, fontsize=13, fontweight='bold', color=color)
        axes[ax_idx].set_ylabel('Amplitude', fontsize=11)
        axes[ax_idx].legend(loc='upper right', fontsize=9)
        axes[ax_idx].grid(True, alpha=0.3)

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
        ax_idx = 5 + (i * 2)

        phase_degrees = calculate_phase_degrees(cycle, time_points)

        axes[ax_idx].plot(dates, phase_degrees, color=color, linewidth=2, alpha=0.8)

        axes[ax_idx].axhspan(0, 90, alpha=0.1, color='green', label='Rising')
        axes[ax_idx].axhspan(90, 180, alpha=0.1, color='red', label='Falling')
        axes[ax_idx].axhspan(180, 270, alpha=0.1, color='green')
        axes[ax_idx].axhspan(270, 360, alpha=0.1, color='red')

        axes[ax_idx].axhline(y=0, color='black', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Bottom (0°/360°)')
        axes[ax_idx].axhline(y=90, color='blue', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Rising (90°)')
        axes[ax_idx].axhline(y=180, color='black', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Top (180°)')
        axes[ax_idx].axhline(y=270, color='blue', linestyle='--',
                            linewidth=0.5, alpha=0.5, label='Falling (270°)')

        axes[ax_idx].set_title(f'Cycle {i+1} Phase - {period:.0f} days',
                              fontsize=13, fontweight='bold', color=color)
        axes[ax_idx].set_ylabel('Phase (degrees)', fontsize=11)
        axes[ax_idx].set_ylim(0, 360)
        axes[ax_idx].legend(loc='upper right', fontsize=8, ncol=2)
        axes[ax_idx].grid(True, alpha=0.3)

        current_phase = phase_degrees[-1]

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

        axes[ax_idx].plot(dates[-1], current_phase, 'o',
                         color=color, markersize=12,
                         markeredgecolor='black', markeredgewidth=2)

    # ========================================================================
    # Final touches
    # ========================================================================
    axes[-1].set_xlabel('Date', fontsize=12, fontweight='bold')

    fig.suptitle(f'NVDA Adaptive Stacked Cycle View - {forecast_horizon_months}-Month ({detrend_method_name}, {n_cycles} Cycles)',
                fontsize=16, fontweight='bold', y=0.995)

    plt.tight_layout()

    # Create safe filename from method name
    method_safe = detrend_method_name.replace(' ', '_').replace('(', '').replace(')', '').replace('=', '').lower()
    save_path = f'/home/imagda/_invest2024/python/cycles/nvda_stacked_{method_safe}_{forecast_horizon_months}month.png'
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Adaptive stacked view saved to: {save_path.split('/')[-1]}")

    return save_path, correlation, rmse


# ============================================================================
# MAIN WORKFLOW
# ============================================================================

def run_stacked_view_adaptive(forecast_horizon_months, detrend_method='moving_average', **detrend_kwargs):
    """
    Run adaptive stacked cycle view analysis

    Args:
        forecast_horizon_months: 3 or 6
        detrend_method: 'moving_average', 'polynomial', 'hp_filter', 'savgol'
        **detrend_kwargs: Method-specific parameters
    """
    print("="*80)
    print(f"NVDA ADAPTIVE STACKED CYCLE VIEW - {forecast_horizon_months}-MONTH")
    print(f"Detrending Method: {detrend_method.upper()}")
    print("="*80)

    # Load data
    print("\n[1/5] Loading data...")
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

    # Adaptive detrend
    print(f"\n[2/5] Detrending with {detrend_method}...")
    detrended, trend, method_name = detrend_data_adaptive(prices, method=detrend_method, **detrend_kwargs)
    print(f"  ✓ Method: {method_name}")

    # Detect cycles
    print("\n[3/5] Detecting cycles...")

    if forecast_horizon_months == 3:
        min_period, max_period = 30, 150
    else:
        min_period, max_period = 40, 300

    candidates = detect_candidate_cycles_fft(
        detrended, n_cycles=5,
        min_period=min_period, max_period=max_period
    )

    print("\n[4/5] Analyzing cycle activity...")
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
    print("\n[5/5] Creating adaptive stacked visualization...")
    save_path, correlation, rmse = create_stacked_cycle_view_adaptive(
        dates, prices, detrended, trend, active_cycles,
        forecast_horizon_months, method_name
    )

    print("\n" + "="*80)
    print("ADAPTIVE STACKED VIEW COMPLETE")
    print("="*80)
    print(f"\nFile: {save_path}")
    print(f"\nDetrending: {method_name}")
    print(f"Reconstruction Quality:")
    print(f"  - Correlation: {correlation:.3f}")
    print(f"  - RMSE: ${rmse:.2f}")

    if correlation > 0.85:
        print(f"  - Quality: EXCELLENT ✓✓✓")
    elif correlation > 0.70:
        print(f"  - Quality: GOOD ✓✓")
    else:
        print(f"  - Quality: POOR ✗")

    print(f"\nLayout:")
    print(f"  1. Original Price with {method_name} Trend")
    print(f"  2. Reconstructed Price Validation (Trend + Cycles)")
    print(f"  3. Detrended Price")
    print(f"  4. Phasing Oscillator")
    for i, cycle in enumerate(active_cycles, 1):
        print(f"  {4 + (i-1)*2 + 1}. Cycle {i} Signal ({cycle['period_days']:.0f}d)")
        print(f"  {4 + (i-1)*2 + 2}. Cycle {i} Phase")
    print("="*80)

    return active_cycles, save_path, correlation, rmse


def main():
    """Generate adaptive stacked views for both forecasts with multiple detrending methods"""

    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    NVDA ADAPTIVE STACKED CYCLE VIEW".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80 + "\n")

    # Test different detrending methods
    methods = [
        ('moving_average', {'window': 100}),
        ('polynomial', {'order': 2}),
        ('savgol', {'window': 101, 'polyorder': 3}),
    ]

    results = {}

    for method_name, kwargs in methods:
        print("\n\n" + "▓"*80)
        print(f"▓  TESTING: {method_name.upper()}")
        print("▓"*80)

        # 3-month
        print("\n" + "─"*80)
        print("  3-MONTH FORECAST")
        print("─"*80)

        active_3m, path_3m, corr_3m, rmse_3m = run_stacked_view_adaptive(
            forecast_horizon_months=3,
            detrend_method=method_name,
            **kwargs
        )

        # 6-month
        print("\n" + "─"*80)
        print("  6-MONTH FORECAST")
        print("─"*80)

        active_6m, path_6m, corr_6m, rmse_6m = run_stacked_view_adaptive(
            forecast_horizon_months=6,
            detrend_method=method_name,
            **kwargs
        )

        results[method_name] = {
            '3m': {'path': path_3m, 'corr': corr_3m, 'rmse': rmse_3m, 'cycles': len(active_3m)},
            '6m': {'path': path_6m, 'corr': corr_6m, 'rmse': rmse_6m, 'cycles': len(active_6m)}
        }

    # Summary comparison
    print("\n\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "    COMPARISON OF DETRENDING METHODS".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80)

    print("\n3-MONTH FORECAST:")
    print("-" * 80)
    print(f"{'Method':<20} {'Correlation':<15} {'RMSE':<15} {'Cycles':<10}")
    print("-" * 80)
    for method_name in results.keys():
        r = results[method_name]['3m']
        print(f"{method_name:<20} {r['corr']:>6.3f}          ${r['rmse']:>6.2f}         {r['cycles']}")

    print("\n6-MONTH FORECAST:")
    print("-" * 80)
    print(f"{'Method':<20} {'Correlation':<15} {'RMSE':<15} {'Cycles':<10}")
    print("-" * 80)
    for method_name in results.keys():
        r = results[method_name]['6m']
        print(f"{method_name:<20} {r['corr']:>6.3f}          ${r['rmse']:>6.2f}         {r['cycles']}")

    # Best method recommendation
    print("\n" + "█"*80)
    print("\nRECOMMENDATION:")

    best_3m = max(results.keys(), key=lambda m: results[m]['3m']['corr'])
    best_6m = max(results.keys(), key=lambda m: results[m]['6m']['corr'])

    print(f"\n  3-Month: {best_3m.upper()} (R={results[best_3m]['3m']['corr']:.3f})")
    print(f"  6-Month: {best_6m.upper()} (R={results[best_6m]['6m']['corr']:.3f})")

    print("\n" + "█"*80)


if __name__ == "__main__":
    main()
