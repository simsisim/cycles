# Spectrum Power Implementation - Change Summary

## Overview
Changed the spectrogram visualization from **Amplitude** to **Power (Spectral Energy)** to match TimingSolution's methodology and standard signal processing practices.

## What Changed

### 1. **goertzel.py** - Core Spectrum Calculation

#### Modified `scan_spectrum()` method:
- **Added parameter**: `return_power: bool = False`
- **Behavior**:
  - `return_power=False`: Returns amplitudes (for cycle detection) - **DEFAULT**
  - `return_power=True`: Returns normalized power (for spectrum visualization)
- **Formula**:
  - Amplitude: `2.0 * magnitude / sample_size`
  - Power: `magnitude² / sample_size = power / sample_size`

#### Updated `smooth_spectrum()` method:
- Renamed parameter: `amplitudes` → `spectrum_values`
- Now works with both amplitude and power values
- Updated docstrings

#### Updated `calculate_adaptive_prominence()` method:
- Renamed parameter: `amplitudes` → `spectrum_values`
- Works with both amplitude and power for peak detection

---

### 2. **enhanced_cycle_detector.py** - Spectrum Data for Visualization

#### Modified `get_spectrum_data()` method:
- **KEY CHANGE**: Now calls `scan_spectrum()` with `return_power=True`
- Returns **power spectrum** instead of amplitude spectrum
- Updated variable names: `amplitudes` → `power_spectrum`
- Updated docstrings to clarify power spectrum usage

```python
# OLD (amplitude)
periods, amplitudes, _ = GoertzelGDFT.scan_spectrum(data, ...)

# NEW (power)
periods, power_spectrum, _ = GoertzelGDFT.scan_spectrum(data, ..., return_power=True)
```

---

### 3. **spectrum_chart.py** - Visualization Labels

#### Updated chart labels and hover text:
- **Y-axis title**: "Amplitude (Price Units)" → "Spectral Power (Energy)"
- **Chart title**: Added subtitle explaining "Higher peaks = more energy in that cycle"
- **Hover templates**:
  - "Raw Amplitude" → "Raw Power"
  - "Smoothed Amplitude" → "Smoothed Power"
  - "Amplitude Spectrum" → "Power Spectrum"
  - "Amplitude:" → "Spectral Power:"
- **Hover format**: Changed from `:.2f` to `:.4f` (power values are smaller)

#### Added documentation note:
- Clarified that parameter names use 'amplitudes' for backward compatibility
- Noted that values are actually normalized power spectrum

---

## Why This Change?

### TimingSolution Documentation States:
> "The Y axis shows the **importance of the cycle**, or, if you prefer, the **energy accumulated in this cycle**."

This describes **power** (energy), not amplitude.

### Technical Difference:

| Metric | Formula | Units | What It Represents |
|--------|---------|-------|-------------------|
| **Amplitude** | `2·mag/N` | Price ($) | Peak-to-peak swing |
| **Power** | `mag²/N` | Price² ($²) | Spectral energy |

### Impact on Visualization:

**Test Results** (50-bar vs 100-bar cycle):
- **Amplitude Spectrum**: 100-bar is **1.45x** stronger than 50-bar
- **Power Spectrum**: 100-bar is **2.09x** stronger than 50-bar

**Power emphasizes stronger cycles more dramatically** (approximately squared ratio).

---

## Backward Compatibility

### ✅ **Cycle Detection: UNCHANGED**
- `full_analysis()` still uses amplitudes internally
- Bartels test uses amplitudes
- Cycle properties (amplitude, strength) unchanged
- Only affects **visualization**

### ✅ **API: COMPATIBLE**
- Parameter names kept as `amplitudes` for compatibility
- Default `return_power=False` maintains old behavior
- Only visualization explicitly requests power

---

## Verification

### Test Script: `test_spectrum_power.py`

**Results**:
```
50-bar cycle (expected amplitude: 2.0):
  Amplitude method: 2.055
  Power method:     1055.637 (≈ amplitude²/N·constant)

100-bar cycle (expected amplitude: 3.0):
  Amplitude method: 2.973
  Power method:     2209.969 (≈ amplitude²/N·constant)

Ratio comparison:
  Amplitude: 1.45x
  Power:     2.09x (≈ amplitude_ratio²)
```

✅ **Power ≈ Amplitude² relationship confirmed**

---

## Files Modified

1. ✅ `src/analysis/goertzel.py`
   - `scan_spectrum()`: Added `return_power` parameter
   - `smooth_spectrum()`: Updated parameter names
   - `calculate_adaptive_prominence()`: Updated parameter names

2. ✅ `src/analysis/enhanced_cycle_detector.py`
   - `get_spectrum_data()`: Now returns power spectrum

3. ✅ `src/visualization/spectrum_chart.py`
   - `create_enhanced_spectrum_chart()`: Updated labels and hover text

4. ✅ `test_spectrum_power.py`
   - Test script to verify implementation

---

## Migration Guide

### For Users:
- **No action required** - changes are automatic
- Spectrum chart Y-axis now shows "Spectral Power (Energy)"
- Peak heights will appear more dramatic (squared relationship)
- Cycle markers still show actual amplitude values

### For Developers:
If extending the code:

```python
# For visualization (use power)
periods, power, _ = GoertzelGDFT.scan_spectrum(data, return_power=True)
plot(periods, power)  # Power spectrum

# For cycle detection (use amplitude)
periods, amplitude, _ = GoertzelGDFT.scan_spectrum(data, return_power=False)
detect_cycles(amplitude)  # Amplitude for Bartels test
```

---

## Summary

✅ Spectrum now displays **Power (Energy)** matching TimingSolution
✅ Stronger cycles are emphasized more (power ≈ amplitude²)
✅ Cycle detection logic unchanged (still uses amplitude)
✅ Backward compatible (default behavior preserved)
✅ Test verified correct implementation

**This change makes your spectrogram accurately represent "energy accumulated in each cycle" as described in the TimingSolution documentation.**
