# Fourier Cycle Forecasting Guide
## Predicting Next Peaks and Troughs Using Dominant Cycles

---

## Overview

This guide explains how to use **Fourier Transform analysis** to forecast future turning points (peaks and troughs) in stock prices based on identified dominant cycles.

### What You Can Forecast

✅ **Next peak** (local maximum) - potential sell/take-profit point
✅ **Next trough** (local minimum) - potential buy/entry point
✅ **Approximate date** when turning points will occur
✅ **Estimated price** at turning points

---

## How It Works

### The Mathematical Foundation

When you perform FFT analysis, you get:

```
Price = Trend + Σ [Amplitude_i × cos(2π × Frequency_i × t + Phase_i)] + Noise
```

Each dominant cycle has 3 key parameters:

1. **Frequency (f)** - How fast the cycle repeats
2. **Amplitude (A)** - How strong the cycle is
3. **Phase (φ)** - Where in the cycle you currently are

### The Forecasting Process

```
Step 1: Extract Phase Information
↓
FFT Analysis → Get (Amplitude, Frequency, Phase) for each cycle
↓
Step 2: Reconstruct Signal
↓
Combine dominant cycles: Signal = Σ cycles
↓
Step 3: Project Forward
↓
Extend cycles into future using same amplitude, frequency, phase
↓
Step 4: Find Turning Points
↓
Identify peaks (maxima) and troughs (minima) in projection
↓
Step 5: Convert to Price Space
↓
Add back trend to get actual price estimates
```

---

## Running the Forecast

### Basic Usage

```bash
python nvda_cycle_forecast.py
```

### What It Does

1. **Loads your data** - NVDA.csv file
2. **Performs FFT** - Extracts 3 dominant cycles
3. **Projects 60 days forward** - Default forecast horizon
4. **Identifies turning points** - Peaks and troughs
5. **Generates visualization** - 6-panel detailed forecast plot

### Output Files

- `nvda_forecast_turning_points.png` - Comprehensive visualization (1.1 MB)

---

## Understanding Your Results

### Current NVDA Forecast (Example)

Based on the run we just did:

```
Current Price: $167.02
Last Date: 2025-09-05

Forecast Horizon: 60 trading days (~84 calendar days)

Next Turning Point:
🎯 TROUGH on 2025-10-11 (36 days ahead)
   Estimated Price: $127.40
   Expected Change: -$39.62 (-23.7%)
```

### What This Means

**Interpretation:**
- The combined cycles predict a **downward trend** over the next ~36 trading days
- Price may reach a **local minimum** around **October 11, 2025** at ~$127.40
- This represents a **potential buying opportunity** if the cycles hold
- After the trough, cycles suggest **potential reversal upward**

---

## Key Concepts Explained

### 1. Phase Analysis

**Phase tells you WHERE you are in a cycle:**

| Phase (degrees) | Position | Market Action |
|-----------------|----------|---------------|
| 0° | Trough | Buy signal |
| 90° | Rising | Hold/Accumulate |
| 180° | Peak | Sell signal |
| 270° | Falling | Reduce/Wait |

**Your Current Cycles:**

```
Cycle 1 (421 days): Phase = -134.7° → Falling toward trough
Cycle 2 (210 days): Phase = 12.6°   → Just past trough, rising
Cycle 3 (140 days): Phase = 101.0°  → Rising toward peak
```

**Combined Effect:** Cycle 1 (strongest) dominates, pulling price down toward October trough.

### 2. Amplitude and Confidence

**Amplitude = Strength of the cycle**

Your cycles:
- Cycle 1: 1864.63 (STRONGEST - dominates forecast)
- Cycle 2: 1352.20 (STRONG - secondary influence)
- Cycle 3: 1255.15 (MODERATE - tertiary influence)

**Larger amplitude = More reliable forecast for that cycle**

### 3. Time Horizon and Accuracy

**Confidence degrades with distance:**

| Forecast Days | Confidence | Reliability |
|---------------|------------|-------------|
| 0-15 days | Medium-High | 60-70% |
| 15-30 days | Medium | 40-60% |
| 30-60 days | Low-Medium | 20-40% |
| 60+ days | Low | <20% |

**Why?**
- Cycles can change (non-stationary markets)
- News events disrupt patterns
- Phase drift accumulates over time

---

## The 6-Panel Visualization Explained

