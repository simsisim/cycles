# Q-Spectrum User Guide

## Overview

Q-Spectrum is an advanced cycle validation methodology that adds **Walk Forward Analysis (WFA)** to prevent curve-fitting and improve trading reliability. Unlike classical spectrum analysis that uses all available data, Q-Spectrum splits your data into **training** and **validation** sets to test whether detected cycles actually forecast well on unseen data.

---

## What is Q-Spectrum?

**Q-Spectrum = Classical Spectrum + Walk Forward Analysis + Harmonic Validation + FSM**

### Key Features:

1. **Walk Forward Analysis (WFA)**
   - Splits data into training (e.g., 70%) and validation (30%) sets
   - Detects cycles on training data
   - Tests forecasting ability on validation data
   - Only keeps cycles that forecast well on unseen data

2. **Harmonic Validation**
   - Checks for overtones at 2x, 3x, 4x the base period
   - Real cycles should show harmonic patterns
   - Example: 50-bar cycle should have peaks at 100, 150, 200 bars

3. **FSM (Forecast Stock Memory)**
   - Measures cycle "life expectancy"
   - Counts how many recent complete cycles the pattern has been active
   - Higher FSM = cycle has been predictive for longer

---

## When to Use Q-Spectrum vs Enhanced Detector

### Use **Enhanced Detector (Classical Spectrum)** when:
- ✅ You want to see all detected cycles
- ✅ You're exploring what cycles exist in your data
- ✅ You want maximum cycle detection
- ✅ You'll manually validate cycles yourself

### Use **Q-Spectrum (Walk Forward Analysis)** when:
- ✅ You want cycles that **actually forecast** well
- ✅ You want to avoid curve-fitting
- ✅ You're selecting cycles for **trading**
- ✅ You want higher quality, fewer cycles
- ✅ You need confidence that cycles work out-of-sample

---

## Understanding Your Data Usage

### Current Implementation (Both Methods):

**When you use 1150 bars:**
- Enhanced Detector: Uses ALL 1150 bars for detection
- Q-Spectrum: Splits into training/validation

### Q-Spectrum Data Split Example (70/30):

```
Your 1150 bars:
├─ Training: 805 bars (70%)   → Detect cycles here
└─ Validation: 345 bars (30%)  → Test forecasting here
```

**Why this matters:**
- Training data: Find cycles
- Validation data: Prove cycles work on unseen data
- Cycles that only fit training data (curve-fitted) are filtered out

---

## How to Use Q-Spectrum in the Dashboard

### Step 1: Enable Q-Spectrum

In the sidebar, scroll to **"Q-Spectrum Validation (Advanced)"** section:

1. Check **"Enable Q-Spectrum (Walk Forward Analysis)"**
2. Configure parameters (see below)

### Step 2: Configure Parameters

#### **Training Split %** (50-80%, default 70%)
- **70%**: Balanced - enough training data, good validation
- **60%**: More validation data (stricter test)
- **80%**: More training data (easier test)

**Recommendation**: Start with 70%

With 1150 bars:
- 70% = 805 train, 345 validation
- 60% = 690 train, 460 validation
- 80% = 920 train, 230 validation

#### **Max Forecast Error %** (10-50%, default 25%)
- Lower = stricter filtering (only best forecasters)
- Higher = more lenient (allows more cycles)

**Recommendation**:
- 25% for balanced results
- 15-20% for very strict filtering
- 30-40% if you're getting too few cycles

#### **Harmonic Validation** (checkbox, default ON)
- Requires cycles to have overtones (2x, 3x, 4x periods)
- Real cycles typically show harmonic structure
- Turn OFF if you're getting no results

**Harmonic Tolerance %**: How close harmonics need to match (default 15%)

**Min Harmonics Required**: How many harmonics needed (default 1)

#### **Calculate FSM** (checkbox, default ON)
- Adds "life expectancy" metric
- Shows how long cycle has been active
- Higher FSM = more reliable

---

## Reading Q-Spectrum Results

### Success Message

**Q-Spectrum Mode:**
```
✅ Q-Spectrum (Walk Forward Analysis): 3 cycles validated
   (Training: 805 bars, Validation: 345 bars)

📊 WFA filtered 5 cycles
   (8 detected → 6 WFA passed → 3 harmonic confirmed)
```

**What this means:**
- 8 cycles found on training data
- 6 passed WFA (forecasted well on validation)
- 3 had harmonic confirmation (final result)

