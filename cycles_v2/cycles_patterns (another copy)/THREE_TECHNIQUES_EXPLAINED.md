# Three Different Techniques for Three Different Jobs

## The Confusion: Same Cycle, Three Different Methods

Your implementation uses **three different signal processing techniques** for **three different purposes**:

1. **Detection** → Goertzel GDFT
2. **Validation** → Bartels Test (on windowed data)
3. **Extraction/Visualization** → Butterworth Bandpass Filter

**None of these operate on the same data or in the same way!**

---

## 1. Detection: Goertzel GDFT (Frequency Domain)

**Purpose**: Find candidate cycles by analyzing spectral power

**Method**: `GoertzelGDFT.scan_spectrum()` in `goertzel.py`

**Input**: Full detrended time series (all 1150 bars)

**Process**:
```python
# Scan all periods from min to max
for period in range(20, 500):
    freq = 1.0 / period
    magnitude = goertzel_magnitude(detrended, freq)  # DFT at this frequency
    power = magnitude ** 2

# Find peaks in the power spectrum
peak_indices = scipy.signal.find_peaks(power, prominence=...)
```

**Output**:
- List of cycle **periods** (e.g., 352, 176, 117 bars)
- **Amplitude** at each period (normalized from magnitude)
- **Phase** at each period
- **Power** (spectral energy)

**Key Point**: This uses the **ENTIRE dataset** to compute frequency content via Discrete Fourier Transform (Goertzel variant).

---

## 2. Validation: Bartels Test (Time Domain, Windowed)

**Purpose**: Statistically validate if a detected cycle is "genuine" (non-random)

**Method**: `EnhancedBartelsTest.calculate_all_significances()` in `bartels_test.py`

**Input**:
- Detrended time series
- Detected cycle period (from step 1)

**Process**:
```python
for cycle in cycles:
    period = cycle['length']  # e.g., 352 bars

    # Use RECENT WINDOW (not full data!)
    if use_windowing:
        window_size = period * 3  # Last 3 complete cycles
        data_window = detrended[-window_size:]
    else:
        data_window = detrended  # Full data

    # Run Bartels test on differences (time domain)
    differences = np.diff(data_window)
    bartels_statistic = calculate_bartels_statistic(differences)

    # Convert to genuineness percentage
    cycle['bartels'] = bartels_to_percentage(bartels_statistic)
```

**Output**:
- `bartels` score (0-100% genuineness)
- `autocorr` score (if dual validation)
- `is_genuine` (True/False based on threshold)

**Key Points**:
- Uses **WINDOWED data** (recent 3 cycles), NOT full dataset
- Works in **TIME DOMAIN**, not frequency domain
- Tests **non-randomness** of the signal's differences
- Completely different from Goertzel!

---

## 3. Extraction: Butterworth Bandpass Filter (Time Domain)

**Purpose**: Extract the actual cycle waveform for visualization (blue lines on chart)

**Method**: `extract_cycle_component()` in `enhanced_cycle_detector.py` (or `cycle_detector.py`)

**Input**:
- Full price series (raw or detrended)
- Cycle period to extract (from step 1)

**Process** (when `use_gdft=False` or in old implementation):
```python
def extract_cycle_component(prices, cycle_length, use_gdft=False):
    # Design Butterworth bandpass filter
    center_freq = 1.0 / cycle_length  # e.g., 1/352
    width = center_freq * 0.2  # ±20% bandwidth

    low_freq = center_freq - width   # e.g., 1/422
    high_freq = center_freq + width  # e.g., 1/293

    # Create 4th-order Butterworth bandpass
    sos = signal.butter(4, [low_freq, high_freq], btype='band', fs=1.0)

    # Apply zero-phase filter (forward + backward)
    cycle_component = signal.sosfiltfilt(sos, prices)

    return cycle_component
```

**Alternative** (when `use_gdft=True`):
```python
def extract_cycle_component(prices, cycle_length, use_gdft=True):
    # Use Goertzel to get amplitude and phase
    freq = 1.0 / cycle_length
    magnitude = GoertzelGDFT.goertzel_magnitude(detrended, freq)
    phase = GoertzelGDFT.goertzel_phase(detrended, freq)
    amplitude = 2.0 * magnitude / len(detrended)

    # Reconstruct PURE sine wave
    t = np.arange(len(prices))
    cycle_component = amplitude * np.sin(2 * np.pi * t / cycle_length + phase)

    return cycle_component
```

**Output**:
- Time-domain waveform showing the isolated cycle
- Used for "blue lines" overlay on price chart

