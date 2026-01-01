# NVDA Detailed Cycle Comparison - Visualization Guide

## Overview

The detailed cycle comparison visualizations provide an in-depth analysis of how the detrended price relates to each individual cycle detected in the data.

## Files Generated

### 3-Month Forecast Analysis:
**File:** `nvda_detailed_cycle_comparison_3month.png`

- **Data Window:** Last 250 days
- **Active Cycles:** 5 (125d, 83d, 62d, 50d, 31d)
- **Purpose:** Show short-term cycle behavior

### 6-Month Forecast Analysis:
**File:** `nvda_detailed_cycle_comparison_6month.png`

- **Data Window:** Last 450 days
- **Active Cycles:** 2 (225d, 150d)
- **Purpose:** Show longer-term cycle structure

## Visualization Structure

Each detailed comparison image contains multiple rows of analysis:

### Row 1: Overview (3 panels)

#### Panel 1: Original Price with Trend
```
What it shows:
- Actual NVDA closing prices (blue line)
- Linear trend line (red dashed)
- Shaded area = detrended component

Why it matters:
- Shows the upward/downward bias removed by detrending
- The shaded area is what remains after removing trend
- This is what the cycles are trying to model
```

#### Panel 2: Detrended Price Only
```
What it shows:
- Pure detrended price (green line)
- Zero baseline (black horizontal line)
- Oscillations around zero

Statistics box shows:
- Mean (should be near 0)
- Standard deviation (volatility)
- Min/Max range

Why it matters:
- This is the "pure cycle" component
- Positive values = above trend
- Negative values = below trend
- Shows the cyclical nature without trend bias
```

#### Panel 3: Combined Cycles vs Actual
```
What it shows:
- Actual detrended price (gray line)
- Combined reconstruction from all active cycles (red line)
- Correlation coefficient (R)
- RMSE (root mean square error)

Why it matters:
- R close to 1.0 = excellent fit
- R > 0.7 = good fit
- Lower RMSE = better accuracy
- Shows how well the cycles explain the price movement
```

### Rows 2+: Individual Cycle Analysis (3 panels per cycle)

Each active cycle gets its own row with 3 detailed panels:

#### Panel 1: Reconstructed Cycle vs Actual Detrended
```
What it shows:
- Actual detrended price (gray background)
- This cycle's reconstructed signal (colored line)
- Zero baseline

Stats box shows:
- Period (in days)
- Amplitude (strength)
- Persistence (% active)
- Phase Correlation

Why it matters:
- Shows this cycle's contribution to overall price movement
- Can see when the cycle aligns well with actual prices
- Color-coded by cycle for easy identification
```

#### Panel 2: Bandpass Filtered vs Theoretical
```
What it shows:
- Extracted cycle via bandpass filter (dark green)
- Theoretical pure sinusoidal wave (colored dashed)
- Green shaded areas = when cycle is ACTIVE
- White areas = when cycle is INACTIVE

Why it matters:
- This is the CYCLE HIGHLIGHTER method
- When lines match closely = cycle is active
- When they diverge = cycle is inactive
- Green shading shows validated active periods
- This is how we determine if a cycle is currently relevant
```

#### Panel 3: Activity Score Over Time
```
What it shows:
- Rolling correlation score (purple line)
- Activity threshold line (red dashed at 0.5)
- Green shaded = ACTIVE periods (correlation > 0.5)
- Red shaded = INACTIVE periods (correlation < 0.5)

Stats box shows:
- Overall Persistence (% of entire period)
- Recent Persistence (% of last 30%)
- Currently Active (YES/NO)

Why it matters:
- Shows WHEN the cycle has been driving prices
- Recent persistence > Overall = cycle strengthening
- Recent persistence < Overall = cycle weakening
- Currently Active = YES means we should use this for forecasting
- Currently Active = NO means we should EXCLUDE it
```

## How to Read the Visualizations

### Step-by-Step Interpretation:

#### 1. Start with Row 1, Panel 3 (Combined Fit)
```
Look at the correlation coefficient:
- R > 0.80 = Excellent (cycles explain most movement)
- R > 0.60 = Good (cycles capture major swings)
- R < 0.50 = Poor (cycles may not be reliable)

Example:
"Combined Cycles vs Actual (R=0.842)"
→ Cycles explain 84% of variance
→ Good signal quality
```

#### 2. Review Each Individual Cycle
For each cycle row:

**Panel 1 - Visual Match:**
- Does the colored line track the gray detrended price?
- Large divergences = poor fit for that cycle

**Panel 2 - Activity Validation:**
- How much green shading (active periods)?
- Is the recent period (right side) shaded green?
- Do the two lines match closely during green periods?