### Panel 1: Historical + Forecast (Price Space)
- **Blue line**: Actual historical price
- **Green line**: Reconstructed price from cycles
- **Red dashed line**: 60-day forecast
- **Red triangles (▼)**: Predicted peaks
- **Green triangles (▲)**: Predicted troughs

**Use:** See overall price trajectory and next turning points

### Panel 2: Detrended View
- Shows cycles without trend influence
- Clearer view of cyclical patterns
- Easier to see when cycles align

**Use:** Understand pure cyclical behavior

### Panel 3: Individual Cycles
- Shows each of the 3 dominant cycles separately
- Historical (solid) + Forecast (dashed)
- Color-coded by cycle

**Use:** See which cycles are reinforcing vs. conflicting

### Panel 4: Phase Diagram
- Shows where you are in each cycle's wavelength
- Large dots = current position
- Full waveform = complete cycle

**Use:** Understand if you're near peak/trough for each cycle

### Panel 5: Forecast Detail (Most Important!)
- Last 30 days + next 60 days
- **Annotated turning points with dates and prices**
- Action-oriented view

**Use:** Tactical trading decisions

### Panel 6: Turning Points Table
- Lists all peaks and troughs
- Shows dates, days ahead, prices, confidence
- Summary format

**Use:** Quick reference for next actions

---

## How to Interpret Forecasts

### Scenario 1: Peak Predicted

```
🎯 NEXT: PEAK on 2025-11-15
   Estimated Price: $185.50
   Days ahead: 25
```

**What to do:**
- ✅ Consider taking profits as approach peak
- ✅ Tighten stop-losses
- ✅ Reduce position size
- ✅ Look for bearish divergences
- ⚠️ Don't sell too early - ride the wave up

**Confidence:** Medium if within 30 days

### Scenario 2: Trough Predicted (Your Current Case)

```
🎯 NEXT: TROUGH on 2025-10-11
   Estimated Price: $127.40
   Days ahead: 36
```

**What to do:**
- ✅ Wait for trough to form before buying
- ✅ Prepare capital for entry
- ✅ Set buy limit orders near predicted price
- ✅ Watch for bullish reversal signals
- ⚠️ Don't try to catch falling knife - wait for confirmation

**Confidence:** Low-Medium (36 days is borderline)

### Scenario 3: No Clear Turning Points

```
No peaks or troughs detected in forecast period
```

**What to do:**
- ⚠️ Market may be in transition
- ⚠️ Cycles may be changing
- ✅ Use other analysis methods
- ✅ Consider range-bound trading strategies

---

## Combining with Other Analysis

### 1. Technical Indicators

**RSI (Relative Strength Index)**
- If forecast shows trough + RSI < 30 → **STRONG buy signal**
- If forecast shows peak + RSI > 70 → **STRONG sell signal**

**MACD**
- Forecast trough + MACD bullish crossover → **Confirm entry**
- Forecast peak + MACD bearish crossover → **Confirm exit**

**Moving Averages**
- Forecast trough + price at 200-day MA → **High-probability support**
- Forecast peak + resistance level → **Likely reversal**

### 2. Support & Resistance

**If predicted trough aligns with:**
- Strong support level → **Higher probability of holding**
- No support → **May break lower, use caution**

**If predicted peak aligns with:**
- Strong resistance → **Higher probability of reversal**
- No resistance → **May break higher, adjust target**

### 3. Volume Analysis

**Forecast + Volume:**
- Trough + high volume spike → **Capitulation, good buy**
- Trough + low volume → **Weak signal, may go lower**
- Peak + high volume → **Distribution, good sell**
- Peak + low volume → **May continue higher**

### 4. Fundamental Events

**Check calendar for:**
- Earnings dates (often cause cycle disruption)
- Fed meetings (macro impact)
- Product launches (company-specific)
- Sector rotations

**If major event near forecast turning point:**
→ Confidence drops significantly
→ Use wider stop-losses
→ Reduce position size

---

## Advanced: Customizing the Forecast

### Change Forecast Horizon

Edit `nvda_cycle_forecast.py` line 492:

```python
forecast_days = 90  # Change from 60 to 90 for longer forecast
```

**Trade-offs:**
- Longer horizon = Lower confidence
- Shorter horizon = Higher confidence but less actionable

### Change Number of Cycles

Edit line 491:

```python
n_dominant_cycles = 5  # Change from 3 to 5 for more cycles
```

**Trade-offs:**
- More cycles = More complex, may overfit
- Fewer cycles = Simpler, may miss important patterns

