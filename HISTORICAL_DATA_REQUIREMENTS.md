# Historical Data Requirements for Cycle Forecasting

## Research: Optimal Data Windows for 3-Month and 6-Month Forecasts

### Key Principles

**1. The 3x Longest Cycle Rule (Lars von Thienen)**
- Maximum data window = 3 × longest cycle period
- Prevents contamination from old, inactive cycles
- Beyond 3x, you risk identifying historically strong but currently irrelevant cycles

**2. Minimum Data for Cycle Detection**
- Need at least 2-3 complete repetitions of a cycle to detect it reliably
- Example: To detect a 6-month cycle, need 12-18 months minimum

**3. Forecast Horizon Determines Relevant Cycles**
- Short forecast (days-weeks): Need short cycles (20-60 days)
- Medium forecast (1-3 months): Need medium cycles (40-120 days)
- Longer forecast (3-6 months): Need longer cycles (60-180 days)

---

## For 3-Month Forecast (~63 trading days)

### Relevant Cycle Range
**20-120 trading days (1-5 months)**

**Reasoning:**
- Cycles shorter than ~20 days: Too noisy for 3-month forecast
- Cycles longer than ~120 days: Only complete 1 cycle in forecast period, less useful

### Recommended Historical Data

**Minimum:** 6-9 months (120-190 trading days)
- Captures 2-3 repetitions of the longest relevant cycles
- Enough to validate persistence

**Optimal:** 12-18 months (250-375 trading days) ✓ RECOMMENDED
- Captures 3+ repetitions of medium cycles
- Good balance: enough data without regime changes
- Allows persistence measurement over meaningful timeframe

**Maximum (3x rule):** If longest cycle is 120 days → 360 days (≈1.5 years)

---

## For 6-Month Forecast (~126 trading days)

### Relevant Cycle Range
**40-240 trading days (2-10 months)**

**Reasoning:**
- Need cycles that span the forecast horizon
- Longer cycles provide the structural framework
- Shorter cycles add detail but aren't primary drivers

### Recommended Historical Data

**Minimum:** 12 months (250 trading days)
- Captures 2 repetitions of 6-month cycles
- Bare minimum for reliability

**Optimal:** 18-24 months (375-500 trading days) ✓ RECOMMENDED
- Captures 2-4 repetitions of longer cycles
- Sufficient for persistence validation
- Recent enough to avoid regime changes

**Maximum (3x rule):** If longest cycle is 240 days → 720 days (≈3 years)
- But be cautious: markets change beyond this timeframe

---

## Current NVDA Data Analysis: 461 Trading Days (~22 months)

### Your Existing Data Is:
- ✅ Excellent for 6-month forecast (461 days ≈ 22 months)
- ✅ More than enough for 3-month forecast
- ✅ Within the 3x rule for cycles up to ~150 days

### Your Detected Cycles:
461d, 230d, 154d, 115d, 77d

### For 3-Month Forecast:
**Most relevant cycles:** 77d and 115d cycles

**Recommended approach:**
- Use **last 12 months** (≈250 days) to focus on recent behavior
- This captures 3+ repetitions of the 77d cycle, 2+ of 115d
- Emphasizes current market regime

### For 6-Month Forecast:
**Most relevant cycles:** 115d, 154d, 230d cycles

**Recommended approach:**
- Use **full 18-24 months** (375-500 days) - you have 461, perfect!
- This captures 2 repetitions of 230d cycle, 3+ of 154d
- Provides structural framework for longer forecast

---

## Practical Recommendations

### For 3-Month Forecast:

```
Minimum:    6 months  (120 trading days)
Optimal:    12 months (250 trading days)  ← RECOMMENDED
Maximum:    18 months (375 trading days)

→ Use last 250-300 days of your data
```

**Why less than your full dataset?**
- Emphasizes recent market regime
- Shorter cycles more stable over shorter periods
- Reduces impact of NVDA's structural changes (AI boom transition)

### For 6-Month Forecast:

```
Minimum:    12 months (250 trading days)
Optimal:    18-24 months (375-500 days)  ← RECOMMENDED
Maximum:    30 months (630 trading days)

→ Use full 461 days or last 375-500 days
```

**Why use more data?**
- Longer cycles require more history
- Need multiple repetitions to validate
- 6-month forecast needs longer-term structure

---

## Important Caveats

### 1. Market Regime Changes

**NVDA Example:**
- Pre-AI boom (before late 2022/early 2023) vs. post-AI boom
- Cycle behavior may have changed fundamentally
- **Argument for using LESS data** (12-18 months only)

**Implication:**
- If you suspect a regime change, prioritize recent data
- Better to have 2 repetitions in current regime than 5 spanning regime change

### 2. The Stationarity Problem

Markets are non-stationary (patterns change over time):
- The further back you go, the less relevant the patterns
- But too little data = can't detect cycles reliably
- **Sweet spot:** Recent enough to be relevant, long enough to detect cycles

### 3. Sample Considerations

Your current 461 days spans:
- January 2024 to October 2025
- This is in the AI era, relatively consistent regime
- **Good choice** for both forecast horizons

---

## Rule of Thumb Formula

### For forecast horizon H (in trading days):

**Minimum data needed:** 2-3 × H
- 3-month (63d): 126-189 days minimum
- 6-month (126d): 252-378 days minimum

**Optimal data window:** 3-4 × H
- 3-month (63d): 189-252 days optimal
- 6-month (126d): 378-504 days optimal

**Maximum (3x longest cycle):**
- Longest relevant cycle ≈ 1.5-2 × H
- Maximum data = 3 × (1.5-2 × H) = 4.5-6 × H
- But practically, 4-5 × H is reasonable maximum

