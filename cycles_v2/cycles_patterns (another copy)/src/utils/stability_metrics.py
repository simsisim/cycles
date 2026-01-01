"""
Phase-robust stability metrics.

Provides multiple stability calculation methods:
1. Zero-lag correlation (strict, phase-sensitive)
2. Max-lag correlation (phase-robust)
3. Variance ratio (shape-based, phase-insensitive)
"""
import numpy as np


def compute_max_lag_correlation(x, y, max_lag=None):
    """
    Compute maximum correlation over a range of lags.

    This is phase-robust: finds best alignment between signals.
    Even if blue and red are phase-shifted, this will find the lag
    where they match best.

    Args:
        x: First signal (e.g., filtered component)
        y: Second signal (e.g., theoretical sine)
        max_lag: Maximum lag to search (default: len(x)//4)

    Returns:
        (best_lag, max_correlation)
    """
    if max_lag is None:
        max_lag = len(x) // 4

    cors = []
    for k in range(-max_lag, max_lag + 1):
        if k < 0:
            # Negative lag: shift x backwards
            c = np.corrcoef(x[-k:], y[:len(y)+k])[0, 1]
        elif k > 0:
            # Positive lag: shift x forwards
            c = np.corrcoef(x[:-k], y[k:])[0, 1]
        else:
            # Zero lag
            c = np.corrcoef(x, y)[0, 1]

        if not np.isnan(c):
            cors.append((k, c))

    if not cors:
        return 0, 0.0

    return max(cors, key=lambda z: z[1])


def compute_variance_ratio_stability(filtered, theoretical):
    """
    Compute stability based on variance ratio.

    R² = 1 - var(error) / var(signal)

    This measures how much of the filtered signal's variance is
    explained by the theoretical model. Phase-insensitive.

    Args:
        filtered: Filtered cycle component
        theoretical: Theoretical sine wave

    Returns:
        Stability score in [0, 1]
    """
    error = filtered - theoretical
    var_error = np.var(error)
    var_signal = np.var(filtered)

    if var_signal == 0:
        return 0.0

    ratio = var_error / var_signal

    # Convert to stability score: lower error = higher stability
    # Use rational transform to keep bounded
    stability = 1.0 / (1.0 + ratio)

    return float(np.clip(stability, 0.0, 1.0))


def compute_zero_lag_correlation(filtered, theoretical):
    """
    Compute strict zero-lag correlation.

    This is phase-sensitive: any phase shift reduces the score.
    Most conservative measure.

    Args:
        filtered: Filtered cycle component
        theoretical: Theoretical sine wave

    Returns:
        Correlation clamped to [0, 1]
    """
    if len(filtered) == 0 or np.std(filtered) == 0 or np.std(theoretical) == 0:
        return 0.0

    correlation_raw = np.corrcoef(filtered, theoretical)[0, 1]
    return float(max(0.0, min(1.0, correlation_raw)))


def compute_stability(filtered, theoretical, method='variance_ratio', cycle_length=None):
    """
    Compute stability score using specified method.

    Args:
        filtered: Filtered cycle component (blue line)
        theoretical: Theoretical sine wave (red line)
        method: Stability calculation method
            - 'zero_lag': Strict correlation (phase-sensitive)
            - 'max_lag': Best correlation over lags (phase-robust)
            - 'variance_ratio': R² based (phase-insensitive, recommended)
        cycle_length: Cycle length (used for max_lag if provided)

    Returns:
        Stability score in [0, 1]
    """
    if method == 'zero_lag':
        return compute_zero_lag_correlation(filtered, theoretical)

    elif method == 'max_lag':
        max_lag = cycle_length // 2 if cycle_length else len(filtered) // 4
        _, max_corr = compute_max_lag_correlation(filtered, theoretical, max_lag)
        return float(max(0.0, min(1.0, max_corr)))

    elif method == 'variance_ratio':
        return compute_variance_ratio_stability(filtered, theoretical)

    else:
        raise ValueError(f"Unknown stability method: {method}")


def compare_stability_methods(filtered, theoretical, cycle_length=None):
    """
    Compare all stability methods for diagnostic purposes.

    Args:
        filtered: Filtered cycle component
        theoretical: Theoretical sine wave
        cycle_length: Cycle length (optional)

    Returns:
        Dictionary with all stability measures
    """
    # Zero-lag (strict)
    zero_lag = compute_zero_lag_correlation(filtered, theoretical)

    # Max-lag (phase-robust)
    max_lag_search = cycle_length // 2 if cycle_length else len(filtered) // 4
    best_lag, max_lag_corr = compute_max_lag_correlation(
        filtered, theoretical, max_lag_search
    )
    max_lag_stable = float(max(0.0, min(1.0, max_lag_corr)))

    # Variance ratio (phase-insensitive)
    var_ratio = compute_variance_ratio_stability(filtered, theoretical)

    return {
        'zero_lag': zero_lag,
        'max_lag_corr': max_lag_stable,
        'max_lag_offset': best_lag,
        'variance_ratio': var_ratio,
        'recommended': var_ratio  # Default to variance ratio (most robust)
    }