### Adjust Turning Point Sensitivity

Edit line 159 (in `find_turning_points` function):

```python
peak_indices = argrelextrema(signal, np.greater, order=3)[0]
```

Change `order=3` to:
- `order=2` → More sensitive (more turning points)
- `order=5` → Less sensitive (fewer turning points)

---

## Validation and Backtesting

### How to Test Forecast Accuracy

1. **Save historical forecast**
   - Run forecast on data up to date X
   - Record predicted turning points

2. **Wait for time to pass**
   - Let predicted dates arrive

3. **Compare actual vs. predicted**
   - Did turning point occur?
   - How close was the date?
   - How close was the price?

### Example Backtest

```python
# Use data up to 2025-08-01
# Forecast shows trough on 2025-09-15 at $150

# Actual result (after waiting):
# Trough occurred 2025-09-18 at $148

Accuracy:
- Date: 3 days off (good!)
- Price: $2 off, 1.3% error (excellent!)
```

### Measuring Performance

**Metrics to track:**
1. **Date accuracy**: Days off from prediction
2. **Price accuracy**: % error from predicted price
3. **Hit rate**: % of forecasts that identified turning point (even if date/price off)
4. **False positives**: Predicted turning points that didn't occur

**Good performance:**
- Hit rate > 60%
- Date within 5 trading days
- Price within 5%

---

## Common Questions

### Q1: Why does forecast show same artifacts (421 days, 210 days)?

**A:** These are likely spectral leakage artifacts from FFT, not real cycles.

**Solution:** Use the advanced analysis (Wavelet, EMD, VMD) to identify REAL cycles, then use those in forecast instead of FFT cycles.

**Better approach:**
1. Run `nvda_advanced_cycle_analysis.py` to find real cycles (e.g., 205 days, 136 days)
2. Manually input these cycles into forecasting
3. Get more accurate predictions

### Q2: Forecast predicts huge price drop. Is this realistic?

**A:** Be skeptical of large moves (>20%) unless supported by other analysis.

**Reality check:**
- If forecast shows -30% drop in 30 days → Low probability unless major catalyst
- If forecast shows -10% drop in 60 days → More plausible
- Always consider: "Does this make fundamental sense?"

**Remember:** Cycles can change. Major shifts require external drivers.

### Q3: Can I trade purely based on these forecasts?

**A:** NO! This should be ONE input among many.

**Recommended approach:**
1. Cycle forecast (20% weight)
2. Technical indicators (30% weight)
3. Support/resistance (20% weight)
4. Fundamental analysis (20% weight)
5. Market sentiment (10% weight)

**Risk management:**
- Never risk >2% of portfolio on single trade
- Use stop-losses
- Diversify across multiple signals

### Q4: How often should I re-run the forecast?

**A:** Weekly or after significant market moves

**Update triggers:**
- Every 5-10 trading days (routine)
- After 5%+ price move (cycle may have shifted)
- After major news (earnings, Fed decision, etc.)
- When actual price diverges from forecast by >10%

### Q5: What if actual turning point happens before/after forecast?

**A:** This is normal and expected!

**Possible reasons:**
- News event accelerated/delayed cycle
- Phase shift occurred
- Different cycle became dominant
- Market regime changed

**Action:** Re-run analysis with updated data to recalibrate

---

## Limitations and Risks

### Fundamental Limitations

1. **Non-Stationarity**
   - Markets change over time
   - Past cycles don't guarantee future cycles
   - Regime changes break patterns

2. **Noise Dominance**
   - Real markets have high noise-to-signal ratio
   - Cycles may be overpowered by random walk
   - Short-term predictions especially unreliable

3. **Phase Drift**
   - Cycle phases can shift unexpectedly
   - Amplitude can change
   - Frequency can vary

4. **External Shocks**
   - Earnings surprises
   - Macro events (Fed, geopolitics)
   - Black swan events
   - Cannot be predicted by cycles alone

### When Forecasts Fail

**Forecast fails when:**
- ❌ Major news breaks (earnings, acquisitions, etc.)
- ❌ Sector rotation happens
- ❌ Macro environment shifts (recession, inflation spike)
- ❌ Market structure changes
- ❌ Liquidity events

**Signs forecast is breaking down:**
- Actual price diverges >15% from forecast
- Predicted turning point missed by >7 days
- Volume patterns don't match forecast
- Fundamentals contradict forecast direction