---

## Summary Table

| Forecast Horizon | Minimum Data | Optimal Data | Maximum Data | Your Data (461d) |
|------------------|--------------|--------------|--------------|------------------|
| **3 months (63d)** | 120 days (6mo) | **250 days (12mo)** | 375 days (18mo) | Use last 250-300d |
| **6 months (126d)** | 250 days (12mo) | **375-500 days (18-24mo)** | 630 days (30mo) | Use full 461d ✓ |

---

## Research Conclusion

### Key Insight:
**You don't necessarily need MORE data. For 3-month forecasts, you might want to use LESS (focus on recent 12 months) to capture the current regime better. For 6-month forecasts, your full 461 days is ideal.**

### Recommended Methodology:

1. **Determine forecast horizon** (3 months vs 6 months)

2. **Select appropriate data window:**
   - 3-month forecast → Last 250-300 days
   - 6-month forecast → Last 375-500 days (or full 461 days)

3. **Run cycle detection** on selected window

4. **Validate cycles are active in RECENT data** (last 30% of window)
   - This is critical - even if using 18 months of data, cycles must be active NOW

5. **Use persistence metrics** to ensure relevance
   - Recent persistence > Overall persistence = good
   - Recent persistence < Overall persistence = cycle may be fading

6. **Weight more recent activity higher**
   - Phase alignment should emphasize last 20-30% of data
   - Persistence measurement should weight recent periods

---

## Practical Examples

### Example 1: Conservative 3-Month Forecast

```
Goal: Predict next 3 months (63 trading days)

Data window: Last 250 days (12 months)
  - Focus on current regime
  - Captures recent cycle behavior

Expected cycles: 60-120 day cycles
  - 2-4 repetitions in 250 days
  - High confidence if active in last 75 days

Confidence: HIGH (if cycles show 70%+ recent persistence)
```

### Example 2: Aggressive 6-Month Forecast

```
Goal: Predict next 6 months (126 trading days)

Data window: Full 461 days (22 months)
  - Captures longer structural cycles
  - 150-250 day cycles with 2+ repetitions

Expected cycles: 100-240 day cycles
  - Provides structural framework
  - Need longer history to validate

Confidence: MEDIUM (6 months is challenging, cycles can shift)
```

### Example 3: Ultra-Short 1-Month Forecast

```
Goal: Predict next 1 month (21 trading days)

Data window: Last 120-180 days (6-9 months)
  - Very recent behavior only
  - Focus on short cycles (20-60 days)

Expected cycles: 20-50 day cycles
  - 2-6 repetitions in 180 days
  - High sensitivity to recent changes

Confidence: MEDIUM-HIGH (short cycles more reliable over short horizons)
```

---

## Data Window Selection Flowchart

```
1. What is your forecast horizon?
   └─→ H days

2. Calculate relevant cycle range:
   └─→ Shortest cycle: ~0.3 × H to 0.5 × H
   └─→ Longest cycle: ~1.5 × H to 2.0 × H

3. Calculate minimum data needed:
   └─→ Min = 2 × (longest cycle) = 3-4 × H

4. Calculate optimal data window:
   └─→ Optimal = 3 × (longest cycle) = 4.5-6 × H
   └─→ But cap at 3x longest cycle per Lars rule

5. Check for regime changes:
   └─→ Has market structure changed in this period?
   └─→ If YES: Reduce window to post-regime-change only
   └─→ If NO: Use optimal window

6. Validate:
   └─→ Do you have at least 2 repetitions of longest cycle?
   └─→ If NO: Either get more data or shorten forecast horizon
   └─→ If YES: Proceed with analysis
```

---

## When to Use More vs. Less Data

### Use MORE Data (Up to 3x longest cycle):
- ✅ Stable market regime
- ✅ Need to detect longer cycles
- ✅ Longer forecast horizons (6+ months)
- ✅ High conviction that historical patterns persist

### Use LESS Data (Focus on recent):
- ✅ Market regime has changed recently
- ✅ Shorter forecast horizons (1-3 months)
- ✅ Fast-moving, volatile stock
- ✅ Recent cycle behavior differs from historical

### For NVDA Specifically:
- **2024-2025 data:** Relatively consistent (AI boom era)
- **Pre-2023 data:** Different regime (pre-AI boom)
- **Recommendation:**
  - If you have pre-2023 data, probably don't use it
  - Focus on 2023-2025 era (current regime)
  - For 3-month: Last 12 months
  - For 6-month: Last 18-24 months

---

## Final Recommendations

| Scenario | Data Window | Rationale |
|----------|-------------|-----------|
| **3-month forecast (conservative)** | Last 250 days (12mo) | Recent regime, 2-3 repetitions of relevant cycles |
| **3-month forecast (balanced)** | Last 300 days (14mo) | Balance between recency and cycle validation |
| **6-month forecast (minimum)** | Last 375 days (18mo) | Minimum for longer cycles, 2 repetitions |
| **6-month forecast (optimal)** | Last 461 days (22mo) | Your current data - perfect! |
| **6-month forecast (aggressive)** | Last 500 days (24mo) | Maximum useful without regime change issues |

---

## References

- Lars von Thienen: "Time-Frequency Dilemma | Market Cycles Report April 7, 2025"
- YouTube: https://www.youtube.com/watch?v=uxGqLCqqwzk
- Key concept: 3x longest cycle maximum data window
- Persistence measurement over sliding windows
- Activity validation in recent data (last 30%)

---

**Last Updated:** Based on NVDA analysis with 461 trading days (Jan 2024 - Oct 2025)