**Panel 3 - Persistence:**
- Is "Currently Active" = YES?
- Is Recent Persistence > 50%?
- Is the right-most section above the red threshold line?

#### 3. Prioritize Cycles
Rank cycles by reliability:

**Highest Priority (use for forecast):**
```
✓ Currently Active = YES
✓ Recent Persistence > 70%
✓ Phase Correlation > 0.7
✓ Activity score is HIGH in recent data
```

**Medium Priority (use with caution):**
```
✓ Currently Active = YES
✓ Recent Persistence 50-70%
✓ Phase Correlation 0.5-0.7
```

**Low Priority (exclude from forecast):**
```
✗ Currently Active = NO
✗ Recent Persistence < 50%
✗ Phase Correlation < 0.5
```

## Real Examples from NVDA Data

### 3-Month Forecast (5 Active Cycles)

**Cycle 1: 125 days**
```
✓ Persistence: 100%
✓ Correlation: 0.86 (excellent)
✓ Currently Active: YES

Interpretation:
- This is a strong, reliable cycle
- Has been consistently active
- Primary driver for medium-term swings
- High confidence for 3-month forecast
```

**Cycle 5: 31 days**
```
✓ Persistence: 100%
✓ Correlation: 0.87 (excellent)
✓ Currently Active: YES

Interpretation:
- Short cycle, captures quick swings
- Good for tactical trading
- May be too short for 3-month strategic forecast
- Useful for timing entries/exits
```

### 6-Month Forecast (2 Active Cycles)

**Cycle 1: 225 days**
```
✓ Persistence: 100%
✓ Correlation: 0.75 (good)
✓ Currently Active: YES

Interpretation:
- Long structural cycle
- Defines major trend changes
- Key driver for 6-month forecast
- Suggests multi-month directional moves
```

**Cycle 2: 150 days**
```
✓ Persistence: 100%
✓ Correlation: 0.86 (excellent)
✓ Currently Active: YES

Interpretation:
- Medium-long cycle
- Complements the 225d cycle
- Adds detail to longer structure
- Both cycles = high confidence forecast
```

## Comparing 3-Month vs 6-Month Visualizations

### 3-Month Analysis:
```
Data Window: 250 days
Cycles: 5 active (31d to 125d)

Characteristics:
- More cycles = more detail
- Shorter cycles = captures volatility
- Shows near-term wiggles
- Good for tactical trading

Detrended View:
- More oscillations visible
- Captures recent price action
- Sensitive to short-term patterns
```

### 6-Month Analysis:
```
Data Window: 450 days
Cycles: 2 active (150d to 225d)

Characteristics:
- Fewer cycles = cleaner signal
- Longer cycles = shows trend
- Filters out noise
- Good for strategic positioning

Detrended View:
- Smoother, more directional
- Shows major swings only
- Less sensitive to short-term noise
```

## What to Look For

### ✅ Good Signs (Trust the Forecast):

1. **High Combined Fit:**
   - R > 0.75 in Panel 3 of Row 1
   - Red and gray lines track closely

2. **Strong Individual Cycles:**
   - Multiple cycles with persistence > 70%
   - Phase correlations > 0.7
   - Currently active in recent data

3. **Clear Activity Patterns:**
   - Activity scores above threshold recently
   - Green shading in right-most sections
   - Stable or increasing persistence

### ⚠️ Warning Signs (Use Caution):

1. **Poor Combined Fit:**
   - R < 0.5
   - Large gaps between red and gray lines
   - High RMSE

2. **Weak Individual Cycles:**
   - Low persistence (< 50%)
   - Poor phase correlation (< 0.5)
   - Inactive in recent periods

3. **Declining Activity:**
   - Activity scores dropping below threshold
   - Recent persistence < Overall persistence
   - Currently Active = NO

### ❌ Red Flags (Don't Trust):

1. **No Active Cycles:**
   - All candidates filtered out
   - No green shading in recent periods

2. **Terrible Fit:**
   - R < 0.3
   - Cycles don't match actual movement

3. **Regime Change:**
   - Sudden change in cycle behavior
   - Historically strong cycles now inactive
   - New patterns emerging

## Practical Use Cases

### Use Case 1: Validating a Forecast

**Question:** Should I trust the 3-month forecast?

**Steps:**
1. Open `nvda_detailed_cycle_comparison_3month.png`
2. Check Row 1, Panel 3: Is R > 0.7?
3. For each cycle row:
   - Is Currently Active = YES?
   - Is Recent Persistence > 60%?