**Key Points**:
- **Butterworth method**: Filters out all frequencies EXCEPT those near the target cycle
- **Goertzel method**: Reconstructs a PURE sine wave from amplitude/phase
- Uses **FULL dataset** (like detection), NOT windowed
- Works in **TIME DOMAIN** (filter) or reconstructed from frequency domain (sine)

---

## Why Three Different Techniques?

### They Serve Different Purposes!

| Purpose | Technique | Domain | Data Used | Output |
|---------|-----------|--------|-----------|--------|
| **Detection** | Goertzel GDFT | Frequency | Full dataset | Period, amplitude, phase, power |
| **Validation** | Bartels Test | Time | Windowed (recent 3 cycles) | Genuineness score (0-100%) |
| **Extraction** | Butterworth OR Goertzel | Time or Freq | Full dataset | Waveform for plotting |

### Each Has Strengths for Its Job:

**1. Goertzel GDFT (Detection)**
- ✅ Fast frequency analysis without full FFT
- ✅ Works well with short, noisy data
- ✅ Gives precise period/amplitude/phase
- ❌ Can detect spurious cycles (needs validation)

**2. Bartels Test (Validation)**
- ✅ Statistically tests if cycle is non-random
- ✅ Works on recent data (more relevant)
- ✅ Doesn't assume perfect sine wave
- ❌ Doesn't extract the cycle itself

**3. Butterworth Bandpass (Extraction)**
- ✅ Extracts actual cycle from real data (preserves shape)
- ✅ Handles non-sinusoidal cycles
- ✅ Zero-phase (no lag)
- ❌ Requires careful bandwidth selection
- ❌ Can introduce ringing artifacts

**3. Goertzel Reconstruction (Alternative Extraction)**
- ✅ Creates perfect sine wave
- ✅ No artifacts or ringing
- ✅ Extends easily to forecasting
- ❌ Assumes cycle is perfectly sinusoidal
- ❌ Loses real waveform shape

---

## Your Current Implementation

### Enhanced Cycle Detector (`enhanced_cycle_detector.py`)

**Detection** (lines 151-176):
```python
# Uses Goertzel GDFT on FULL detrended data
cycles = GoertzelGDFT.full_analysis(
    detrended,
    min_period=20,
    max_period=500,
    ...
)
```

**Validation** (lines 179-184):
```python
# Uses Bartels test on WINDOWED data
cycles = EnhancedBartelsTest.calculate_all_significances(
    detrended,
    cycles,
    use_windowing=True  # Uses recent 3*period bars
)
```

**Extraction** (lines 265-312):
```python
# TWO OPTIONS (controlled by use_gdft parameter):

if use_gdft:
    # Option A: Goertzel reconstruction (PURE sine wave)
    magnitude = GoertzelGDFT.goertzel_magnitude(detrended, freq)
    phase = GoertzelGDFT.goertzel_phase(detrended, freq)
    amplitude = 2.0 * magnitude / len(detrended)
    cycle = amplitude * np.sin(2 * np.pi * t / cycle_length + phase)
else:
    # Option B: Butterworth bandpass (FILTERED real data)
    sos = signal.butter(4, [low_freq, high_freq], btype='band', ...)
    cycle = signal.sosfiltfilt(sos, detrended)
```

### Dashboard Usage (`dashboard.py` line 991-994)

Currently uses **Option A** (Goertzel reconstruction):
```python
component = detector.extract_cycle_component(
    close_prices,
    cycle_length,
    use_gdft=True  # ← Pure sine wave reconstruction
)
```

### Old Cycle Detector (`cycle_detector.py` lines 152-177)

Always uses **Option B** (Butterworth bandpass):
```python
def extract_cycle_component(self, prices, cycle_length):
    # Always uses Butterworth bandpass filter
    sos = signal.butter(4, [low_freq, high_freq], btype='band', ...)
    return signal.sosfiltfilt(sos, prices)
```

---

## Goertzel Reconstruction vs Butterworth Extraction

### Example: 352-bar cycle detected

**Goertzel Reconstruction** (`use_gdft=True`):
```
1. Measure amplitude = 150.0 (from Goertzel magnitude)
2. Measure phase = 45° (from Goertzel phase)
3. Draw perfect sine: 150 * sin(2π*t/352 + 45°)
```
Result: **Perfect smooth sine wave**

**Butterworth Bandpass** (`use_gdft=False`):
```
1. Design filter: pass frequencies 1/422 to 1/293 (±20% of 1/352)
2. Filter detrended data through bandpass
3. Result contains all frequencies in that band
```
Result: **Real cycle shape from actual data** (not necessarily sinusoidal)