### Cycle Table Columns (Q-Spectrum Mode)

| Column | Meaning |
|--------|---------|
| **#** | Rank by Cycle Strength |
| **Length** | Cycle period in bars |
| **Amplitude** | Cycle magnitude |
| **Strength** | Amplitude/Length (influence per bar) |
| **WFA Score** | Forecast quality (0-100). Higher = better out-of-sample forecast |
| **Harmonics** | Number of overtones (2x, 3x, 4x) confirmed |
| **FSM** | How many recent cycles the pattern has been active |
| **Bartels (%)** | Statistical genuineness |
| **Phase (°)** | Current phase at data end |

### Understanding WFA Score

- **90-100**: Excellent forecasting ability
- **75-89**: Very good forecasting
- **60-74**: Good forecasting
- **50-59**: Moderate forecasting
- **Below 50**: Filtered out (doesn't forecast well)

### Understanding FSM

- **FSM = 5**: Cycle has been active for last 5 complete cycles
- **FSM = 10**: Cycle has been active for last 10 complete cycles
- **FSM = 0**: Cycle not recently active

**Higher FSM = more reliable, established cycle**

### Understanding Harmonics

- **0 harmonics**: No overtones found (filtered if validation enabled)
- **1 harmonic**: One overtone (2x, 3x, or 4x) confirmed
- **2+ harmonics**: Multiple overtones confirmed (very strong validation)

---

## Comparison: Enhanced vs Q-Spectrum

### Example Results:

**Enhanced Detector (Classical Spectrum):**
```
✅ Detected: 15 cycles
✅ Bartels filtered: 8 genuine cycles
✅ Top cycle: 50-bar, Bartels 65%
```

**Q-Spectrum (Walk Forward Analysis):**
```
✅ WFA validated: 5 cycles (10 filtered as curve-fitting)
✅ Harmonic confirmed: 3 cycles
✅ Top cycle: 50-bar, FSM=4, WFA score 78%, Harmonics=2
```

**Key Difference**: Q-Spectrum filters more aggressively, keeping only cycles that:
1. Forecast well on unseen data (WFA)
2. Have harmonic confirmation
3. Show recent activity (FSM)

**Result**: Fewer cycles, but higher quality for trading

---

## Best Practices

### 1. Data Window Size

Use **850-1500 bars** for best results:
- Too short (<850): Not enough data for validation
- Optimal (850-1500): Good balance
- Too long (>3000): Cycles may drift, wide peaks

### 2. Training/Validation Split

**Start with 70/30 split:**
- If too few cycles: Increase to 75% or 80%
- If too many cycles: Decrease to 60% or 65%

**Minimum validation**: Keep at least 200-300 bars for validation

### 3. Harmonic Validation

**Enable by default**, but turn OFF if:
- You detect very few cycles
- Your data shows regime changes
- You're analyzing very short-period cycles

### 4. Interpreting Results

**Trust Q-Spectrum when:**
- ✅ WFA Score > 70
- ✅ FSM ≥ 3
- ✅ Harmonics ≥ 1
- ✅ Bartels > 60%

**Be cautious when:**
- ⚠️ WFA Score 50-60
- ⚠️ FSM = 0-1
- ⚠️ Harmonics = 0

---

## Troubleshooting

### Problem: No cycles detected with Q-Spectrum

**Solutions:**
1. Increase **Training Split %** to 75-80%
2. Increase **Max Forecast Error %** to 35-40%
3. Disable **Harmonic Validation**
4. Use more data (aim for 1000-1500 bars)

### Problem: Too many cycles (not filtering enough)

**Solutions:**
1. Decrease **Max Forecast Error %** to 15-20%
2. Enable **Harmonic Validation**
3. Increase **Min Harmonics Required** to 2
4. Decrease **Training Split %** to 60%

### Problem: Cycles different from Enhanced Detector

**This is expected!** Q-Spectrum filters out cycles that:
- Work in-sample but fail out-of-sample (curve-fitting)
- Don't have harmonic structure
- Haven't been recently active

**This is the point of Q-Spectrum** - higher quality, not higher quantity.

### Problem: WFA Scores all low (<60)

**Possible causes:**
1. Market regime changed between training/validation
2. Cycles are drifting (not stable)
3. No genuine cycles in data (just noise)

**Solutions:**
1. Use shorter data window (850-1200 bars)
2. Try different date ranges
3. Accept that these cycles may not be tradeable

---

## Technical Details

### Walk Forward Analysis Algorithm

```python
1. Split data: 70% training, 30% validation
2. Detect cycles on training data (805 bars)
3. For each cycle:
   a. Fit sine wave to training data
   b. Forecast on validation data (345 bars)
   c. Calculate RMSE between forecast and actual
   d. Convert to WFA Score: 100 - error%
4. Keep cycles with WFA Score > threshold
```

### Harmonic Validation Algorithm

```python
For each cycle with period P:
1. Look for cycles at 2×P, 3×P, 4×P
2. Allow 15% tolerance for matching
3. Count confirmed harmonics
4. Keep cycles with harmonics ≥ minimum required
```

### FSM Calculation Algorithm

```python
For each cycle with period P:
1. Look back up to 10 complete cycles
2. For each recent cycle:
   a. Extract data segment (length P)
   b. Calculate correlation with expected sine
   c. If correlation > 0.5, count as active
3. FSM = consecutive active cycles from most recent
```

---

## Quick Start Guide

### For First-Time Users:

1. **Start with Enhanced Detector**
   - Understand what cycles exist
   - See full spectrum

2. **Enable Q-Spectrum with defaults**
   - Training Split: 70%
   - Max Error: 25%
   - Harmonic Validation: ON
   - FSM: ON

3. **Compare Results**
   - Look at cycle count difference
   - Check WFA Scores
   - Verify harmonics

4. **Select Cycles for Trading**
   - WFA Score > 70
   - FSM ≥ 3
   - Harmonics ≥ 1

### For Advanced Users:

1. **Experiment with splits**
   - Try 60%, 70%, 80%
   - See how results change

2. **Tune error threshold**
   - Start at 25%
   - Adjust based on results

3. **Analyze FSM trends**
   - Look for FSM > 5 (very established)
   - Check FSM details in cycle data

4. **Harmonic analysis**
   - Require more harmonics (min=2)
   - Tighten tolerance (10%)

---

## Comparison Table

| Feature | Enhanced Detector | Q-Spectrum |
|---------|------------------|------------|
| **Data Usage** | All 1150 bars | Split: 805 train / 345 validation |
| **Cycle Count** | More cycles (8-15) | Fewer cycles (3-7) |
| **Validation** | Bartels + Autocorr | Bartels + WFA + Harmonics + FSM |
| **Curve-Fitting Risk** | Higher | Lower |
| **Trading Reliability** | Medium | Higher |
| **Good For** | Exploration | Trading decisions |
| **Computation Time** | Fast | Moderate |

---

## FAQ

### Q: Should I always use Q-Spectrum?

**A:** Not necessarily. Use Enhanced Detector for exploration, Q-Spectrum for trading.

### Q: Why do I get fewer cycles with Q-Spectrum?

**A:** That's the goal! Q-Spectrum filters out cycles that don't forecast well. Fewer but higher quality.

### Q: Can I use both methods?

**A:** Yes! Toggle between them in the dashboard. Compare results.

### Q: What if Q-Spectrum finds zero cycles?

**A:** Your data may not have stable, forecasting cycles. Try:
- Relaxing parameters
- Using Enhanced Detector
- Accepting that the market may not be cyclical in this period

### Q: How do I know which training split to use?

**A:** Start with 70%. Adjust based on:
- Not enough cycles → increase to 75-80%
- Too many cycles → decrease to 60-65%
- Very long data → decrease to 60%

### Q: What's a good WFA Score?

**A:**
- 70+: Good for trading
- 80+: Very good
- 90+: Excellent
- <60: Questionable

### Q: Should I trade all cycles with WFA > 70?

**A:** Consider all factors:
- WFA Score > 70
- FSM ≥ 3
- Harmonics ≥ 1
- Bartels > 60%
- Make sense in market context

---

## Summary

**Q-Spectrum provides:**
- ✅ Out-of-sample validation (WFA)
- ✅ Harmonic confirmation
- ✅ Cycle life expectancy (FSM)
- ✅ Reduced curve-fitting risk
- ✅ Higher quality cycles for trading

**Trade-offs:**
- ⚠️ Fewer cycles detected
- ⚠️ More computation time
- ⚠️ Requires more data

**Best used when:**
- You want cycles for trading (not just analysis)
- You have 1000+ bars of data
- You want to avoid curve-fitted cycles
- You value quality over quantity

**Start with Enhanced Detector, graduate to Q-Spectrum for trading!**