4. Count how many cycles pass both tests
5. If 3+ cycles pass → HIGH confidence
6. If 1-2 cycles pass → MEDIUM confidence
7. If 0 cycles pass → LOW confidence (don't use)

### Use Case 2: Understanding Price Divergence

**Question:** Why is actual price different from forecast?

**Steps:**
1. Look at Panel 2 of each cycle row
2. Check for white (inactive) areas in recent data
3. If cycles were active during forecast but are now inactive:
   - Cycles have broken down
   - Re-run analysis with fresh data
   - Consider that market regime changed

### Use Case 3: Choosing Between Short vs Long Forecast

**Question:** Should I use 3-month or 6-month forecast?

**Compare both visualizations:**

**If you need precision (tactical trading):**
- Use 3-month if it has 3+ active cycles
- Look at shortest cycles (30-60 days)
- Focus on recent activity scores

**If you need direction (strategic investing):**
- Use 6-month with 2+ long cycles (150+ days)
- Ignore short-term noise
- Focus on overall persistence

## Advanced Analysis

### Cycle Interaction

When multiple cycles are active:

**In-Phase (Reinforcing):**
```
If Cycle A peaks + Cycle B peaks at same time:
→ Strong combined peak
→ High confidence turning point
→ Bigger price move
```

**Out-of-Phase (Canceling):**
```
If Cycle A peaks + Cycle B troughs at same time:
→ Cycles cancel out
→ Sideways movement
→ Less predictable
```

**Finding this in visualization:**
- Look at Panel 1 for each cycle
- See if colored lines peak/trough together
- Check Panel 3 to see if both are active

### Persistence Trends

**Strengthening Cycle:**
```
Recent Persistence > Overall Persistence
Activity score trending UP
More green shading on right side

→ Cycle becoming more dominant
→ Increasing reliability
→ Higher forecast confidence
```

**Weakening Cycle:**
```
Recent Persistence < Overall Persistence
Activity score trending DOWN
Less green shading on right side

→ Cycle losing influence
→ Decreasing reliability
→ May be entering inactive phase
```

## How to Generate These Visualizations

### Command:
```bash
python nvda_detailed_cycle_comparison.py
```

### Output:
- `nvda_detailed_cycle_comparison_3month.png`
- `nvda_detailed_cycle_comparison_6month.png`

### Update Frequency:
- **Monthly:** For regular monitoring
- **Weekly:** For active trading
- **After major events:** To check if cycles broke

## Integration with Other Forecasts

These detailed visualizations complement the main forecasts:

1. **Run main forecast:**
   ```bash
   python nvda_complete_forecast.py
   ```
   → Get turning points and price targets

2. **Run detailed comparison:**
   ```bash
   python nvda_detailed_cycle_comparison.py
   ```
   → Validate cycle quality and activity

3. **Compare results:**
   - Do active cycles in detailed view match those used in forecast?
   - Are persistence scores high?
   - Is combined fit good (R > 0.7)?

4. **Make decision:**
   - High quality cycles + good fit = trust forecast
   - Low quality cycles + poor fit = don't trust forecast

## Troubleshooting

### "Too many/few cycles visible"

**Solution:**
- Edit `nvda_detailed_cycle_comparison.py`
- Change `n_cycles=5` to higher/lower number in `detect_candidate_cycles_fft()`

### "Green shading is hard to see"

**Solution:**
- Cycles may be inactive for long periods
- Check Panel 3 stats box for "Currently Active"
- If NO, cycle is correctly shown as inactive

### "Visualization is too large/small"

**Solution:**
- Edit `fig = plt.figure(figsize=(24, 6 * n_rows))`
- Increase/decrease first number for width
- Increase/decrease second number for height

## Summary

**These visualizations answer:**
- ✅ Is the detrended price well-explained by cycles?
- ✅ Which cycles are currently active vs dormant?
- ✅ How well does each cycle match actual data?
- ✅ When were cycles active/inactive over time?
- ✅ Should I trust the forecast based on cycle quality?

**Key Panels to Check:**
1. **Row 1, Panel 3:** Overall fit quality (R value)
2. **Each cycle, Panel 2:** Activity validation (green shading)
3. **Each cycle, Panel 3:** Persistence metrics (stats box)

**Decision Framework:**
```
Combined Fit R > 0.7 + Most cycles Currently Active + Recent Persistence > 60%
→ HIGH confidence forecast

Combined Fit R 0.5-0.7 + Some cycles active + Recent Persistence 40-60%
→ MEDIUM confidence forecast

Combined Fit R < 0.5 + Few/no cycles active + Low persistence
→ LOW confidence forecast (don't use)
```

---

**Generated by:** NVDA Cycle Analysis Suite v2.0
**Files:**
- `nvda_detailed_cycle_comparison_3month.png`
- `nvda_detailed_cycle_comparison_6month.png`