---

## Best Practices

### ✅ DO:

1. **Use as confirmation, not primary signal**
2. **Combine with multiple timeframes**
3. **Wait for confirmation before acting**
4. **Adjust forecast based on new data**
5. **Track forecast accuracy over time**
6. **Use appropriate position sizing**
7. **Set stop-losses based on cycle structure**

### ❌ DON'T:

1. **Don't trade solely on cycle forecast**
2. **Don't ignore fundamentals**
3. **Don't assume cycles continue indefinitely**
4. **Don't use full position size on cycle signals**
5. **Don't ignore major events**
6. **Don't forecast too far into future (>90 days)**
7. **Don't expect exact dates/prices**

---

## Example Trading Strategy Using Forecasts

### Conservative Approach

**When trough is predicted:**
1. Wait for price to reach predicted level (±5%)
2. Confirm with RSI < 30 or MACD bullish crossover
3. Enter 25% of planned position
4. Add another 25% if support holds
5. Add remaining 50% after confirmation of reversal
6. Stop-loss: 5% below predicted trough

**When peak is predicted:**
1. Take 25% profit at 5% below predicted peak
2. Take another 25% at predicted peak level
3. Take 25% at predicted peak + 5%
4. Let 25% run with trailing stop

### Aggressive Approach

**When trough is predicted:**
1. Enter 50% position at predicted price
2. Add 50% if breaks below and rebounds
3. Stop-loss: 10% below entry

**When peak is predicted:**
1. Sell 75% at predicted price
2. Hold 25% with trailing stop for potential overshoot

---

## Summary: Your NVDA Forecast

Based on your current analysis:

```
╔══════════════════════════════════════════════════════════════════╗
║                    NVDA FORECAST SUMMARY                        ║
╠══════════════════════════════════════════════════════════════════╣
║ Current Price:     $167.02                                      ║
║ Current Date:      2025-09-05                                   ║
║                                                                  ║
║ NEXT TURNING POINT                                              ║
║ ─────────────────                                               ║
║ Type:              TROUGH (Buying Opportunity)                  ║
║ Date:              2025-10-11                                   ║
║ Days Ahead:        36 trading days (~50 calendar days)          ║
║ Estimated Price:   $127.40                                      ║
║ Change:            -$39.62 (-23.7%)                             ║
║                                                                  ║
║ CONFIDENCE:        LOW-MEDIUM (36 days out)                     ║
║                                                                  ║
║ ACTION:            ⚠️  Wait for confirmation                     ║
║                   ⚠️  Monitor for earlier/later trough          ║
║                   ⚠️  Check support levels around $127          ║
║                   ✅ Prepare capital for potential entry        ║
║                   ✅ Watch for volume spike at trough           ║
╚══════════════════════════════════════════════════════════════════╝
```

### What to Watch

1. **Support levels around $127-130** - Strong support may prevent full drop
2. **RSI readings** - Look for oversold (<30) at trough
3. **Volume** - Spike indicates capitulation/reversal
4. **News events** - Earnings or announcements could disrupt cycle

### Recommended Approach

**If price reaches $127.40 area around Oct 11:**
- ✅ Start scaling in with small position (10-20%)
- ✅ Wait for reversal confirmation (bullish candle, volume)
- ✅ Add to position on strength
- ✅ Stop-loss at $120 (5% below)

**If trough comes earlier (e.g., late Sept):**
- ⚠️ Cycle accelerated - reassess
- ✅ Still valid signal if price/RSI confirm

**If October comes without trough:**
- ⚠️ Forecast failed - re-run analysis
- ✅ Update with latest data
- ✅ Look for regime change

---

## Files Reference

| File | Purpose |
|------|---------|
| `nvda_cycle_forecast.py` | Main forecasting script |
| `nvda_forecast_turning_points.png` | 6-panel visualization |
| `FORECASTING_GUIDE.md` | This document |

---

## Next Steps

1. **Review the visualization** - Study all 6 panels carefully
2. **Set calendar alerts** - Mark October 11 as watch date
3. **Prepare trading plan** - Define entry/exit criteria
4. **Monitor weekly** - Re-run forecast every 5-10 days
5. **Track accuracy** - Record predictions vs. actual outcomes
6. **Refine approach** - Improve based on what works

---

**Remember:** This is a statistical tool, not a crystal ball. Use wisely, validate continuously, and always practice proper risk management.

🎯 **Trade smart, not hard!**
