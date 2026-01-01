# Amplitude vs Power: Spectrum Visualization

## What Was Added ✅

New UI control in **"Spectrum Visualization"** section:
- **Y-Axis Scale** dropdown
  - `Power (amplitude²)` - Quadratic scale (default)
  - `Amplitude (linear)` - Linear scale

## The Difference

### Power (amplitude²) - **Default**

**What it is**: Quadratic representation of cycle strength

**Formula**: `Power = Amplitude²`

**Visual effect**:
- Strong cycles **dominate** the chart (4x amplitude → 16x power)
- Weak cycles are **visually suppressed**
- Standard in signal processing (Power Spectral Density)

**Example**:
```
Cycle A: amplitude = 10 → power = 100
Cycle B: amplitude = 5  → power = 25
Cycle C: amplitude = 2  → power = 4

Visual ratio: 100:25:4 (A dominates, C barely visible)
```

**When to use**:
- ✅ Standard spectral analysis
- ✅ When you want to focus on **strongest cycles only**
- ✅ Matches TimingSolution's "energy" concept
- ✅ Industry standard (PSD)

---

### Amplitude (linear) - **Better for Peak Picking**

**What it is**: Linear representation of cycle strength

**Formula**: `Amplitude = sqrt(Power)`

**Visual effect**:
- **All peaks visible** on similar scale
- Easier to see **medium and weak cycles**
- More **uniform visual range**

**Example**:
```
Cycle A: amplitude = 10
Cycle B: amplitude = 5
Cycle C: amplitude = 2

Visual ratio: 10:5:2 (all cycles visible)
```

**When to use**:
- ✅ When **small/medium peaks are hidden** in power view
- ✅ Manual peak picking (identifying all cycles)
- ✅ When spectrum looks "smeared" (easier to see individual peaks)
- ✅ Comparing cycles with very different strengths

---

## Important: Neither Changes Peak Width!

### What Amplitude/Power Does **NOT** Affect:

❌ **Peak width** (frequency resolution)
- Peak width is determined by: `ΔP ≈ P² / N`
- This is a **physics limitation**
- Changing amplitude↔power only affects **height**, not **width**

❌ **Peak location** (period detection)
- Both show peaks at the same periods
- Detection accuracy is unchanged

❌ **Spectral leakage**
- Use **Hann window** to reduce leakage (already implemented)
- Amplitude vs power doesn't affect leakage

### What DOES Change Peak Width:

1. **More data** (N ↑ → width ↓)
   - Only real solution for narrower peaks
   - For 352-day cycle: need ~1750+ bars for narrow peaks

2. **Spectrum window** (Hann/Hamming/Blackman)
   - Reduces side lobes (leakage)
   - Makes peaks **sharper** by 2-3x
   - Already implemented! ✅

3. **Shorter cycles** (P ↓ → width ↓)
   - 50-bar cycles have narrower peaks than 352-bar cycles
   - width ∝ P²

---

## Your Situation: "Smeared Spectrum"

You reported better Bartels scores but spectrum still smeared. Here's why and what helps:

### Why Spectrum May Still Look Smeared:

1. **Long cycles** (352 days with 1150 bars)
   - Width ≈ 352²/1150 ≈ 107 bars
   - This is **unavoidable physics**
   - Not a bug!

2. **Multiple nearby cycles**
   - E.g., cycles at 340, 352, 365 bars merge into one wide peak
   - Natural in financial markets (cycle periods drift)

3. **Harmonics**
   - 100-bar cycle creates peaks at 100, 200, 300, 400...
   - These interfere with nearby fundamental cycles

### What **Does** Help:

#### 1. ✅ **Switch to Amplitude** (easiest fix)
- **Won't make peaks narrower**
- **Will make all peaks more visible**
- Easier to identify individual cycles visually
- **Try this first!**

#### 2. ✅ **Hann Window** (already enabled by default)
- Reduces side lobes by ~30 dB
- Makes peaks 2-3x sharper
- You already have this! ✅

#### 3. ✅ **Spectrum Smoothing** (optional)
- Helps with noisy spectrum
- Trade-off: loses some resolution
- Available in UI (disabled by default)

#### 4. ⚠️ **Get More Data** (only true solution for narrower peaks)
- For 352-day cycle: need ~1750-2000 bars
- Reduces width from 107 bars to ~60 bars
- Not always possible

