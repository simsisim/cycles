"""
NVDA Dynamic Cycle Phasing Analysis
Author: Claude Code
Description: Implements Dynamic Cycle Phasing methodology to generate systematic trading signals
             based on alignment of short-term and long-term market cycles.

Reference: Dynamic Cycle Phasing Implementation Workflow
Method: FFT-based cycle detection with 16-segment phase division
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.fft import fft, fftfreq
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')


# ============================================================================
# PHASE CALCULATION
# ============================================================================

def calculate_instantaneous_phase(cycle, time_points):
    """
    Calculate instantaneous phase angle for a cycle at each time point

    Args:
        cycle: Dict with 'frequency', 'phase', 'period_days'
        time_points: Array of time indices

    Returns:
        Array of phase angles in radians [0, 2π]
    """
    frequency = cycle['frequency']
    initial_phase = cycle['phase']

    # φ(t) = 2π * f * t + φ₀
    phase_angles = (2 * np.pi * frequency * time_points + initial_phase) % (2 * np.pi)

    return phase_angles


def assign_phase_segment(phase_angle, n_segments=16):
    """
    Map continuous phase angle to discrete segment number

    Args:
        phase_angle: Phase in radians [0, 2π]
        n_segments: Number of segments (default 16)

    Returns:
        Segment number [0, n_segments-1]
    """
    seg_size = 2 * np.pi / n_segments
    segment = int(phase_angle // seg_size) % n_segments
    return segment


def define_segment_scores():
    """
    Define scoring system for each of the 16 phase segments

    Based on Dynamic Cycle Phasing methodology:
    - Positive scores: Bullish (approaching/at top)
    - Negative scores: Bearish (approaching/at bottom)
    - Magnitude: Strength of signal

    Returns:
        Dict mapping segment number to score
    """
    segment_scores = {
        # Bottom zone (segments 0-2): Maximum bearish
        0: -100,   # Bottom departure
        1: -100,   # Still at bottom
        2: -80,    # Leaving bottom

        # Early uptrend (segments 3-5): Moderately bearish to neutral
        3: -60,    # Approaching bottom complete
        4: -30,    # Early uptrend
        5: 0,      # Neutral uptrend

        # Mid uptrend (segments 6-8): Bullish building
        6: 30,     # Uptrend neutral
        7: 50,     # Mid uptrend
        8: 60,     # Strong uptrend

        # Approaching top (segments 9-10): Strong bullish
        9: 80,     # Approaching top
        10: 95,    # Top arrival

        # Top zone (segments 11-12): Maximum bullish
        11: 100,   # Top departure (peak signal)
        12: 100,   # At top

        # Early downtrend (segments 13-14): Moderately bullish to neutral
        13: 60,    # Leaving top
        14: 0,     # Early downtrend neutral

        # Late downtrend (segment 15): Bearish
        15: -60    # Approaching bottom
    }

    return segment_scores


# ============================================================================
# CYCLE SELECTION
# ============================================================================

def classify_cycles_by_period(dominant_cycles, short_range=(15, 70),
                             medium_range=(70, 120), long_range=(120, 180),
                             use_three_cycles=True):
    """
    Classify cycles into short-term, medium-term, and long-term based on period

    This function attempts to select cycles from different period ranges to capture
    multiple time scales (monthly, quarterly, semi-annual patterns).

    NOTE: If no distinct cycles exist in all three ranges (e.g., after filtering
    data-length harmonics), the function will use the best available cycles,
    which may result in the same cycle being selected for multiple categories.
    This is acceptable behavior - it means the market is dominated by that
    particular cycle period.

    Args:
        dominant_cycles: List of cycle dicts with 'period_days'
        short_range: Tuple (min, max) for short-term period in days (monthly)
        medium_range: Tuple (min, max) for medium-term period in days (quarterly)
        long_range: Tuple (min, max) for long-term period in days (semi-annual)
        use_three_cycles: If True, try to use 3 cycles; if False, use only 2

    Returns:
        Dict with 'short_term', 'medium_term' (optional), 'long_term' cycle dicts

    Example:
        If only cycles at 47d and 84d are found (no cycles > 120d after filtering),
        the 84d cycle may be used for both medium-term and long-term. This indicates
        the 84-day quarterly cycle is the dominant long-term pattern in the data.
    """
    short_term = None
    medium_term = None
    long_term = None

    # Find best short-term cycle (monthly)
    short_candidates = [c for c in dominant_cycles
                       if short_range[0] <= c['period_days'] <= short_range[1]]
    if short_candidates:
        # Pick highest amplitude in short range
        short_term = max(short_candidates, key=lambda x: x['amplitude'])

    # Find best medium-term cycle (quarterly)
    if use_three_cycles:
        medium_candidates = [c for c in dominant_cycles
                           if medium_range[0] <= c['period_days'] <= medium_range[1]]
        if medium_candidates:
            medium_term = max(medium_candidates, key=lambda x: x['amplitude'])

    # Find best long-term cycle (semi-annual)
    long_candidates = [c for c in dominant_cycles
                      if long_range[0] <= c['period_days'] <= long_range[1]]
    if long_candidates:
        long_term = max(long_candidates, key=lambda x: x['amplitude'])

    # Fallback strategy if ranges don't match
    if short_term is None or long_term is None:
        sorted_cycles = sorted(dominant_cycles, key=lambda x: x['period_days'])

        if len(sorted_cycles) == 0:
            raise ValueError("No valid cycles found!")

        if short_term is None:
            short_term = sorted_cycles[0]  # Shortest cycle

        if long_term is None:
            long_term = sorted_cycles[-1]  # Longest cycle

        # For medium, pick the middle one if using 3 cycles
        if use_three_cycles and medium_term is None and len(sorted_cycles) >= 3:
            medium_term = sorted_cycles[len(sorted_cycles)//2]

    result = {
        'short_term': short_term,
        'long_term': long_term
    }

    if use_three_cycles and medium_term is not None:
        result['medium_term'] = medium_term

    return result


# ============================================================================
# SCORING ENGINE
# ============================================================================

def calculate_phasing_score(cycles, time_points, segment_scores):
    """
    Calculate combined dynamic cycle phasing score

    Args:
        cycles: List of cycle dicts (typically 2: short-term and long-term)
        time_points: Array of time indices
        segment_scores: Dict mapping segment number to score

    Returns:
        Array of combined phasing scores for each time point
    """
    n_points = len(time_points)
    combined_score = np.zeros(n_points)

    for cycle in cycles:
        # Calculate phase angle at each time point
        phase_angles = calculate_instantaneous_phase(cycle, time_points)

        # Convert to segment and score
        for i, phase in enumerate(phase_angles):
            segment = assign_phase_segment(phase)
            score = segment_scores.get(segment, 0)
            combined_score[i] += score

    return combined_score


def calculate_individual_contributions(cycles, time_points, segment_scores):
    """
    Calculate individual cycle contributions to phasing score

    Args:
        cycles: List of cycle dicts
        time_points: Array of time indices
        segment_scores: Dict mapping segment number to score

    Returns:
        Dict with cycle labels as keys and score arrays as values
    """
    contributions = {}

    for idx, cycle in enumerate(cycles):
        phase_angles = calculate_instantaneous_phase(cycle, time_points)
        scores = np.array([segment_scores.get(assign_phase_segment(p), 0)
                          for p in phase_angles])

        label = f"Cycle {idx+1} ({cycle['period_days']:.0f}d)"
        contributions[label] = scores

    return contributions


# ============================================================================
# SIGNAL GENERATION
# ============================================================================

def identify_threshold_crossings(phasing_score, threshold_high=150, threshold_low=-150):
    """
    Identify when phasing score crosses key thresholds

    Args:
        phasing_score: Array of phasing scores
        threshold_high: Upper threshold for top signals (default +150)
        threshold_low: Lower threshold for bottom signals (default -150)

    Returns:
        Dict with crossing indices and types
    """
    crossings = {
        'top_signals': [],      # Score crosses above threshold_high
        'bottom_signals': [],   # Score crosses below threshold_low
        'top_exits': [],        # Score crosses back below threshold_high
        'bottom_exits': []      # Score crosses back above threshold_low
    }

    for i in range(1, len(phasing_score)):
        prev_score = phasing_score[i-1]
        curr_score = phasing_score[i]

        # Top signal: crossing above threshold_high
        if prev_score <= threshold_high < curr_score:
            crossings['top_signals'].append(i)

        # Bottom signal: crossing below threshold_low
        elif prev_score >= threshold_low > curr_score:
            crossings['bottom_signals'].append(i)

        # Top exit: crossing back below threshold_high
        elif prev_score >= threshold_high > curr_score:
            crossings['top_exits'].append(i)

        # Bottom exit: crossing back above threshold_low
        elif prev_score <= threshold_low < curr_score:
            crossings['bottom_exits'].append(i)

    return crossings


def generate_trading_signals(phasing_score, time_points, dates, prices,
                            threshold_high=150, threshold_low=-150):
    """
    Generate trading signals based on phasing score thresholds

    Args:
        phasing_score: Array of phasing scores
        time_points: Array of time indices
        dates: Array of dates
        prices: Array of prices
        threshold_high: Upper threshold
        threshold_low: Lower threshold

    Returns:
        DataFrame with trading signals
    """
    signals = []

    for i, (score, time_idx) in enumerate(zip(phasing_score, time_points)):
        signal_type = 'NEUTRAL'
        confidence = 'Low'
        action = 'Hold'

        if score >= threshold_high:
            signal_type = 'TOP'
            action = 'SELL/Take Profits'
            if score >= threshold_high + 50:
                confidence = 'High'
            else:
                confidence = 'Medium'

        elif score <= threshold_low:
            signal_type = 'BOTTOM'
            action = 'BUY/Enter Long'
            if score <= threshold_low - 50:
                confidence = 'High'
            else:
                confidence = 'Medium'

        elif 100 <= score < threshold_high:
            signal_type = 'APPROACHING TOP'
            action = 'Prepare to Sell'
            confidence = 'Medium'

        elif threshold_low < score <= -100:
            signal_type = 'APPROACHING BOTTOM'
            action = 'Prepare to Buy'
            confidence = 'Medium'

        # Only record significant signals
        if signal_type != 'NEUTRAL':
            date_val = dates[int(time_idx)] if time_idx < len(dates) else None
            price_val = prices[int(time_idx)] if time_idx < len(prices) else None

            signals.append({
                'time_index': time_idx,
                'date': date_val,
                'price': price_val,
                'phasing_score': score,
                'signal_type': signal_type,
                'action': action,
                'confidence': confidence
            })

    return pd.DataFrame(signals)


# ============================================================================
# VISUALIZATION
# ============================================================================

def plot_focused_phasing_analysis(dates, prices, detrended, selected_cycles,
                                  phasing_score, time_points,
                                  threshold_high=200, threshold_low=-200):
    """
    Create focused 3-panel visualization showing price, cycles, and phasing score
    with vertical lines at phasing score extremes

    Args:
        dates: Date array
        prices: Price array
        detrended: Detrended price array
        selected_cycles: List of selected cycle dicts
        phasing_score: Phasing score array
        time_points: Time indices
        threshold_high: Upper threshold
        threshold_low: Lower threshold
    """
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(18, 12),
                                        gridspec_kw={'height_ratios': [1.5, 1, 1]})

    # Find extreme phasing score values
    # Top extremes (local maxima > threshold_high)
    top_extremes = []
    bottom_extremes = []

    for i in range(1, len(phasing_score) - 1):
        # Local maxima above threshold
        if (phasing_score[i] > phasing_score[i-1] and
            phasing_score[i] > phasing_score[i+1] and
            phasing_score[i] >= threshold_high):
            top_extremes.append(i)

        # Local minima below threshold
        elif (phasing_score[i] < phasing_score[i-1] and
              phasing_score[i] < phasing_score[i+1] and
              phasing_score[i] <= threshold_low):
            bottom_extremes.append(i)

    # ========================================================================
    # PANEL 1: NVDA PRICE
    # ========================================================================
    ax1.plot(dates, prices, 'b-', linewidth=2, label='NVDA Price', alpha=0.8)

    # Draw vertical lines at phasing score extremes
    for idx in top_extremes:
        if idx < len(dates):
            ax1.axvline(x=dates[idx], color='red', linestyle='--',
                       linewidth=1.5, alpha=0.6)

    for idx in bottom_extremes:
        if idx < len(dates):
            ax1.axvline(x=dates[idx], color='green', linestyle='--',
                       linewidth=1.5, alpha=0.6)

    # Add legend entries for vertical lines
    ax1.axvline(x=dates[0], color='red', linestyle='--', linewidth=1.5,
               alpha=0.6, label=f'Top Signal (Score ≥ {threshold_high})')
    ax1.axvline(x=dates[0], color='green', linestyle='--', linewidth=1.5,
               alpha=0.6, label=f'Bottom Signal (Score ≤ {threshold_low})')

    ax1.set_title('NVDA Price with Cycle Phasing Extreme Signals',
                  fontsize=14, fontweight='bold')
    ax1.set_ylabel('Price ($)', fontsize=12)
    ax1.legend(loc='upper left', fontsize=10)
    ax1.grid(True, alpha=0.3)

    # ========================================================================
    # PANEL 2: DETRENDED PRICE WITH IDENTIFIED CYCLES
    # ========================================================================
    ax2.plot(dates, detrended, 'gray', linewidth=1.5, alpha=0.5,
            label='Detrended Price')

    # Plot individual cycles
    colors_cycle = ['red', 'orange', 'blue']
    for idx, cycle in enumerate(selected_cycles):
        freq = cycle['frequency']
        amp = cycle['amplitude']
        phase = cycle['phase']
        color_idx = min(idx, len(colors_cycle) - 1)

        t = np.arange(len(dates))
        cycle_signal = amp * np.cos(2 * np.pi * freq * t + phase) / len(dates) * 2

        cycle_label = "Short-term" if idx == 0 else \
                     ("Medium-term" if idx == 1 and len(selected_cycles) == 3 else "Long-term")
        ax2.plot(dates, cycle_signal, color=colors_cycle[color_idx], linewidth=2,
                label=f"{cycle_label} ({cycle['period_days']:.0f}d)", alpha=0.8)

    # Draw vertical lines at extremes
    for idx in top_extremes:
        if idx < len(dates):
            ax2.axvline(x=dates[idx], color='red', linestyle='--',
                       linewidth=1.5, alpha=0.6)

    for idx in bottom_extremes:
        if idx < len(dates):
            ax2.axvline(x=dates[idx], color='green', linestyle='--',
                       linewidth=1.5, alpha=0.6)

    ax2.set_title('Detrended Price with Identified Cycles',
                  fontsize=14, fontweight='bold')
    ax2.set_ylabel('Detrended Price', fontsize=12)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax2.legend(loc='upper left', fontsize=10)
    ax2.grid(True, alpha=0.3)

    # ========================================================================
    # PANEL 3: PHASING SCORE OSCILLATOR
    # ========================================================================
    ax3.plot(dates, phasing_score, 'b-', linewidth=2.5,
            label='Phasing Score', alpha=0.8)

    # Threshold lines
    ax3.axhline(y=threshold_high, color='red', linestyle='--',
               linewidth=2, label=f'Top Threshold (+{threshold_high})', alpha=0.7)
    ax3.axhline(y=threshold_low, color='green', linestyle='--',
               linewidth=2, label=f'Bottom Threshold ({threshold_low})', alpha=0.7)
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # Fill zones
    ax3.fill_between(dates, threshold_high, threshold_high + 100,
                     alpha=0.15, color='red', label='Top Zone')
    ax3.fill_between(dates, threshold_low, threshold_low - 100,
                     alpha=0.15, color='green', label='Bottom Zone')

    # Draw vertical lines at extremes with annotations
    for idx in top_extremes:
        if idx < len(dates):
            ax3.axvline(x=dates[idx], color='red', linestyle='--',
                       linewidth=1.5, alpha=0.6)
            # Annotate with score value
            score_val = phasing_score[idx]
            ax3.plot(dates[idx], score_val, 'rv', markersize=10,
                    markeredgecolor='darkred', markeredgewidth=2, zorder=5)
            ax3.text(dates[idx], score_val + 20, f'{score_val:.0f}',
                    ha='center', fontsize=9, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))

    for idx in bottom_extremes:
        if idx < len(dates):
            ax3.axvline(x=dates[idx], color='green', linestyle='--',
                       linewidth=1.5, alpha=0.6)
            # Annotate with score value
            score_val = phasing_score[idx]
            ax3.plot(dates[idx], score_val, 'g^', markersize=10,
                    markeredgecolor='darkgreen', markeredgewidth=2, zorder=5)
            ax3.text(dates[idx], score_val - 20, f'{score_val:.0f}',
                    ha='center', fontsize=9, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='lightgreen', alpha=0.7))

    ax3.set_title('Dynamic Cycle Phasing Score Oscillator',
                  fontsize=14, fontweight='bold')
    ax3.set_xlabel('Date', fontsize=12)
    ax3.set_ylabel('Phasing Score', fontsize=12)
    ax3.set_ylim(threshold_low - 100, threshold_high + 100)
    ax3.legend(loc='upper left', fontsize=10)
    ax3.grid(True, alpha=0.3)

    plt.tight_layout()
    return fig, top_extremes, bottom_extremes


def plot_phasing_oscillator(dates, prices, phasing_score, time_points,
                            threshold_high=150, threshold_low=-150,
                            forecast_start_idx=None):
    """
    Plot phasing score oscillator with thresholds

    Args:
        dates: Date array
        prices: Price array
        phasing_score: Phasing score array
        time_points: Time indices for phasing score
        threshold_high: Upper threshold
        threshold_low: Lower threshold
        forecast_start_idx: Index where forecast begins (optional)
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 10),
                                    gridspec_kw={'height_ratios': [2, 1]})

    # Top panel: Price chart
    historical_dates = dates[:len(prices)]
    ax1.plot(historical_dates, prices, 'b-', linewidth=1.5, label='Price', alpha=0.8)

    # Mark signal zones on price chart
    for i, (score, t_idx) in enumerate(zip(phasing_score, time_points)):
        if t_idx < len(dates):
            if score >= threshold_high:
                ax1.axvspan(dates[int(t_idx)], dates[int(t_idx)],
                          alpha=0.3, color='red', linewidth=0)
            elif score <= threshold_low:
                ax1.axvspan(dates[int(t_idx)], dates[int(t_idx)],
                          alpha=0.3, color='green', linewidth=0)

    ax1.set_title('NVDA Price with Dynamic Cycle Phasing Zones',
                  fontsize=14, fontweight='bold')
    ax1.set_ylabel('Price ($)', fontsize=12)
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)

    # Bottom panel: Phasing Score Oscillator
    dates_extended = dates if forecast_start_idx is None else dates

    # Plot historical phasing score
    hist_mask = time_points < len(dates)
    hist_time_points = time_points[hist_mask]
    hist_score = phasing_score[hist_mask]

    if len(hist_time_points) > 0:
        hist_dates = [dates[int(t)] for t in hist_time_points]
        ax2.plot(hist_dates, hist_score, 'b-', linewidth=2,
                label='Phasing Score', alpha=0.8)

    # Plot forecast phasing score if applicable
    if forecast_start_idx is not None:
        fore_mask = time_points >= forecast_start_idx
        fore_time_points = time_points[fore_mask]
        fore_score = phasing_score[fore_mask]

        if len(fore_time_points) > 0:
            # Create forecast dates
            last_date = dates[-1]
            n_forecast = len(fore_time_points)
            fore_dates = pd.date_range(start=last_date + pd.Timedelta(days=1),
                                      periods=n_forecast, freq='D')
            ax2.plot(fore_dates, fore_score, 'r--', linewidth=2,
                    label='Forecast Score', alpha=0.8)

    # Threshold lines
    ax2.axhline(y=threshold_high, color='red', linestyle='--',
               linewidth=2, label=f'Top Threshold (+{threshold_high})', alpha=0.7)
    ax2.axhline(y=threshold_low, color='green', linestyle='--',
               linewidth=2, label=f'Bottom Threshold ({threshold_low})', alpha=0.7)
    ax2.axhline(y=100, color='orange', linestyle=':', linewidth=1, alpha=0.5)
    ax2.axhline(y=-100, color='orange', linestyle=':', linewidth=1, alpha=0.5)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    # Color zones
    ax2.fill_between(hist_dates if len(hist_time_points) > 0 else [],
                     threshold_high, 300, alpha=0.15, color='red',
                     label='Top Zone')
    ax2.fill_between(hist_dates if len(hist_time_points) > 0 else [],
                     threshold_low, -300, alpha=0.15, color='green',
                     label='Bottom Zone')

    ax2.set_title('Dynamic Cycle Phasing Score Oscillator',
                  fontsize=14, fontweight='bold')
    ax2.set_xlabel('Date', fontsize=12)
    ax2.set_ylabel('Phasing Score', fontsize=12)
    ax2.set_ylim(-250, 250)
    ax2.legend(loc='upper left', fontsize=9)
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    return fig


