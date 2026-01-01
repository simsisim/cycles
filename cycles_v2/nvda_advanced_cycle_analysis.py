"""
NVDA Advanced Cycle Analysis - Comparison of Multiple Methods
Author: Claude Code
Description: Compares Wavelet Transform, EMD/HHT, and VMD for NVDA cycle detection
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
import time
import warnings
warnings.filterwarnings('ignore')

# Wavelet Transform
import pywt

# Empirical Mode Decomposition
from PyEMD import EMD, EEMD

# Variational Mode Decomposition
from vmdpy import VMD

# For comparison with original FFT
from scipy.fft import fft, fftfreq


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


# ============================================================================
# METHOD 1: WAVELET TRANSFORM ANALYSIS
# ============================================================================

def wavelet_analysis(data, dates, wavelet='morl', scales=None):
    """
    Perform Continuous Wavelet Transform (CWT) analysis

    Args:
        data: Detrended price data
        dates: Date array
        wavelet: Wavelet type ('morl' = Morlet, good for finance)
        scales: Array of scales to analyze

    Returns:
        coefficients, frequencies, power, dominant_periods
    """
    print("\n" + "="*70)
    print("METHOD 1: WAVELET TRANSFORM ANALYSIS")
    print("="*70)

    start_time = time.time()

    # Determine scales (correspond to periods)
    if scales is None:
        # Analyze periods from 5 to 200 trading days
        scales = np.arange(5, 200, 1)

    # Perform Continuous Wavelet Transform
    coefficients, frequencies = pywt.cwt(data, scales, wavelet)

    # Calculate power (squared magnitude)
    power = np.abs(coefficients) ** 2

    # Average power across time for each scale
    avg_power = np.mean(power, axis=1)

    # Find dominant scales (top 3)
    top_indices = np.argsort(avg_power)[-3:][::-1]

    # Convert scales to periods (approximate for Morlet wavelet)
    # For Morlet wavelet, period ≈ 1.03 * scale (empirical)
    if wavelet == 'morl':
        periods = scales * 1.03
    else:
        periods = scales

    dominant_periods = []
    for idx in top_indices:
        dominant_periods.append({
            'scale': scales[idx],
            'period_days': periods[idx],
            'avg_power': avg_power[idx],
            'index': idx
        })

    elapsed = time.time() - start_time

    print(f"\n  ✓ Wavelet analysis completed in {elapsed:.3f} seconds")
    print(f"  ✓ Wavelet type: {wavelet}")
    print(f"  ✓ Scales analyzed: {len(scales)}")

    print(f"\n  Top 3 Dominant Periods:")
    for i, period in enumerate(dominant_periods, 1):
        print(f"    {i}. {period['period_days']:.1f} trading days "
              f"(power: {period['avg_power']:.2e})")

    return coefficients, frequencies, power, scales, periods, dominant_periods


# ============================================================================
# METHOD 2: EMPIRICAL MODE DECOMPOSITION (EMD) + HILBERT-HUANG TRANSFORM
# ============================================================================

def emd_analysis(data, dates, n_imfs=8):
    """
    Perform EMD analysis to extract Intrinsic Mode Functions

    Args:
        data: Detrended price data
        dates: Date array
        n_imfs: Maximum number of IMFs to extract

    Returns:
        imfs, periods, dominant_imfs
    """
    print("\n" + "="*70)
    print("METHOD 2: EMPIRICAL MODE DECOMPOSITION (EMD)")
    print("="*70)

    start_time = time.time()

    # Create time array
    t = np.arange(len(data))

    # Perform EMD
    emd = EMD()
    emd.emd(data, max_imf=n_imfs)
    imfs, residue = emd.get_imfs_and_residue()

    # Calculate characteristic period for each IMF
    imf_info = []

    for i, imf in enumerate(imfs):
        # Count zero crossings to estimate period
        zero_crossings = np.where(np.diff(np.sign(imf)))[0]

        if len(zero_crossings) > 1:
            # Average distance between zero crossings * 2 = period
            avg_period = 2 * np.mean(np.diff(zero_crossings))
        else:
            avg_period = len(data)  # If no crossings, period = data length

        # Calculate energy (variance)
        energy = np.var(imf)

        imf_info.append({
            'imf_number': i + 1,
            'period_days': avg_period,
            'energy': energy,
            'signal': imf
        })

    # Sort by energy to find dominant modes
    imf_info_sorted = sorted(imf_info, key=lambda x: x['energy'], reverse=True)
    dominant_imfs = imf_info_sorted[:3]

    elapsed = time.time() - start_time

    print(f"\n  ✓ EMD completed in {elapsed:.3f} seconds")
    print(f"  ✓ Number of IMFs extracted: {len(imfs)}")
    print(f"  ✓ Residue represents trend component")

    print(f"\n  Top 3 Dominant IMFs (by energy):")
    for i, imf in enumerate(dominant_imfs, 1):
        print(f"    {i}. IMF#{imf['imf_number']}: {imf['period_days']:.1f} trading days "
              f"(energy: {imf['energy']:.2f})")

    return imfs, residue, imf_info, dominant_imfs


# ============================================================================
# METHOD 3: VARIATIONAL MODE DECOMPOSITION (VMD)
# ============================================================================

def vmd_analysis(data, dates, n_modes=5):
    """
    Perform VMD analysis to extract modes

    Args:
        data: Detrended price data
        dates: Date array
        n_modes: Number of modes to extract

    Returns:
        modes, mode_info, dominant_modes
    """
    print("\n" + "="*70)
    print("METHOD 3: VARIATIONAL MODE DECOMPOSITION (VMD)")
    print("="*70)

    start_time = time.time()

    # VMD parameters
    alpha = 2000       # Moderate bandwidth constraint
    tau = 0.           # Noise-tolerance (no strict fidelity enforcement)
    K = n_modes        # Number of modes
    DC = 0             # No DC part imposed
    init = 1           # Initialize omegas uniformly
    tol = 1e-7

    # Run VMD
    u, u_hat, omega = VMD(data, alpha, tau, K, DC, init, tol)

    # Analyze each mode
    mode_info = []

    for i in range(K):
        mode = u[i, :]

        # Estimate period from zero crossings
        zero_crossings = np.where(np.diff(np.sign(mode)))[0]

        if len(zero_crossings) > 1:
            avg_period = 2 * np.mean(np.diff(zero_crossings))
        else:
            avg_period = len(data)

        # Calculate energy
        energy = np.var(mode)

        # Get characteristic frequency
        mode_freq = omega[i]

        mode_info.append({
            'mode_number': i + 1,
            'period_days': avg_period,
            'energy': energy,
            'frequency': mode_freq,
            'signal': mode
        })

    # Sort by energy
    mode_info_sorted = sorted(mode_info, key=lambda x: x['energy'], reverse=True)
    dominant_modes = mode_info_sorted[:3]

    elapsed = time.time() - start_time

    print(f"\n  ✓ VMD completed in {elapsed:.3f} seconds")
    print(f"  ✓ Number of modes extracted: {K}")

    print(f"\n  Top 3 Dominant Modes (by energy):")
    for i, mode in enumerate(dominant_modes, 1):
        print(f"    {i}. Mode#{mode['mode_number']}: {mode['period_days']:.1f} trading days "
              f"(energy: {mode['energy']:.2f})")

    return u, mode_info, dominant_modes


# ============================================================================
# METHOD 4: FFT (FOR COMPARISON)
# ============================================================================

def fft_analysis_quick(data, dates):
    """Quick FFT analysis for comparison"""
    print("\n" + "="*70)
    print("METHOD 4: FFT (BASELINE FOR COMPARISON)")
    print("="*70)

    start_time = time.time()

    # Apply Hamming window
    window = np.hamming(len(data))
    windowed_data = data * window

    # Compute FFT
    fft_values = fft(windowed_data)
    frequencies = fftfreq(len(data), d=1.0)
    amplitudes = np.abs(fft_values)

    # Only positive frequencies
    positive_freq_idx = frequencies > 0
    frequencies = frequencies[positive_freq_idx]
    amplitudes = amplitudes[positive_freq_idx]

    # Find top 3
    top_indices = np.argsort(amplitudes)[-3:][::-1]

    dominant_cycles = []
    for idx in top_indices:
        freq = frequencies[idx]
        amp = amplitudes[idx]
        period = 1.0 / freq if freq != 0 else np.inf

        dominant_cycles.append({
            'period_days': period,
            'amplitude': amp,
            'frequency': freq
        })

    elapsed = time.time() - start_time

    print(f"\n  ✓ FFT completed in {elapsed:.3f} seconds")
    print(f"\n  Top 3 Dominant Periods:")
    for i, cycle in enumerate(dominant_cycles, 1):
        print(f"    {i}. {cycle['period_days']:.1f} trading days "
              f"(amplitude: {cycle['amplitude']:.2f})")

    return frequencies, amplitudes, dominant_cycles


# ============================================================================
# VISUALIZATION
# ============================================================================

def create_comprehensive_visualization(dates, prices, detrended,
                                      wavelet_results, emd_results,
                                      vmd_results, fft_results):
    """Create comprehensive comparison visualization"""

    # Unpack results
    (wt_coeffs, wt_freqs, wt_power, wt_scales, wt_periods, wt_dominant) = wavelet_results
    (emd_imfs, emd_residue, emd_info, emd_dominant) = emd_results
    (vmd_modes, vmd_info, vmd_dominant) = vmd_results
    (fft_freqs, fft_amps, fft_dominant) = fft_results

    fig = plt.figure(figsize=(20, 14))

    # 1. Original Price Series
    ax1 = plt.subplot(4, 3, 1)
    ax1.plot(dates, prices, color='blue', linewidth=1.5)
    ax1.set_title('Original NVDA Price', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Price ($)')
    ax1.grid(True, alpha=0.3)

    # 2. Detrended Price
    ax2 = plt.subplot(4, 3, 2)
    ax2.plot(dates, detrended, color='green', linewidth=1)
    ax2.set_title('Detrended Price (Used for Analysis)', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Detrended Price')
    ax2.grid(True, alpha=0.3)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # 3. Method Comparison Bar Chart
    ax3 = plt.subplot(4, 3, 3)
    methods = ['Wavelet', 'EMD', 'VMD', 'FFT']
    periods_1 = [wt_dominant[0]['period_days'],
                 emd_dominant[0]['period_days'],
                 vmd_dominant[0]['period_days'],
                 fft_dominant[0]['period_days']]

    colors_bar = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A']
    bars = ax3.bar(methods, periods_1, color=colors_bar, alpha=0.7)
    ax3.set_title('Dominant Cycle Period Comparison', fontsize=12, fontweight='bold')
    ax3.set_ylabel('Period (trading days)')
    ax3.grid(True, alpha=0.3, axis='y')

    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.0f}',
                ha='center', va='bottom', fontweight='bold')

    # 4. Wavelet Scalogram (Time-Frequency)
    ax4 = plt.subplot(4, 3, 4)
    extent = [0, len(dates), wt_periods[0], wt_periods[-1]]
    im = ax4.imshow(wt_power, extent=extent, cmap='jet', aspect='auto',
                    vmax=np.percentile(wt_power, 95), origin='lower')
    ax4.set_title('Wavelet Scalogram (Time-Frequency)', fontsize=12, fontweight='bold')
    ax4.set_ylabel('Period (trading days)')
    ax4.set_xlabel('Time Index')
    plt.colorbar(im, ax=ax4, label='Power')

    # 5. Wavelet - Top 3 Cycles
    ax5 = plt.subplot(4, 3, 5)
    ax5.plot(dates, detrended, color='gray', alpha=0.3, linewidth=1, label='Detrended')

    # Highlight dominant periods
    for i in range(min(3, len(wt_dominant))):
        scale_idx = wt_dominant[i]['index']
        cycle_signal = wt_coeffs[scale_idx, :].real
        # Normalize for visualization
        cycle_signal = cycle_signal / np.max(np.abs(cycle_signal)) * np.std(detrended)
        ax5.plot(dates, cycle_signal, label=f"{wt_dominant[i]['period_days']:.0f}d",
                linewidth=2, alpha=0.7)

    ax5.set_title('Wavelet: Top 3 Extracted Cycles', fontsize=12, fontweight='bold')
    ax5.set_ylabel('Amplitude')
    ax5.legend(loc='upper left', fontsize=8)
    ax5.grid(True, alpha=0.3)

    # 6. Wavelet Power Spectrum
    ax6 = plt.subplot(4, 3, 6)
    avg_power = np.mean(wt_power, axis=1)
    ax6.plot(wt_periods, avg_power, color='red', linewidth=2)
    for dom in wt_dominant:
        ax6.axvline(x=dom['period_days'], color='red', linestyle='--', alpha=0.5)
    ax6.set_title('Wavelet: Average Power Spectrum', fontsize=12, fontweight='bold')
    ax6.set_xlabel('Period (trading days)')
    ax6.set_ylabel('Average Power')
    ax6.set_xlim(5, 200)
    ax6.grid(True, alpha=0.3)

    # 7. EMD - All IMFs
    ax7 = plt.subplot(4, 3, 7)
    for i, imf_data in enumerate(emd_info[:5]):  # Show first 5 IMFs
        offset = i * 4 * np.std(detrended)
        ax7.plot(dates, imf_data['signal'] + offset, linewidth=1,
                label=f"IMF{imf_data['imf_number']} ({imf_data['period_days']:.0f}d)",
                alpha=0.8)
    ax7.set_title('EMD: Intrinsic Mode Functions (IMFs)', fontsize=12, fontweight='bold')
    ax7.set_ylabel('Amplitude (offset)')
    ax7.legend(loc='upper left', fontsize=7)
    ax7.grid(True, alpha=0.3)

    # 8. EMD - Top 3 Dominant
    ax8 = plt.subplot(4, 3, 8)
    ax8.plot(dates, detrended, color='gray', alpha=0.3, linewidth=1, label='Detrended')

    colors = ['red', 'blue', 'green']
    for i, imf_data in enumerate(emd_dominant):
        ax8.plot(dates, imf_data['signal'],
                label=f"IMF{imf_data['imf_number']} ({imf_data['period_days']:.0f}d)",
                color=colors[i], linewidth=2, alpha=0.7)

    ax8.set_title('EMD: Top 3 Dominant IMFs', fontsize=12, fontweight='bold')
    ax8.set_ylabel('Amplitude')
    ax8.legend(loc='upper left', fontsize=8)
    ax8.grid(True, alpha=0.3)

    # 9. EMD Energy Distribution
    ax9 = plt.subplot(4, 3, 9)
    imf_nums = [info['imf_number'] for info in emd_info]
    energies = [info['energy'] for info in emd_info]
    ax9.bar(imf_nums, energies, color='teal', alpha=0.7)
    ax9.set_title('EMD: Energy Distribution', fontsize=12, fontweight='bold')
    ax9.set_xlabel('IMF Number')
    ax9.set_ylabel('Energy (Variance)')
    ax9.grid(True, alpha=0.3, axis='y')

    # 10. VMD - All Modes
    ax10 = plt.subplot(4, 3, 10)
    for i, mode_data in enumerate(vmd_info):
        offset = i * 4 * np.std(detrended)
        mode_signal = mode_data['signal']
        # Handle length mismatch
        dates_plot = dates[:len(mode_signal)]
        ax10.plot(dates_plot, mode_signal + offset, linewidth=1,
                 label=f"Mode{mode_data['mode_number']} ({mode_data['period_days']:.0f}d)",
                 alpha=0.8)
    ax10.set_title('VMD: Variational Modes', fontsize=12, fontweight='bold')
    ax10.set_ylabel('Amplitude (offset)')
    ax10.legend(loc='upper left', fontsize=7)
    ax10.grid(True, alpha=0.3)

    # 11. VMD - Top 3 Dominant
    ax11 = plt.subplot(4, 3, 11)
    ax11.plot(dates, detrended, color='gray', alpha=0.3, linewidth=1, label='Detrended')

    for i, mode_data in enumerate(vmd_dominant):
        mode_signal = mode_data['signal']
        dates_plot = dates[:len(mode_signal)]
        ax11.plot(dates_plot, mode_signal,
                 label=f"Mode{mode_data['mode_number']} ({mode_data['period_days']:.0f}d)",
                 color=colors[i], linewidth=2, alpha=0.7)

    ax11.set_title('VMD: Top 3 Dominant Modes', fontsize=12, fontweight='bold')
    ax11.set_ylabel('Amplitude')
    ax11.legend(loc='upper left', fontsize=8)
    ax11.grid(True, alpha=0.3)

    # 12. FFT Spectrum (for comparison)
    ax12 = plt.subplot(4, 3, 12)
    periods_fft = 1.0 / fft_freqs
    valid_range = (periods_fft >= 5) & (periods_fft <= 200)
    ax12.plot(periods_fft[valid_range], fft_amps[valid_range],
             color='orange', linewidth=2)
    for dom in fft_dominant:
        if 5 <= dom['period_days'] <= 200:
            ax12.axvline(x=dom['period_days'], color='orange', linestyle='--', alpha=0.5)
    ax12.set_title('FFT: Period Spectrum (Baseline)', fontsize=12, fontweight='bold')
    ax12.set_xlabel('Period (trading days)')
    ax12.set_ylabel('Amplitude')
    ax12.set_xlim(5, 200)
    ax12.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('/home/imagda/_invest2024/python/cycles/nvda_advanced_comparison.png',
                dpi=300, bbox_inches='tight')
    print("\n✓ Comprehensive visualization saved to: nvda_advanced_comparison.png")


# ============================================================================
# COMPARISON & SUMMARY
# ============================================================================

def generate_comparison_summary(wavelet_results, emd_results, vmd_results, fft_results):
    """Generate text summary comparing all methods"""

    print("\n" + "="*70)
    print("COMPARISON SUMMARY - ALL METHODS")
    print("="*70)

    wt_dominant = wavelet_results[5]
    emd_dominant = emd_results[3]
    vmd_dominant = vmd_results[2]
    fft_dominant = fft_results[2]

    print("\n┌─────────────────────────────────────────────────────────────────────┐")
    print("│ TOP DOMINANT CYCLE FROM EACH METHOD                                │")
    print("├─────────────────────────────────────────────────────────────────────┤")

    print(f"│ Wavelet Transform:  {wt_dominant[0]['period_days']:6.1f} trading days " +
          f"({wt_dominant[0]['period_days']*7/5:6.1f} calendar days) │")

    print(f"│ EMD/HHT:           {emd_dominant[0]['period_days']:6.1f} trading days " +
          f"({emd_dominant[0]['period_days']*7/5:6.1f} calendar days) │")

    print(f"│ VMD:               {vmd_dominant[0]['period_days']:6.1f} trading days " +
          f"({vmd_dominant[0]['period_days']*7/5:6.1f} calendar days) │")

    print(f"│ FFT (baseline):    {fft_dominant[0]['period_days']:6.1f} trading days " +
          f"({fft_dominant[0]['period_days']*7/5:6.1f} calendar days) │")

    print("└─────────────────────────────────────────────────────────────────────┘")

    # Consensus analysis
    all_periods = [
        wt_dominant[0]['period_days'],
        emd_dominant[0]['period_days'],
        vmd_dominant[0]['period_days'],
        fft_dominant[0]['period_days']
    ]

    mean_period = np.mean(all_periods)
    std_period = np.std(all_periods)

    print(f"\n  Consensus Period: {mean_period:.1f} ± {std_period:.1f} trading days")
    print(f"  Consensus Period: {mean_period*7/5:.1f} ± {std_period*7/5:.1f} calendar days")

    if std_period / mean_period < 0.2:
        print("  ✓ HIGH AGREEMENT - All methods agree on dominant cycle")
    elif std_period / mean_period < 0.5:
        print("  ⚠ MODERATE AGREEMENT - Some variation between methods")
    else:
        print("  ✗ LOW AGREEMENT - Methods disagree significantly")

    print("\n" + "="*70)
    print("METHOD CHARACTERISTICS")
    print("="*70)

    print("\n  Wavelet Transform:")
    print("    ✓ Time-frequency localization (shows WHEN cycles occur)")
    print("    ✓ Good for detecting regime changes")
    print("    ✓ Scalogram shows cycle strength over time")

    print("\n  EMD/HHT:")
    print("    ✓ Fully adaptive, data-driven decomposition")
    print("    ✓ No mathematical assumptions")
    print("    ✓ Best for nonlinear, non-stationary data")

    print("\n  VMD:")
    print("    ✓ Robust to noise")
    print("    ✓ Clean mode separation")
    print("    ✓ Good for trading signals")

    print("\n  FFT (baseline):")
    print("    ⚠ Assumes stationary data")
    print("    ⚠ No time localization")
    print("    ⚠ May show artifacts from data length")


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Main analysis pipeline"""

    print("="*70)
    print("NVDA ADVANCED CYCLE ANALYSIS")
    print("Comparing: Wavelet, EMD/HHT, VMD, and FFT")
    print("="*70)

    total_start = time.time()

    # Load data
    print("\n[1/6] Loading data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df = load_data(filepath)
    dates = df['Date'].values
    prices = df['Close'].values

    print(f"  ✓ Loaded {len(prices)} trading days")
    print(f"  ✓ Date range: {df['Date'].min()} to {df['Date'].max()}")
    print(f"  ✓ Price range: ${prices.min():.2f} to ${prices.max():.2f}")

    # Detrend
    print("\n[2/6] Preprocessing data...")
    detrended, trend = detrend_data(prices)
    print(f"  ✓ Linear trend removed")

    # Run all analyses
    print("\n[3/6] Running all cycle analysis methods...")

    wavelet_results = wavelet_analysis(detrended, dates)
    emd_results = emd_analysis(detrended, dates)
    vmd_results = vmd_analysis(detrended, dates)
    fft_results = fft_analysis_quick(detrended, dates)

    # Generate comparison
    print("\n[4/6] Generating comparison summary...")
    generate_comparison_summary(wavelet_results, emd_results, vmd_results, fft_results)

    # Visualize
    print("\n[5/6] Creating comprehensive visualizations...")
    create_comprehensive_visualization(dates, prices, detrended,
                                      wavelet_results, emd_results,
                                      vmd_results, fft_results)

    # Summary
    print("\n[6/6] Analysis complete!")

    total_time = time.time() - total_start

    print("\n" + "="*70)
    print("EXECUTION SUMMARY")
    print("="*70)
    print(f"\n  Total execution time: {total_time:.2f} seconds")
    print(f"  Data points analyzed: {len(prices)}")
    print(f"  Methods compared: 4 (Wavelet, EMD, VMD, FFT)")
    print(f"\n  Output saved to: nvda_advanced_comparison.png")
    print("\n" + "="*70)


if __name__ == "__main__":
    main()