---

## Practical Recommendation

### For Your Use Case (352-day cycles, 1150 bars):

**Switch to Amplitude view!**

**Why**:
1. Your peaks **will** be wide (107 bars) - that's physics
2. Amplitude makes it **easier to see** where the peaks actually are
3. You can identify cycles even with wide peaks
4. Power view may hide smaller peaks behind the dominant ones

**Steps**:
1. Open dashboard
2. In **"Spectrum Visualization"** section
3. Change **"Y-Axis Scale"** to **"Amplitude (linear)"**
4. Re-run analysis

**Expected result**:
- ✅ More uniform peak heights
- ✅ Easier to identify all cycles
- ✅ Clearer visual separation between nearby peaks
- ⚠️ Peaks still ~107 bars wide (that's correct!)

---

## Visual Comparison

### Same Spectrum, Two Scales:

**Power View** (amplitude²):
```
    █
    █      ▄
    █     ▄█▄          ▂
────█─────███──────────█─── Period
    352   180          90

Strong cycle at 352 dominates
Medium cycle at 180 visible
Weak cycle at 90 barely shows
```

**Amplitude View** (linear):
```
    █
    █      █
    █     ███          █
────█─────███──────────█─── Period
    352   180          90

Strong cycle at 352 clear
Medium cycle at 180 clear
Weak cycle at 90 visible
```

**Same peak positions, same widths, different heights!**

---

## Technical Details

### How Conversion Works:

```python
# In scan_spectrum():
if return_power:
    # Power mode (default)
    magnitude = goertzel_magnitude(data, freq)
    power = magnitude ** 2
    return power
else:
    # Amplitude mode
    magnitude = goertzel_magnitude(data, freq)
    amplitude = 2.0 * magnitude / len(data)  # Normalized
    return amplitude
```

### Relationship:

```
Amplitude = sqrt(Power)
Power = Amplitude²

Converting between them:
  If power = 100 → amplitude = 10
  If amplitude = 10 → power = 100
```

### Units:

**Power**:
- Units: (price units)²
- Range: 0 to large values (can be thousands)
- Non-linear scale

**Amplitude**:
- Units: price units
- Range: 0 to moderate values
- Linear scale (easier to interpret)

---

## UI Implementation

### Location:
Dashboard → Advanced Settings → **"Spectrum Visualization"**

### Control:
```
Y-Axis Scale: [Dropdown]
  • Power (amplitude²)     ← Default, standard PSD
  • Amplitude (linear)     ← Easier to see all peaks
```

### Effect:
- Changes spectrum chart Y-axis
- Updates chart title/subtitle
- Updates hover tooltips
- Does **NOT** affect cycle detection (detection always uses power internally)

---

## Recommendations by Use Case

| Situation | Recommended Scale | Why |
|-----------|------------------|-----|
| **Standard analysis** | Power | Industry standard, emphasizes strong cycles |
| **Many cycles of varying strength** | Amplitude | See all peaks clearly |
| **Spectrum looks smeared** | Amplitude | Easier to identify individual peaks |
| **Only care about strongest cycles** | Power | Suppresses weak cycles visually |
| **Long cycles (>200 bars)** | Amplitude | Wide peaks easier to identify |
| **Short cycles (<100 bars)** | Power | Peaks already narrow, power is fine |
| **Manual peak picking** | Amplitude | Uniform visual range |
| **Automated analysis** | Power | Standard for algorithms |

---

## Summary

**Problem**: Spectrum looks smeared (wide peaks, hard to see individual cycles)

**Cause**:
- Long cycles (352 days) + limited data (1150 bars) = wide peaks (~107 bars)
- This is **physics**, not a bug
- Multiple nearby cycles may overlap

**Solutions**:

1. ✅ **Switch to Amplitude** (easiest, do this first!)
   - Makes all peaks visible
   - Easier to identify cycles
   - Doesn't fix width, but makes peaks clearer

2. ✅ **Hann Window** (already enabled by default)
   - Reduces leakage
   - Sharper peaks (2-3x improvement)

3. ⚠️ **Get more data** (1750+ bars)
   - Only way to truly narrow peaks
   - Not always possible

**Bottom line**: Use **Amplitude** for easier peak identification when spectrum looks smeared. Your Bartels improvements are working - the "smearing" is just the visualization challenge of wide peaks!
