"""
NVDA Stock Cycle Analysis using Fourier Transform
Author: Claude Code
Description: Identifies the top 3 dominant market cycles in NVDA stock data using FFT analysis
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from scipy.fft import fft, ifft, fftfreq
from sklearn.linear_model import LinearRegression
import time


def load_data(filepath):
    """
    Load NVDA stock data from CSV file

    Args:
        filepath: Path to the CSV file

    Returns:
        DataFrame with parsed dates and closing prices
    """
    df = pd.read_csv(filepath)
    df['Date'] = pd.to_datetime(df['Date'], utc=True)
    df = df.sort_values('Date')
    return df


def detrend_data(prices):
    """
    Remove linear trend from price data using linear regression

    Args:
        prices: Array of closing prices

    Returns:
        Detrended prices, trend line
    """
    X = np.arange(len(prices)).reshape(-1, 1)
    y = prices.reshape(-1, 1)

    model = LinearRegression()
    model.fit(X, y)
    trend = model.predict(X).flatten()

    detrended = prices - trend

    return detrended, trend


def apply_hamming_window(data):
    """
    Apply Hamming window to reduce spectral leakage
    This is crucial for non-periodic financial data (weekends/holidays)

    Args:
        data: Array of detrended prices

    Returns:
        Windowed data
    """
    window = np.hamming(len(data))
    return data * window


def perform_fft_analysis(data, sampling_rate=1.0):
    """
    Perform Fast Fourier Transform and extract frequency components

    Args:
        data: Preprocessed price data
        sampling_rate: Samples per day (1.0 for daily data)

    Returns:
        frequencies, amplitudes, fft_values
    """
    n = len(data)

    # Compute FFT
    fft_values = fft(data)

    # Get frequencies
    frequencies = fftfreq(n, d=1/sampling_rate)

    # Compute amplitudes (magnitude)
    amplitudes = np.abs(fft_values)

    # Only consider positive frequencies
    positive_freq_idx = frequencies > 0
    frequencies = frequencies[positive_freq_idx]
    amplitudes = amplitudes[positive_freq_idx]
    fft_values = fft_values[positive_freq_idx]

    return frequencies, amplitudes, fft_values


def find_dominant_cycles(frequencies, amplitudes, n_cycles=3):
    """
    Identify the top N dominant cycles by amplitude

    Args:
        frequencies: Array of frequencies
        amplitudes: Array of amplitudes
        n_cycles: Number of top cycles to identify

    Returns:
        List of tuples (period_in_days, amplitude, frequency)
    """
    # Find indices of top N amplitudes
    top_indices = np.argsort(amplitudes)[-n_cycles:][::-1]

    dominant_cycles = []
    for idx in top_indices:
        freq = frequencies[idx]
        amp = amplitudes[idx]

        # Convert frequency to period (in trading days)
        if freq != 0:
            period = 1.0 / freq
        else:
            period = np.inf

        dominant_cycles.append({
            'period_days': period,
            'amplitude': amp,
            'frequency': freq,
            'index': idx
        })

    return dominant_cycles


def reconstruct_cycle(fft_values, frequencies, target_frequency, n_samples):
    """
    Reconstruct a single cycle component from FFT

    Args:
        fft_values: FFT coefficients
        frequencies: Frequency array
        target_frequency: The specific frequency to reconstruct
        n_samples: Number of samples in original signal

    Returns:
        Reconstructed time series for this cycle
    """
    # Create filtered FFT (only the target frequency)
    filtered_fft = np.zeros(n_samples, dtype=complex)

    # Find the closest frequency index
    freq_idx = np.argmin(np.abs(frequencies - target_frequency))

    # Set the positive and negative frequency components
    filtered_fft[freq_idx] = fft_values[freq_idx]
    filtered_fft[n_samples - freq_idx] = np.conj(fft_values[freq_idx])

    # Inverse FFT
    reconstructed = np.real(ifft(filtered_fft))

    return reconstructed


def plot_analysis(dates, original_prices, detrended, trend,
                  frequencies, amplitudes, dominant_cycles,
                  reconstructed_cycles):
    """
    Create comprehensive visualization of the analysis

    Args:
        dates: Date array
        original_prices: Original closing prices
        detrended: Detrended prices
        trend: Trend line
        frequencies: Frequency array
        amplitudes: Amplitude array
        dominant_cycles: List of dominant cycle information
        reconstructed_cycles: Dictionary of reconstructed cycle signals
    """
    fig = plt.figure(figsize=(16, 12))

    # 1. Original price with trend
    ax1 = plt.subplot(3, 2, 1)
    ax1.plot(dates, original_prices, label='Original Price', color='blue', alpha=0.7)
    ax1.plot(dates, trend, label='Trend', color='red', linestyle='--', linewidth=2)
    ax1.set_title('NVDA Stock Price with Trend', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Date')
    ax1.set_ylabel('Price ($)')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # 2. Detrended price
    ax2 = plt.subplot(3, 2, 2)
    ax2.plot(dates, detrended, label='Detrended Price', color='green')
    ax2.set_title('Detrended Price Series', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Date')
    ax2.set_ylabel('Detrended Price')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # 3. Frequency spectrum
    ax3 = plt.subplot(3, 2, 3)
    ax3.plot(frequencies, amplitudes, color='purple', linewidth=1)

    # Highlight dominant frequencies
    for i, cycle in enumerate(dominant_cycles):
        ax3.axvline(x=cycle['frequency'], color=f'C{i}',
                   linestyle='--', linewidth=2,
                   label=f"Cycle {i+1}: {cycle['period_days']:.1f} days")

    ax3.set_title('Frequency Spectrum (FFT)', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Frequency (cycles/day)')
    ax3.set_ylabel('Amplitude')
    ax3.legend()
    ax3.grid(True, alpha=0.3)

    # 4. Period spectrum (more intuitive for traders)
    ax4 = plt.subplot(3, 2, 4)
    # Convert to periods and filter valid range
    periods = np.zeros_like(frequencies)
    valid_idx = frequencies > 0
    periods[valid_idx] = 1.0 / frequencies[valid_idx]

    # Only plot reasonable periods (5 to 200 trading days)
    valid_range = (periods >= 5) & (periods <= 200)
    ax4.plot(periods[valid_range], amplitudes[valid_range], color='purple', linewidth=1)

    # Highlight dominant periods
    for i, cycle in enumerate(dominant_cycles):
        if 5 <= cycle['period_days'] <= 200:
            ax4.axvline(x=cycle['period_days'], color=f'C{i}',
                       linestyle='--', linewidth=2,
                       label=f"Cycle {i+1}: {cycle['period_days']:.1f} days")

    ax4.set_title('Period Spectrum (Trading Days)', fontsize=12, fontweight='bold')
    ax4.set_xlabel('Period (trading days)')
    ax4.set_ylabel('Amplitude')
    ax4.legend()
    ax4.grid(True, alpha=0.3)

    # 5. Reconstructed cycles overlay
    ax5 = plt.subplot(3, 2, 5)
    ax5.plot(dates, detrended, label='Detrended Price',
             color='gray', alpha=0.3, linewidth=1)

    colors = ['red', 'blue', 'green']
    for i, cycle in enumerate(dominant_cycles):
        cycle_signal = reconstructed_cycles[i]
        ax5.plot(dates, cycle_signal,
                label=f"Cycle {i+1}: {cycle['period_days']:.1f} days",
                color=colors[i], linewidth=2, alpha=0.7)

    ax5.set_title('Individual Dominant Cycles', fontsize=12, fontweight='bold')
    ax5.set_xlabel('Date')
    ax5.set_ylabel('Amplitude')
    ax5.legend()
    ax5.grid(True, alpha=0.3)
    ax5.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # 6. Combined reconstruction
    ax6 = plt.subplot(3, 2, 6)
    combined_cycles = sum(reconstructed_cycles.values())
    ax6.plot(dates, detrended, label='Detrended Price',
             color='blue', alpha=0.5, linewidth=1)
    ax6.plot(dates, combined_cycles, label='Combined Top 3 Cycles',
             color='red', linewidth=2)

    ax6.set_title('Detrended vs Combined Cycles', fontsize=12, fontweight='bold')
    ax6.set_xlabel('Date')
    ax6.set_ylabel('Price')
    ax6.legend()
    ax6.grid(True, alpha=0.3)
    ax6.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    plt.tight_layout()
    plt.savefig('/home/imagda/_invest2024/python/cycles/nvda_cycle_analysis.png',
                dpi=300, bbox_inches='tight')
    print("\nVisualization saved to: nvda_cycle_analysis.png")
    # plt.show()  # Commented out to avoid blocking in non-interactive mode


def main():
    """
    Main analysis pipeline
    """
    print("=" * 70)
    print("NVDA STOCK CYCLE ANALYSIS USING FOURIER TRANSFORM")
    print("=" * 70)

    # Start timing
    start_time = time.time()

    # 1. Load data
    print("\n[1/7] Loading data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df = load_data(filepath)
    dates = df['Date'].values
    prices = df['Close'].values

    print(f"  ✓ Loaded {len(prices)} trading days")
    print(f"  ✓ Date range: {df['Date'].min()} to {df['Date'].max()}")
    print(f"  ✓ Price range: ${prices.min():.2f} to ${prices.max():.2f}")

    # 2. Detrend data
    print("\n[2/7] Detrending data...")
    detrended, trend = detrend_data(prices)
    print(f"  ✓ Linear trend removed")
    print(f"  ✓ Detrended mean: {np.mean(detrended):.4f}")
    print(f"  ✓ Detrended std: {np.std(detrended):.4f}")

    # 3. Apply Hamming window
    print("\n[3/7] Applying Hamming window...")
    windowed_data = apply_hamming_window(detrended)
    print(f"  ✓ Hamming window applied to reduce spectral leakage")

    # 4. Perform FFT
    print("\n[4/7] Performing FFT analysis...")
    fft_start = time.time()
    frequencies, amplitudes, fft_values = perform_fft_analysis(windowed_data)
    fft_time = time.time() - fft_start
    print(f"  ✓ FFT computed in {fft_time*1000:.2f} milliseconds")
    print(f"  ✓ Frequency components: {len(frequencies)}")

    # 5. Find dominant cycles
    print("\n[5/7] Identifying top 3 dominant cycles...")
    dominant_cycles = find_dominant_cycles(frequencies, amplitudes, n_cycles=3)

    print("\n" + "=" * 70)
    print("TOP 3 DOMINANT CYCLES")
    print("=" * 70)

    for i, cycle in enumerate(dominant_cycles, 1):
        print(f"\nCycle #{i}:")
        print(f"  Period:     {cycle['period_days']:.1f} trading days ({cycle['period_days']*7/5:.1f} calendar days)")
        print(f"  Frequency:  {cycle['frequency']:.6f} cycles/day")
        print(f"  Amplitude:  {cycle['amplitude']:.2f}")
        print(f"  Strength:   {'█' * int(cycle['amplitude'] / max(amplitudes) * 50)}")

    # 6. Reconstruct individual cycles
    print("\n[6/7] Reconstructing cycle signals...")
    reconstructed_cycles = {}

    for i, cycle in enumerate(dominant_cycles):
        # Need to reconstruct using original FFT before windowing for proper phase
        fft_full = fft(detrended)
        freq_full = fftfreq(len(detrended), d=1.0)

        # Find closest frequency
        freq_idx = np.argmin(np.abs(freq_full - cycle['frequency']))

        # Create filtered FFT
        filtered = np.zeros_like(fft_full)
        filtered[freq_idx] = fft_full[freq_idx]
        if freq_idx > 0:
            filtered[-freq_idx] = fft_full[-freq_idx]

        # Reconstruct
        reconstructed = np.real(ifft(filtered))
        reconstructed_cycles[i] = reconstructed

        print(f"  ✓ Cycle {i+1} reconstructed")

    # 7. Visualize
    print("\n[7/7] Creating visualizations...")
    plot_analysis(dates, prices, detrended, trend,
                  frequencies, amplitudes, dominant_cycles,
                  reconstructed_cycles)

    # Total time
    total_time = time.time() - start_time

    print("\n" + "=" * 70)
    print("ANALYSIS COMPLETE")
    print("=" * 70)
    print(f"\nTotal execution time: {total_time:.3f} seconds")
    print(f"FFT computation time: {fft_time*1000:.2f} milliseconds")
    print(f"\nResults saved to: nvda_cycle_analysis.png")
    print("=" * 70)


if __name__ == "__main__":
    main()