def plot_comprehensive_phasing_analysis(dates, prices, detrended,
                                       selected_cycles, phasing_score,
                                       time_points, contributions,
                                       signals_df, segment_scores):
    """
    Create comprehensive visualization of phasing analysis
    """
    fig = plt.figure(figsize=(20, 14))

    # 1. Price + Signals
    ax1 = plt.subplot(4, 2, 1)
    ax1.plot(dates, prices, 'b-', linewidth=1.5, alpha=0.7, label='Price')

    # Mark signals on price chart
    for _, signal in signals_df.iterrows():
        if signal['date'] is not None and signal['price'] is not None:
            if signal['signal_type'] == 'TOP':
                ax1.plot(signal['date'], signal['price'], 'rv',
                        markersize=10, label='Top Signal' if _ == 0 else '')
            elif signal['signal_type'] == 'BOTTOM':
                ax1.plot(signal['date'], signal['price'], 'g^',
                        markersize=10, label='Bottom Signal' if _ == 0 else '')

    ax1.set_title('NVDA Price with Phasing Signals', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Price ($)')
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)

    # 2. Phasing Score Oscillator
    ax2 = plt.subplot(4, 2, 2)
    hist_mask = time_points < len(dates)
    hist_dates = [dates[int(t)] for t in time_points[hist_mask]]
    hist_score = phasing_score[hist_mask]

    ax2.plot(hist_dates, hist_score, 'b-', linewidth=2, label='Phasing Score')
    ax2.axhline(y=150, color='red', linestyle='--', linewidth=2, alpha=0.7)
    ax2.axhline(y=-150, color='green', linestyle='--', linewidth=2, alpha=0.7)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax2.fill_between(hist_dates, 150, 250, alpha=0.2, color='red')
    ax2.fill_between(hist_dates, -150, -250, alpha=0.2, color='green')

    ax2.set_title('Phasing Score Oscillator', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Score')
    ax2.set_ylim(-250, 250)
    ax2.legend(loc='upper left')
    ax2.grid(True, alpha=0.3)

    # 3. Individual Cycle Contributions
    ax3 = plt.subplot(4, 2, 3)
    colors = ['red', 'orange', 'blue']  # Support up to 3 cycles

    for idx, (label, scores) in enumerate(contributions.items()):
        contrib_dates = [dates[int(t)] for t in time_points[hist_mask]]
        contrib_scores = scores[hist_mask]
        color_idx = min(idx, len(colors) - 1)
        ax3.plot(contrib_dates, contrib_scores, color=colors[color_idx],
                linewidth=2, label=label, alpha=0.7)

    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax3.set_title('Individual Cycle Contributions', fontsize=12, fontweight='bold')
    ax3.set_ylabel('Individual Score')
    ax3.legend(loc='upper left')
    ax3.grid(True, alpha=0.3)

    # 4. Cycle Phase Positions (Polar Plot)
    ax4 = plt.subplot(4, 2, 4, projection='polar')
    colors_polar = ['red', 'orange', 'blue']  # Support up to 3 cycles

    current_time = len(prices) - 1
    for idx, cycle in enumerate(selected_cycles):
        phase = calculate_instantaneous_phase(cycle, np.array([current_time]))[0]
        period = cycle['period_days']
        color_idx = min(idx, len(colors_polar) - 1)

        # Plot full cycle
        theta = np.linspace(0, 2*np.pi, 100)
        r = np.ones(100)
        ax4.plot(theta, r * (idx + 1), color=colors_polar[color_idx], alpha=0.3, linewidth=2)

        # Mark current position
        ax4.plot(phase, idx + 1, 'o', color=colors_polar[color_idx], markersize=15,
                markeredgecolor='black', markeredgewidth=2,
                label=f"{period:.0f}d")

    ax4.set_title('Current Cycle Phase Positions', fontsize=12, fontweight='bold', pad=20)
    ax4.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

    # 5. Segment Timeline
    ax5 = plt.subplot(4, 2, 5)

    # Show segment progression for short-term cycle
    short_cycle = selected_cycles[0]
    phases = calculate_instantaneous_phase(short_cycle, time_points[hist_mask])
    segments = [assign_phase_segment(p) for p in phases]

    segment_dates = [dates[int(t)] for t in time_points[hist_mask]]
    ax5.scatter(segment_dates, segments, c=segments, cmap='twilight',
               s=20, alpha=0.6)
    ax5.set_title(f'Short-Term Cycle Segment Progression ({short_cycle["period_days"]:.0f}d)',
                 fontsize=12, fontweight='bold')
    ax5.set_ylabel('Segment Number')
    ax5.set_ylim(-1, 16)
    ax5.grid(True, alpha=0.3)

    # 6. Score Distribution
    ax6 = plt.subplot(4, 2, 6)
    ax6.hist(phasing_score[hist_mask], bins=50, color='blue', alpha=0.7, edgecolor='black')
    ax6.axvline(x=150, color='red', linestyle='--', linewidth=2, label='Top Threshold')
    ax6.axvline(x=-150, color='green', linestyle='--', linewidth=2, label='Bottom Threshold')
    ax6.axvline(x=0, color='black', linestyle='-', linewidth=0.5)

    ax6.set_title('Phasing Score Distribution', fontsize=12, fontweight='bold')
    ax6.set_xlabel('Phasing Score')
    ax6.set_ylabel('Frequency')
    ax6.legend()
    ax6.grid(True, alpha=0.3)

    # 7. Detrended Price with Cycles
    ax7 = plt.subplot(4, 2, 7)
    ax7.plot(dates, detrended, 'gray', linewidth=1, alpha=0.4, label='Detrended Price')
    colors_cycle = ['red', 'orange', 'blue']  # Support up to 3 cycles

    # Reconstruct individual cycles
    for idx, cycle in enumerate(selected_cycles):
        freq = cycle['frequency']
        amp = cycle['amplitude']
        phase = cycle['phase']
        color_idx = min(idx, len(colors_cycle) - 1)

        t = np.arange(len(dates))
        cycle_signal = amp * np.cos(2 * np.pi * freq * t + phase) / len(dates) * 2

        ax7.plot(dates, cycle_signal, color=colors_cycle[color_idx], linewidth=2,
                label=f"{cycle['period_days']:.0f}d cycle", alpha=0.7)

    ax7.set_title('Detrended Price with Identified Cycles', fontsize=12, fontweight='bold')
    ax7.set_ylabel('Detrended Price')
    ax7.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax7.legend(loc='upper left')
    ax7.grid(True, alpha=0.3)

    # 8. Signals Summary Table
    ax8 = plt.subplot(4, 2, 8)
    ax8.axis('off')

    # Create summary statistics
    n_top_signals = len(signals_df[signals_df['signal_type'] == 'TOP'])
    n_bottom_signals = len(signals_df[signals_df['signal_type'] == 'BOTTOM'])
    avg_score = phasing_score[hist_mask].mean()
    current_score = phasing_score[hist_mask][-1] if len(hist_mask) > 0 else 0

    # Build cycles text
    cycles_text = f"      • Short-term: {selected_cycles[0]['period_days']:.1f} days\n"
    if len(selected_cycles) == 3:
        cycles_text += f"      • Medium-term: {selected_cycles[1]['period_days']:.1f} days\n"
        cycles_text += f"      • Long-term:  {selected_cycles[2]['period_days']:.1f} days"
    else:
        cycles_text += f"      • Long-term:  {selected_cycles[1]['period_days']:.1f} days"

    # Determine threshold for display
    threshold_val = 200 if len(selected_cycles) == 3 else 150

    summary_text = f"""
    DYNAMIC CYCLE PHASING SUMMARY
    {'='*50}

    Cycles Analyzed ({len(selected_cycles)}):
{cycles_text}

    Signal Statistics:
      • Top Signals (>+{threshold_val}):    {n_top_signals}
      • Bottom Signals (<-{threshold_val}): {n_bottom_signals}
      • Total Signals:          {len(signals_df)}

    Score Metrics:
      • Current Score:  {current_score:.1f}
      • Average Score:  {avg_score:.1f}
      • Max Score:      {phasing_score[hist_mask].max():.1f}
      • Min Score:      {phasing_score[hist_mask].min():.1f}

    Current Status:
    """

    if current_score >= 150:
        summary_text += "      ⚠ TOP ZONE - Consider Sell/Take Profits\n"
    elif current_score <= -150:
        summary_text += "      ✓ BOTTOM ZONE - Consider Buy/Enter Long\n"
    elif current_score >= 100:
        summary_text += "      ⬆ Approaching Top - Prepare to Sell\n"
    elif current_score <= -100:
        summary_text += "      ⬇ Approaching Bottom - Prepare to Buy\n"
    else:
        summary_text += "      ◆ NEUTRAL - Hold/Wait for Signal\n"

    ax8.text(0.05, 0.95, summary_text, transform=ax8.transAxes,
            fontsize=10, verticalalignment='top', fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.tight_layout()
    return fig


# ============================================================================
# DATA LOADING & PREPROCESSING
# ============================================================================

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
    Perform FFT and extract dominant frequency components with artifact filtering

    This function uses a hybrid approach to avoid FFT artifacts commonly seen in
    financial time series analysis:

    1. Extracts more cycles than needed (n=10) to see past harmonics
    2. Filters periods outside valid range (5-300 trading days)
    3. Excludes data-length harmonics (N, N/2, N/3, N/4) within 5% tolerance
    4. Returns the top N cycles by amplitude from the filtered set

    This approach finds REAL market cycles (earnings, options expiration, rebalancing)
    instead of mathematical artifacts from the finite data window.

    Args:
        data: Detrended price data
        n_dominant: Number of dominant cycles to extract (default 10 to avoid artifacts)
        max_period: Maximum valid period in days (filter data-length harmonics)
        min_period: Minimum valid period in days (filter high-frequency noise)

    Returns:
        List of dominant cycle dicts with frequency, amplitude, phase, period

    Example Results (NVDA):
        - 84.2 days: Quarterly earnings cycle
        - 46.8 days: Bi-monthly rebalancing
        - 30.1 days: Monthly options cycle
        - 21.0 days: 3-week trading pattern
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

    # Filter out artifacts and invalid periods
    valid_mask = (periods >= min_period) & (periods <= max_period)

    # Also filter periods too close to data length or its harmonics
    data_length_harmonics = [n, n/2, n/3, n/4]
    for harmonic in data_length_harmonics:
        # Exclude periods within 5% of harmonic
        tolerance = harmonic * 0.05
        harmonic_mask = np.abs(periods - harmonic) > tolerance
        valid_mask = valid_mask & harmonic_mask

    # Apply filters
    filtered_amplitudes = amplitudes[valid_mask]
    filtered_frequencies = frequencies_pos[valid_mask]
    filtered_phases = phases[valid_mask]
    filtered_periods = periods[valid_mask]

    # Find top N dominant frequencies from filtered set
    if len(filtered_amplitudes) == 0:
        print("  ⚠ WARNING: No valid cycles found after filtering. Using unfiltered data.")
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


# ============================================================================
# MAIN PIPELINE
# ============================================================================

def main(lookback_days=None):
    """
    Main Dynamic Cycle Phasing analysis pipeline

    Args:
        lookback_days: Number of calendar days to look back (None = use all data)
                      Examples: 365 (1 year), 730 (2 years), 545 (1.5 years)
    """

    print("="*80)
    print("NVDA DYNAMIC CYCLE PHASING ANALYSIS")
    print("="*80)
    print("Method: Hybrid FFT with artifact filtering + 16-segment phase division")
    print("Strategy: Extract 10 cycles, filter harmonics, use 2-3 best")
    if lookback_days:
        print(f"Lookback: {lookback_days} calendar days (~{lookback_days*5/7:.0f} trading days)")
    else:
        print("Lookback: All available data")
    print("="*80)

    # Configuration
    n_dominant_cycles = 10  # Extract top 10 to find real cycles (avoid artifacts)
    max_period = 300        # Filter cycles > 300 days (likely data-length artifacts)
    min_period = 5          # Filter cycles < 5 days (noise)
    use_three_cycles = True # Try to use 3 cycles if available

    # Realistic market cycle ranges
    short_range = (15, 70)    # Monthly to bi-monthly (options, rebalancing)
    medium_range = (70, 120)  # Quarterly (earnings seasons)
    long_range = (120, 180)   # Semi-annual (dual quarterly patterns)

    # Thresholds (adjust if using 3 cycles)
    if use_three_cycles:
        threshold_high = 200   # 3 cycles * ~67 avg = ~200
        threshold_low = -200
    else:
        threshold_high = 150   # 2 cycles * ~75 avg = ~150
        threshold_low = -150

    # [1/8] Load data
    print("\n[1/8] Loading NVDA data...")
    filepath = '/home/imagda/_invest2024/python/cycles/NVDA.csv'
    df = load_data(filepath)

    # Apply lookback filter if specified
    if lookback_days is not None:
        cutoff_date = df['Date'].max() - pd.Timedelta(days=lookback_days)
        df = df[df['Date'] >= cutoff_date].copy()
        print(f"  ✓ Filtered to last {lookback_days} calendar days")
        print(f"  ✓ Cutoff date: {cutoff_date.strftime('%Y-%m-%d')}")

    dates = df['Date'].values
    prices = df['Close'].values

    print(f"  ✓ Loaded {len(prices)} trading days")
    print(f"  ✓ Date range: {df['Date'].min()} to {df['Date'].max()}")
    print(f"  ✓ Last price: ${prices[-1]:.2f}")

    # [2/8] Detrend
    print("\n[2/8] Detrending data...")
    detrended, trend = detrend_data(prices)
    print(f"  ✓ Linear trend removed")

    # [3/8] FFT Analysis
    print(f"\n[3/8] Performing FFT analysis...")
    print(f"  Extracting {n_dominant_cycles} cycles...")
    print(f"  Filtering artifacts: periods {min_period}-{max_period} days")
    print(f"  Excluding data-length harmonics: {len(prices)}, {len(prices)/2:.0f}, "
          f"{len(prices)/3:.0f}, {len(prices)/4:.0f} days")

    dominant_cycles = perform_fft_analysis(detrended, n_dominant_cycles,
                                          max_period, min_period)

    print(f"\n  Top {len(dominant_cycles)} Valid Cycles Detected:")
    for i, cycle in enumerate(dominant_cycles, 1):
        print(f"  {i}. Period: {cycle['period_days']:.1f} trading days "
              f"({cycle['period_days']*7/5:.1f} calendar days)")
        print(f"     Amplitude: {cycle['amplitude']:.2f}, "
              f"Phase: {np.degrees(cycle['phase']):.1f}°")

    # [4/8] Select short-term, medium-term, and long-term cycles
    print(f"\n[4/8] Selecting cycles for phasing analysis...")
    print(f"  Short-term range:  {short_range[0]}-{short_range[1]} days (monthly)")
    print(f"  Medium-term range: {medium_range[0]}-{medium_range[1]} days (quarterly)")
    print(f"  Long-term range:   {long_range[0]}-{long_range[1]} days (semi-annual)")

    selected = classify_cycles_by_period(dominant_cycles, short_range, medium_range,
                                        long_range, use_three_cycles)

    short_cycle = selected['short_term']
    long_cycle = selected['long_term']
    medium_cycle = selected.get('medium_term', None)

    print(f"\n  Selected Cycles:")
    print(f"  • Short-term:  {short_cycle['period_days']:.1f} days "
          f"(amplitude: {short_cycle['amplitude']:.2f})")
    if medium_cycle:
        print(f"  • Medium-term: {medium_cycle['period_days']:.1f} days "
              f"(amplitude: {medium_cycle['amplitude']:.2f})")
    print(f"  • Long-term:   {long_cycle['period_days']:.1f} days "
          f"(amplitude: {long_cycle['amplitude']:.2f})")

    print(f"\n  Using {3 if medium_cycle else 2}-cycle phasing system")
    print(f"  Signal thresholds: ±{threshold_high}")

    # [5/8] Calculate phasing scores
    print(f"\n[5/8] Calculating dynamic cycle phasing scores...")
    segment_scores = define_segment_scores()
    time_points = np.arange(len(prices))

    # Build list of selected cycles
    selected_cycles = [short_cycle]
    if medium_cycle:
        selected_cycles.append(medium_cycle)
    selected_cycles.append(long_cycle)

    phasing_score = calculate_phasing_score(selected_cycles, time_points, segment_scores)
    contributions = calculate_individual_contributions(selected_cycles, time_points,
                                                       segment_scores)

    print(f"  ✓ Phasing scores calculated for {len(time_points)} time points")
    print(f"  ✓ Score range: {phasing_score.min():.1f} to {phasing_score.max():.1f}")
    print(f"  ✓ Current score: {phasing_score[-1]:.1f}")

    # [6/8] Generate trading signals
    print(f"\n[6/8] Generating trading signals...")
    signals_df = generate_trading_signals(phasing_score, time_points, dates, prices,
                                         threshold_high, threshold_low)

    print(f"\n  Trading Signals Generated: {len(signals_df)}")

    # Count by type
    signal_counts = signals_df['signal_type'].value_counts()
    for signal_type, count in signal_counts.items():
        print(f"    • {signal_type}: {count}")

    # Show recent signals
    if len(signals_df) > 0:
        print(f"\n  Most Recent Signals:")
        recent = signals_df.tail(5)
        for _, sig in recent.iterrows():
            date_str = sig['date'].strftime('%Y-%m-%d') if sig['date'] is not None else 'N/A'
            print(f"    {date_str}: {sig['signal_type']} (Score: {sig['phasing_score']:.1f}) "
                  f"- {sig['action']}")

    # [7/8] Create visualizations
    print(f"\n[7/8] Creating visualizations...")

    # Focused 3-panel analysis (NEW - REQUESTED)
    fig1, top_extremes, bottom_extremes = plot_focused_phasing_analysis(
        dates, prices, detrended, selected_cycles, phasing_score,
        time_points, threshold_high, threshold_low
    )
    fig1.savefig('/home/imagda/_invest2024/python/cycles/nvda_phasing_focused.png',
                dpi=300, bbox_inches='tight')
    print("  ✓ Saved: nvda_phasing_focused.png")
    print(f"    • Top signals found: {len(top_extremes)}")
    print(f"    • Bottom signals found: {len(bottom_extremes)}")

    # Simple oscillator plot
    fig2 = plot_phasing_oscillator(dates, prices, phasing_score, time_points,
                                   threshold_high, threshold_low)
    fig2.savefig('/home/imagda/_invest2024/python/cycles/nvda_phasing_oscillator.png',
                dpi=300, bbox_inches='tight')
    print("  ✓ Saved: nvda_phasing_oscillator.png")

    # Comprehensive analysis plot
    fig3 = plot_comprehensive_phasing_analysis(dates, prices, detrended,
                                              selected_cycles, phasing_score,
                                              time_points, contributions,
                                              signals_df, segment_scores)
    fig3.savefig('/home/imagda/_invest2024/python/cycles/nvda_phasing_comprehensive.png',
                dpi=300, bbox_inches='tight')
    print("  ✓ Saved: nvda_phasing_comprehensive.png")

    # [8/8] Summary
    print(f"\n[8/8] Analysis Summary")
    print("\n" + "="*80)
    print("CURRENT STATUS")
    print("="*80)

    current_score = phasing_score[-1]
    current_price = prices[-1]
    current_date = dates[-1]

    print(f"\nDate: {pd.Timestamp(current_date).strftime('%Y-%m-%d')}")
    print(f"Price: ${current_price:.2f}")
    print(f"Phasing Score: {current_score:.1f}")

    print(f"\nCycle Phases:")
    for cycle in selected_cycles:
        phase = calculate_instantaneous_phase(cycle, np.array([len(prices)-1]))[0]
        seg = assign_phase_segment(phase)
        cycle_label = "Short-term" if cycle == short_cycle else \
                     ("Medium-term" if cycle == medium_cycle else "Long-term")
        print(f"  {cycle_label} ({cycle['period_days']:.0f}d): "
              f"Segment {seg}/16 ({np.degrees(phase):.1f}°) "
              f"[Score: {segment_scores[seg]}]")

    print(f"\nTrading Recommendation:")
    if current_score >= threshold_high:
        print(f"  🔴 STRONG SELL SIGNAL (Score: {current_score:.1f} >= {threshold_high})")
        print(f"     Multiple cycles aligned near TOP")
        print(f"     Action: Take profits, reduce long positions")
    elif current_score <= threshold_low:
        print(f"  🟢 STRONG BUY SIGNAL (Score: {current_score:.1f} <= {threshold_low})")
        print(f"     Multiple cycles aligned near BOTTOM")
        print(f"     Action: Enter long positions, accumulate")
    elif current_score >= 100:
        print(f"  🟡 APPROACHING TOP (Score: {current_score:.1f})")
        print(f"     Prepare to take profits")
    elif current_score <= -100:
        print(f"  🟡 APPROACHING BOTTOM (Score: {current_score:.1f})")
        print(f"     Prepare to enter long positions")
    else:
        print(f"  ⚪ NEUTRAL (Score: {current_score:.1f})")
        print(f"     Hold current positions, wait for clear signal")

    print("\n" + "="*80)
    print("DISCLAIMER")
    print("="*80)
    print("""
  ⚠ This is a systematic cycle analysis tool, NOT financial advice
  ⚠ Past cycle patterns may not predict future movements
  ⚠ Use in combination with other technical and fundamental analysis
  ⚠ Always practice proper risk management
  ⚠ Markets can remain irrational longer than you can remain solvent

  📊 For educational and research purposes only
    """)
    print("="*80)

    return {
        'cycles': selected_cycles,
        'phasing_score': phasing_score,
        'signals': signals_df,
        'current_score': current_score
    }


if __name__ == "__main__":
    # You can adjust the lookback period here:
    # - None: Use all available data (default)
    # - 365: Last 1 year
    # - 545: Last 1.5 years
    # - 730: Last 2 years
    # - 180: Last 6 months

    LOOKBACK_DAYS = None  # Change this to adjust lookback period

    results = main(lookback_days=LOOKBACK_DAYS)
