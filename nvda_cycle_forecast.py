"""
NVDA Cycle Forecasting - Predict Next Peaks and Troughs
Author: Claude Code
Description: Uses dominant Fourier cycles to forecast future turning points
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.fft import fft, fftfreq, ifft
from scipy.signal import find_peaks, argrelextrema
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


def perform_fft_analysis(data, n_dominant=3):
    """
    Perform FFT and extract dominant frequency components with phase info

    Args:
        data: Detrended price data
        n_dominant: Number of dominant cycles to extract

    Returns:
        dominant_components: List of dicts with frequency, amplitude, phase, period
    """
    n = len(data)

    # Apply Hamming window
    window = np.hamming(n)
    windowed_data = data * window

    # Compute FFT
    fft_values = fft(windowed_data)
    frequencies = fftfreq(n, d=1.0)  # 1 sample per trading day

    # Only positive frequencies
    positive_idx = frequencies > 0
    frequencies_pos = frequencies[positive_idx]
    fft_values_pos = fft_values[positive_idx]

    # Calculate amplitude and phase
    amplitudes = np.abs(fft_values_pos)
    phases = np.angle(fft_values_pos)

    # Find top N dominant frequencies
    top_indices = np.argsort(amplitudes)[-n_dominant:][::-1]

    dominant_components = []
    for idx in top_indices:
        freq = frequencies_pos[idx]
        amp = amplitudes[idx]
        phase = phases[idx]
        period = 1.0 / freq if freq != 0 else np.inf

        dominant_components.append({
            'frequency': freq,
            'amplitude': amp,
            'phase': phase,
            'period_days': period,
            'fft_index': idx
        })

    return dominant_components, fft_values, frequencies


def reconstruct_signal(components, time_points):
    """
    Reconstruct signal from dominant frequency components

    Args:
        components: List of frequency components (freq, amp, phase)
        time_points: Array of time points to reconstruct at

    Returns:
        Reconstructed signal
    """
    signal = np.zeros(len(time_points))

    for comp in components:
        freq = comp['frequency']
        amp = comp['amplitude']
        phase = comp['phase']

        # Sinusoidal component: A * cos(2π * f * t + φ)
        # Note: We use the original amplitude from FFT which already accounts for windowing
        cycle = amp * np.cos(2 * np.pi * freq * time_points + phase)
        signal += cycle

    # Normalize by number of samples (FFT normalization)
    signal = signal / len(time_points) * 2

    return signal


def project_cycles_forward(components, historical_length, forecast_days):
    """
    Project cycles forward into the future

    Args:
        components: Dominant frequency components
        historical_length: Length of historical data
        forecast_days: Number of days to forecast ahead

    Returns:
        historical_time, forecast_time, historical_signal, forecast_signal
    """
    # Historical time points
    historical_time = np.arange(historical_length)

    # Future time points
    forecast_time = np.arange(historical_length, historical_length + forecast_days)

    # Reconstruct historical signal
    historical_signal = reconstruct_signal(components, historical_time)

    # Project forward
    forecast_signal = reconstruct_signal(components, forecast_time)

    return historical_time, forecast_time, historical_signal, forecast_signal


def find_turning_points(time_array, signal, order=5):
    """
    Find peaks (maxima) and troughs (minima) in the signal

    Args:
        time_array: Time points
        signal: Signal values
        order: How many points on each side to use for comparison

    Returns:
        peak_indices, trough_indices, peak_times, trough_times, peak_values, trough_values
    """
    # Find peaks (local maxima)
    peak_indices = argrelextrema(signal, np.greater, order=order)[0]

    # Find troughs (local minima)
    trough_indices = argrelextrema(signal, np.less, order=order)[0]

    peak_times = time_array[peak_indices]
    trough_times = time_array[trough_indices]

    peak_values = signal[peak_indices]
    trough_values = signal[trough_indices]

    return peak_indices, trough_indices, peak_times, trough_times, peak_values, trough_values


def project_to_price_space(detrended_signal, trend_model, time_points, historical_length):
    """
    Convert detrended signal back to price space by adding trend

    Args:
        detrended_signal: Signal in detrended space
        trend_model: LinearRegression model for trend
        time_points: Time indices
        historical_length: Where historical data ends

    Returns:
        Signal in price space
    """
    # Predict trend at these time points
    X = time_points.reshape(-1, 1)
    trend_at_points = trend_model.predict(X).flatten()

    # Add trend back
    price_signal = detrended_signal + trend_at_points

    return price_signal, trend_at_points


def create_forecast_visualization(dates, prices, detrended, trend,
                                  components, forecast_days=60):
    """
    Create comprehensive visualization with forecast and turning points
    """
    historical_length = len(prices)

    # Project cycles forward
    hist_time, fore_time, hist_signal, fore_signal = project_cycles_forward(
        components, historical_length, forecast_days
    )

    # Combine for analysis
    all_time = np.concatenate([hist_time, fore_time])
    all_signal = np.concatenate([hist_signal, fore_signal])

    # Find turning points in forecast period
    fore_peak_idx, fore_trough_idx, fore_peak_t, fore_trough_t, fore_peak_v, fore_trough_v = \
        find_turning_points(fore_time, fore_signal, order=3)

    # Find turning points in historical period
    hist_peak_idx, hist_trough_idx, hist_peak_t, hist_trough_t, hist_peak_v, hist_trough_v = \
        find_turning_points(hist_time, hist_signal, order=5)

    # Create trend model
    from sklearn.linear_model import LinearRegression
    X_hist = np.arange(historical_length).reshape(-1, 1)
    trend_model = LinearRegression()
    trend_model.fit(X_hist, prices.reshape(-1, 1))

    # Project to price space
    hist_price_signal, hist_trend = project_to_price_space(
        hist_signal, trend_model, hist_time, historical_length
    )
    fore_price_signal, fore_trend = project_to_price_space(
        fore_signal, trend_model, fore_time, historical_length
    )

    # Turning points in price space
    fore_peak_prices = fore_signal[fore_peak_idx] if len(fore_peak_idx) > 0 else np.array([])
    fore_trough_prices = fore_signal[fore_trough_idx] if len(fore_trough_idx) > 0 else np.array([])

    # Convert to actual prices
    if len(fore_peak_idx) > 0:
        fore_peak_actual = project_to_price_space(
            fore_peak_prices, trend_model,
            fore_time[fore_peak_idx], historical_length
        )[0]
    else:
        fore_peak_actual = np.array([])

    if len(fore_trough_idx) > 0:
        fore_trough_actual = project_to_price_space(
            fore_trough_prices, trend_model,
            fore_time[fore_trough_idx], historical_length
        )[0]
    else:
        fore_trough_actual = np.array([])

    # Create date projections
    last_date = dates[-1]
    forecast_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=1),
        periods=forecast_days,
        freq='D'
    )

    # Plotting
    fig = plt.figure(figsize=(20, 12))

    # 1. Full view: Historical + Forecast in Price Space
    ax1 = plt.subplot(3, 2, 1)
    ax1.plot(dates, prices, 'b-', linewidth=1.5, label='Actual Price', alpha=0.7)
    ax1.plot(dates, hist_price_signal, 'g-', linewidth=2,
             label='Reconstructed (from cycles)', alpha=0.8)
    ax1.plot(forecast_dates, fore_price_signal, 'r--', linewidth=2,
             label=f'{forecast_days}-day Forecast', alpha=0.8)

    # Mark forecast turning points
    if len(fore_peak_idx) > 0:
        peak_dates = forecast_dates[fore_peak_idx]
        ax1.plot(peak_dates, fore_peak_actual, 'rv', markersize=12,
                label='Forecast Peaks', zorder=5)

    if len(fore_trough_idx) > 0:
        trough_dates = forecast_dates[fore_trough_idx]
        ax1.plot(trough_dates, fore_trough_actual, 'g^', markersize=12,
                label='Forecast Troughs', zorder=5)

    ax1.set_title('NVDA Price: Historical + Cycle Forecast',
                  fontsize=14, fontweight='bold')
    ax1.set_ylabel('Price ($)')
    ax1.legend(loc='best')
    ax1.grid(True, alpha=0.3)
    ax1.axvline(x=dates[-1], color='black', linestyle='--', linewidth=2,
                label='Today', alpha=0.5)

    # 2. Detrended space - clearer cycle view
    ax2 = plt.subplot(3, 2, 2)
    ax2.plot(hist_time, detrended, 'gray', linewidth=1, label='Actual Detrended', alpha=0.5)
    ax2.plot(hist_time, hist_signal, 'g-', linewidth=2, label='Reconstructed', alpha=0.8)
    ax2.plot(fore_time, fore_signal, 'r--', linewidth=2, label='Forecast', alpha=0.8)

    # Mark turning points
    if len(fore_peak_idx) > 0:
        ax2.plot(fore_time[fore_peak_idx], fore_signal[fore_peak_idx], 'rv',
                markersize=12, label='Forecast Peaks', zorder=5)
    if len(fore_trough_idx) > 0:
        ax2.plot(fore_time[fore_trough_idx], fore_signal[fore_trough_idx], 'g^',
                markersize=12, label='Forecast Troughs', zorder=5)

    ax2.set_title('Detrended View: Cycles Only', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Trading Days')
    ax2.set_ylabel('Detrended Price')
    ax2.legend(loc='best')
    ax2.grid(True, alpha=0.3)
    ax2.axvline(x=historical_length, color='black', linestyle='--', linewidth=2)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # 3. Individual cycles
    ax3 = plt.subplot(3, 2, 3)
    colors = ['red', 'blue', 'green']

    for i, comp in enumerate(components):
        # Reconstruct this single cycle
        single_hist = reconstruct_signal([comp], hist_time)
        single_fore = reconstruct_signal([comp], fore_time)

        period = comp['period_days']
        label = f"Cycle {i+1}: {period:.0f} days"

        ax3.plot(hist_time, single_hist, color=colors[i], linewidth=1.5,
                alpha=0.5, label=label)
        ax3.plot(fore_time, single_fore, color=colors[i], linewidth=2,
                linestyle='--', alpha=0.8)

    ax3.set_title('Individual Dominant Cycles', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Trading Days')
    ax3.set_ylabel('Amplitude')
    ax3.legend(loc='best')
    ax3.grid(True, alpha=0.3)
    ax3.axvline(x=historical_length, color='black', linestyle='--', linewidth=2)
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # 4. Cycle phase diagram
    ax4 = plt.subplot(3, 2, 4)

    for i, comp in enumerate(components):
        period = comp['period_days']
        phase = comp['phase']
        freq = comp['frequency']

        # Show where we are in the cycle
        current_phase = (2 * np.pi * freq * historical_length + phase) % (2 * np.pi)
        phase_degrees = np.degrees(current_phase)

        # Cycle position (0 = trough, 90 = rising, 180 = peak, 270 = falling)
        cycle_time = np.linspace(0, period * 2, 1000)
        cycle_signal = np.cos(2 * np.pi * freq * cycle_time + phase)

        ax4.plot(cycle_time, cycle_signal, color=colors[i], linewidth=2,
                label=f"Cycle {i+1}: {period:.0f}d", alpha=0.7)

        # Mark current position
        current_t = historical_length % period
        current_val = np.cos(2 * np.pi * freq * current_t + phase)
        ax4.plot(current_t, current_val, 'o', color=colors[i],
                markersize=15, markeredgecolor='black', markeredgewidth=2)

    ax4.set_title('Cycle Phase Diagram (Current Position)',
                  fontsize=14, fontweight='bold')
    ax4.set_xlabel('Days into Cycle')
    ax4.set_ylabel('Cycle Amplitude')
    ax4.legend(loc='best')
    ax4.grid(True, alpha=0.3)
    ax4.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # 5. Forecast detail - next 60 days
    ax5 = plt.subplot(3, 2, 5)

    # Show last 30 days + forecast
    lookback = min(30, historical_length)
    recent_time = hist_time[-lookback:]
    recent_signal = hist_signal[-lookback:]
    recent_dates = dates[-lookback:]
    recent_prices = prices[-lookback:]

    ax5.plot(range(len(recent_time)), recent_prices, 'b-', linewidth=2,
            label='Recent Actual', alpha=0.7)
    ax5.plot(range(len(recent_time), len(recent_time) + forecast_days),
            fore_price_signal, 'r--', linewidth=2.5, label='Forecast', alpha=0.8)

    # Mark turning points with dates
    if len(fore_peak_idx) > 0:
        peak_positions = len(recent_time) + fore_peak_idx
        ax5.plot(peak_positions, fore_peak_actual, 'rv', markersize=15,
                label='Peaks', zorder=5, markeredgecolor='darkred', markeredgewidth=2)

        # Annotate with dates and prices
        for pos, price, date in zip(peak_positions, fore_peak_actual, forecast_dates[fore_peak_idx]):
            ax5.annotate(f'{date.strftime("%Y-%m-%d")}\n${price:.2f}',
                        xy=(pos, price), xytext=(10, 10),
                        textcoords='offset points', fontsize=9,
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))

    if len(fore_trough_idx) > 0:
        trough_positions = len(recent_time) + fore_trough_idx
        ax5.plot(trough_positions, fore_trough_actual, 'g^', markersize=15,
                label='Troughs', zorder=5, markeredgecolor='darkgreen', markeredgewidth=2)

        # Annotate with dates and prices
        for pos, price, date in zip(trough_positions, fore_trough_actual,
                                   forecast_dates[fore_trough_idx]):
            ax5.annotate(f'{date.strftime("%Y-%m-%d")}\n${price:.2f}',
                        xy=(pos, price), xytext=(10, -20),
                        textcoords='offset points', fontsize=9,
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgreen', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))

    ax5.axvline(x=len(recent_time), color='black', linestyle='--', linewidth=2)
    ax5.set_title(f'Forecast Detail: Next {forecast_days} Trading Days',
                  fontsize=14, fontweight='bold')
    ax5.set_xlabel('Days from Start of Window')
    ax5.set_ylabel('Price ($)')
    ax5.legend(loc='best')
    ax5.grid(True, alpha=0.3)

    # 6. Turning points table
    ax6 = plt.subplot(3, 2, 6)
    ax6.axis('off')

    # Create table data
    table_data = []
    table_data.append(['Type', 'Date', 'Days Ahead', 'Est. Price', 'Confidence'])
    table_data.append(['─' * 10, '─' * 12, '─' * 12, '─' * 12, '─' * 12])

    # Add peaks
    if len(fore_peak_idx) > 0:
        for idx, date, price in zip(fore_peak_idx, forecast_dates[fore_peak_idx],
                                     fore_peak_actual):
            days_ahead = idx + 1
            confidence = 'Medium' if days_ahead <= 30 else 'Low'
            table_data.append([
                '▲ PEAK',
                date.strftime('%Y-%m-%d'),
                str(days_ahead),
                f'${price:.2f}',
                confidence
            ])

    # Add troughs
    if len(fore_trough_idx) > 0:
        for idx, date, price in zip(fore_trough_idx, forecast_dates[fore_trough_idx],
                                     fore_trough_actual):
            days_ahead = idx + 1
            confidence = 'Medium' if days_ahead <= 30 else 'Low'
            table_data.append([
                '▼ TROUGH',
                date.strftime('%Y-%m-%d'),
                str(days_ahead),
                f'${price:.2f}',
                confidence
            ])

    if len(table_data) == 2:
        table_data.append(['No turning points found in forecast period', '', '', '', ''])

    # Display table
    table_text = '\n'.join(['  '.join(row) for row in table_data])
    ax6.text(0.1, 0.9, table_text, transform=ax6.transAxes,
            fontsize=11, verticalalignment='top', fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    ax6.set_title('Predicted Turning Points Summary',
                  fontsize=14, fontweight='bold', pad=20)

    plt.tight_layout()
    plt.savefig('/home/imagda/_invest2024/python/cycles/nvda_forecast_turning_points.png',
                dpi=300, bbox_inches='tight')
    print("\n✓ Forecast visualization saved to: nvda_forecast_turning_points.png")

    return {
        'forecast_signal': fore_price_signal,
        'forecast_dates': forecast_dates,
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
    """Main forecasting pipeline"""

    print("="*70)
    print("NVDA CYCLE FORECASTING - PREDICT NEXT TURNING POINTS")
    print("="*70)

    # Configuration
    n_dominant_cycles = 3
    forecast_days = 60  # Trading days ahead to forecast

    # Load data
    print("\n[1/5] Loading data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df = load_data(filepath)
    dates = df['Date'].values
    prices = df['Close'].values

    print(f"  ✓ Loaded {len(prices)} trading days")
    print(f"  ✓ Last date: {df['Date'].iloc[-1]}")
    print(f"  ✓ Last price: ${prices[-1]:.2f}")

    # Detrend
    print("\n[2/5] Detrending data...")
    detrended, trend, trend_model = detrend_data(prices)
    print(f"  ✓ Linear trend removed")

    # FFT Analysis
    print(f"\n[3/5] Performing FFT analysis (extracting {n_dominant_cycles} dominant cycles)...")
    components, fft_values, frequencies = perform_fft_analysis(detrended, n_dominant_cycles)

    print(f"\n  Dominant Cycles Identified:")
    for i, comp in enumerate(components, 1):
        print(f"  {i}. Period: {comp['period_days']:.1f} trading days "
              f"({comp['period_days']*7/5:.1f} calendar days)")
        print(f"     Frequency: {comp['frequency']:.6f} cycles/day")
        print(f"     Amplitude: {comp['amplitude']:.2f}")
        print(f"     Phase: {comp['phase']:.4f} radians ({np.degrees(comp['phase']):.1f}°)")

    # Forecast
    print(f"\n[4/5] Projecting cycles {forecast_days} trading days forward...")
    forecast_results = create_forecast_visualization(
        dates, prices, detrended, trend, components, forecast_days
    )

    # Summary
    print(f"\n[5/5] Generating turning points summary...")

    print("\n" + "="*70)
    print("FORECAST SUMMARY")
    print("="*70)

    peaks = forecast_results['peaks']
    troughs = forecast_results['troughs']

    print(f"\nForecast period: {forecast_days} trading days (~{forecast_days*7/5:.0f} calendar days)")
    print(f"Current price: ${prices[-1]:.2f}")
    print(f"Trend direction: {'Upward' if trend[-1] > trend[0] else 'Downward'}")

    print(f"\n📈 PREDICTED PEAKS: {len(peaks['indices'])}")
    if len(peaks['indices']) > 0:
        for i, (date, price, idx) in enumerate(zip(peaks['dates'], peaks['prices'],
                                                    peaks['indices']), 1):
            print(f"  Peak #{i}:")
            print(f"    Date: {date.strftime('%Y-%m-%d')} ({idx+1} trading days ahead)")
            print(f"    Estimated Price: ${price:.2f}")
            print(f"    Change from current: {(price - prices[-1]):.2f} "
                  f"({100*(price/prices[-1] - 1):.1f}%)")
    else:
        print("  No peaks detected in forecast period")

    print(f"\n📉 PREDICTED TROUGHS: {len(troughs['indices'])}")
    if len(troughs['indices']) > 0:
        for i, (date, price, idx) in enumerate(zip(troughs['dates'], troughs['prices'],
                                                    troughs['indices']), 1):
            print(f"  Trough #{i}:")
            print(f"    Date: {date.strftime('%Y-%m-%d')} ({idx+1} trading days ahead)")
            print(f"    Estimated Price: ${price:.2f}")
            print(f"    Change from current: {(price - prices[-1]):.2f} "
                  f"({100*(price/prices[-1] - 1):.1f}%)")
    else:
        print("  No troughs detected in forecast period")

    # Find next turning point
    print("\n" + "="*70)
    print("NEXT IMMEDIATE TURNING POINT")
    print("="*70)

    next_peak = None
    next_trough = None

    if len(peaks['indices']) > 0:
        next_peak = (peaks['dates'][0], peaks['prices'][0], peaks['indices'][0])

    if len(troughs['indices']) > 0:
        next_trough = (troughs['dates'][0], troughs['prices'][0], troughs['indices'][0])

    if next_peak and next_trough:
        if next_peak[2] < next_trough[2]:  # Peak comes first
            print(f"\n🎯 NEXT: PEAK on {next_peak[0].strftime('%Y-%m-%d')}")
            print(f"   Estimated Price: ${next_peak[1]:.2f}")
            print(f"   Days ahead: {next_peak[2] + 1}")
            print(f"   Action: Consider taking profits / reduce long positions")
        else:
            print(f"\n🎯 NEXT: TROUGH on {next_trough[0].strftime('%Y-%m-%d')}")
            print(f"   Estimated Price: ${next_trough[1]:.2f}")
            print(f"   Days ahead: {next_trough[2] + 1}")
            print(f"   Action: Consider buying opportunity / add to positions")
    elif next_peak:
        print(f"\n🎯 NEXT: PEAK on {next_peak[0].strftime('%Y-%m-%d')}")
        print(f"   Estimated Price: ${next_peak[1]:.2f}")
        print(f"   Days ahead: {next_peak[2] + 1}")
    elif next_trough:
        print(f"\n🎯 NEXT: TROUGH on {next_trough[0].strftime('%Y-%m-%d')}")
        print(f"   Estimated Price: ${next_trough[1]:.2f}")
        print(f"   Days ahead: {next_trough[2] + 1}")
    else:
        print("\n  No clear turning point detected in near-term forecast")

    print("\n" + "="*70)
    print("IMPORTANT DISCLAIMERS")
    print("="*70)
    print("""
  ⚠ Forecast Confidence:
    - Short-term (0-30 days): MEDIUM confidence
    - Medium-term (30-60 days): LOW confidence
    - Long-term (60+ days): VERY LOW confidence

  ⚠ Assumptions:
    - Cycles continue with same amplitude and phase
    - No major news events or regime changes
    - Market maintains current structural patterns

  ⚠ Limitations:
    - Real markets are non-stationary (cycles change)
    - Unexpected events can disrupt cycles
    - This is statistical projection, not prediction

  ⚠ Use this forecast as ONE INPUT among many:
    - Combine with technical analysis (RSI, MACD, etc.)
    - Consider fundamental factors
    - Monitor news and events
    - Practice proper risk management

  📊 Not financial advice. For educational purposes only.
    """)

    print("="*70)


if __name__ == "__main__":
    main()