### When to Use Each:

| Use Case | Better Method | Why |
|----------|--------------|-----|
| Simple visualization | Goertzel reconstruction | Clean, no artifacts |
| Forecasting | Goertzel reconstruction | Extends naturally |
| Detailed cycle analysis | Butterworth bandpass | Shows real waveform |
| Non-sinusoidal cycles | Butterworth bandpass | Preserves shape |
| Multiple nearby cycles | Butterworth bandpass | Captures all in band |

---

## Three-Stage Pipeline Diagram

```
┌─────────────────────────────────────────────────────────────┐
│ STAGE 1: DETECTION (Goertzel GDFT)                          │
├─────────────────────────────────────────────────────────────┤
│ Input:  Full detrended time series (1150 bars)              │
│ Method: Goertzel DFT at each frequency                      │
│ Domain: FREQUENCY                                            │
│ Output: Candidate cycles with period/amplitude/phase/power  │
│         (bartels = 0.0 placeholder)                          │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ STAGE 2: VALIDATION (Bartels Test)                          │
├─────────────────────────────────────────────────────────────┤
│ Input:  Windowed detrended data (last 3*period bars)        │
│ Method: Bartels statistic on differences                    │
│ Domain: TIME (windowed)                                      │
│ Output: Updated cycles with genuine scores                  │
│         (bartels = real score 0-100%)                        │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ STAGE 3: EXTRACTION (for visualization)                     │
├─────────────────────────────────────────────────────────────┤
│ Input:  Full detrended time series + cycle period           │
│                                                              │
│ Method A: Goertzel Reconstruction (use_gdft=True)           │
│   - Use period/amplitude/phase from Stage 1                 │
│   - Generate pure sine wave: A*sin(2πt/T + φ)               │
│   - Domain: TIME (reconstructed from frequency)             │
│                                                              │
│ Method B: Butterworth Bandpass (use_gdft=False)             │
│   - Design filter centered on 1/period                      │
│   - Apply to full detrended data                            │
│   - Domain: TIME (filtered)                                 │
│                                                              │
│ Output: Cycle waveform for blue lines on chart              │
└─────────────────────────────────────────────────────────────┘
```

---

## Common Misconceptions

### ❌ Misconception 1: "Bartels uses the same Goertzel calculation"
**Reality**: No! Bartels works on **time-domain differences** of **windowed data**, not Goertzel's frequency-domain analysis of full data.

### ❌ Misconception 2: "The blue lines come from Goertzel"
**Reality**: Depends on `use_gdft` flag:
- `True` → Yes, reconstructed from Goertzel amplitude/phase
- `False` → No, extracted via Butterworth bandpass filter

### ❌ Misconception 3: "All three stages use the same window"
**Reality**:
- Detection: **Full data** (1150 bars)
- Validation: **Windowed** (last ~1000 bars for 352-day cycle)
- Extraction: **Full data** (1150 bars)

### ❌ Misconception 4: "Butterworth and Goertzel give the same result"
**Reality**:
- Goertzel: Perfect sine wave
- Butterworth: Real filtered data (can be non-sinusoidal)

---

## Summary

Your implementation uses **three different signal processing techniques** optimized for their specific jobs:

1. **Goertzel GDFT** (Detection)
   - Frequency-domain analysis
   - Full dataset
   - Finds candidate cycles efficiently

2. **Bartels Test** (Validation)
   - Time-domain statistical test
   - Windowed data (recent cycles)
   - Filters spurious detections

3. **Butterworth Bandpass OR Goertzel Reconstruction** (Extraction)
   - Time-domain filtering OR frequency reconstruction
   - Full dataset
   - Creates visualizable waveform

**This is correct architecture!** Each technique is suited to its purpose. They're not redundant—they're complementary.

---

## Your Clarification is Correct ✅

> "The extracted cycle components for plotting (blue lines) come from a Butterworth band-pass around each cycle length, not from Goertzel or from the same window used in Bartels."

**Status**:
- ✅ TRUE in **old implementation** (`cycle_detector.py`)
- ⚠️ **Optional** in **current implementation** (`enhanced_cycle_detector.py`)
  - Dashboard currently uses `use_gdft=True` (Goertzel reconstruction)
  - But Butterworth bandpass is available with `use_gdft=False`

**Recommendation**:
- For **simple cycles** (near-sinusoidal): Use Goertzel reconstruction (`use_gdft=True`)
- For **complex cycles** (harmonics, non-sinusoidal): Use Butterworth bandpass (`use_gdft=False`)
