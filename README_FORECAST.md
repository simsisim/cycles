# NVDA Cycle Forecasting Suite - Quick Start Guide

## 🎯 What This Does

This suite generates **cycle-based price forecasts** for NVDA using advanced time-frequency analysis that validates cycle activity (not just presence).

**Key Innovation:** Only uses cycles that are **currently active**, not just historically strong.

## 📊 Latest Results (Generated)

### 3-Month Forecast
- **Target Date:** January 2, 2026
- **Prediction:** Slight consolidation around $199-$201 (currently $202.49)
- **Confidence:** HIGH (94/100)
- **Next Event:** Peak on Dec 12, 2025 at ~$199.54

### 6-Month Forecast
- **Target Date:** March 6, 2026
- **Prediction:** Bullish move to $212 (+5%)
- **Confidence:** HIGH (84/100)
- **Next Event:** Peak on Jan 9, 2026 at ~$212.19

## 🚀 Quick Start

### Generate Both Forecasts:
```bash
python nvda_complete_forecast.py
```

**Outputs:**
- `nvda_forecast_3month.png` - 3-month detailed forecast
- `nvda_forecast_6month.png` - 6-month detailed forecast
- Console summary with turning points and confidence

### ⭐ Generate Detailed Cycle Comparisons:
```bash
python nvda_detailed_cycle_comparison.py
```

**Outputs:**
- `nvda_detailed_cycle_comparison_3month.png` - Detrended price + individual cycle analysis
- `nvda_detailed_cycle_comparison_6month.png` - Each cycle compared to actual data
- Shows activity validation and persistence for every cycle

**What this shows:**
- Detrended price (cycles without trend)
- Each cycle compared individually to actual data
- Bandpass filtered vs theoretical cycle validation
- Activity scores showing when cycles are active/inactive
- Perfect for understanding WHY forecasts work (or don't)

### ⭐ Generate Phase Interaction Analysis (NEW!):
```bash
python nvda_phasing_analysis.py
```

**Outputs:**
- `nvda_phasing_analysis_3month.png` - Complete phase analysis for 3-month forecast
- `nvda_phasing_analysis_6month.png` - Complete phase analysis for 6-month forecast
- Shows how cycles interact through their phases

**What this shows:**
- Phase clock showing current position of each cycle
- Phase alignment matrix (which cycles reinforce vs cancel each other)
- Historical and forecast phase evolution
- Predicted turning points based on phase
- Reinforcement/cancellation zones over time
- Perfect for understanding WHEN cycles amplify or dampen moves

### ⭐ Generate Stacked Cycle View (NEW!):
```bash
python nvda_stacked_cycle_view.py
```

**Outputs:**
- `nvda_stacked_view_3month.png` - Vertically stacked view for 3-month forecast
- `nvda_stacked_view_6month.png` - Vertically stacked view for 6-month forecast
- Clean vertical layout for easy comparison

**What this shows:**
- Original price with trend
- Detrended price (pure cycles)
- For each cycle: signal amplitude → phase evolution
- Each cycle gets 2 panels: amplitude over time + 0-360° phase tracking
- Perfect for seeing ALL cycles and their phases in one comprehensive view

### Check Cycle Activity Only:
```bash
python nvda_cycle_activity_detector.py
```

**Outputs:**
- `nvda_cycle_activity_analysis.png` - Shows which cycles are active/inactive
- Persistence metrics for each cycle

### Generate Single Improved Forecast:
```bash
python nvda_improved_forecast.py
```

**Outputs:**
- `nvda_improved_forecast.png` - Single forecast with active cycles

## 📁 Files Overview

### 🎬 Main Scripts (Run These)

| File | Purpose | When to Use |
|------|---------|-------------|
| `nvda_complete_forecast.py` | ⭐ **Generate both 3-month and 6-month forecasts** | **Primary tool** - Run this monthly |
| `nvda_detailed_cycle_comparison.py` | ⭐ **Detailed detrended + cycle-by-cycle analysis** | **Validation** - Understand cycle quality |
| `nvda_phasing_analysis.py` | ⭐ **Phase interaction and alignment analysis** | **Timing** - See when cycles reinforce/cancel |
| `nvda_stacked_cycle_view.py` | ⭐ **Stacked vertical view of all cycles + phases** | **Overview** - See everything in one view |
| `nvda_cycle_activity_detector.py` | Analyze which cycles are currently active | When you want to validate cycles |
| `nvda_improved_forecast.py` | Single improved forecast | Alternative to complete forecast |

### 📚 Documentation

| File | Content |
|------|---------|
| `FORECAST_RESULTS_SUMMARY.md` | ⭐ **Detailed analysis of latest forecasts** |
| `DETAILED_VISUALIZATION_GUIDE.md` | ⭐ **How to read detrended + cycle comparison charts** |
| `PHASING_ANALYSIS_GUIDE.md` | ⭐ **How to interpret phase interactions and timing** |
| `IMPROVEMENTS_SUMMARY.md` | Methodology improvements vs basic FFT |
| `HISTORICAL_DATA_REQUIREMENTS.md` | Research on optimal data windows |
| `README_FORECAST.md` | This file - quick start guide |

### 📈 Visualizations Generated

| File | Description |
|------|-------------|
| `nvda_forecast_3month.png` | 3-month forecast (6 detailed charts) |
| `nvda_forecast_6month.png` | 6-month forecast (6 detailed charts) |
| `nvda_detailed_cycle_comparison_3month.png` | ⭐ **Detrended price + cycle-by-cycle analysis (3M)** |
| `nvda_detailed_cycle_comparison_6month.png` | ⭐ **Detrended price + cycle-by-cycle analysis (6M)** |
| `nvda_phasing_analysis_3month.png` | ⭐ **Phase interactions and alignment (3M)** |
| `nvda_phasing_analysis_6month.png` | ⭐ **Phase interactions and alignment (6M)** |
| `nvda_stacked_view_3month.png` | ⭐ **Stacked vertical view - all cycles + phases (3M)** |
| `nvda_stacked_view_6month.png` | ⭐ **Stacked vertical view - all cycles + phases (6M)** |
| `nvda_cycle_activity_analysis.png` | Cycle activity validation |
| `nvda_improved_forecast.png` | General improved forecast |

### 🧪 Original/Reference Scripts

| File | Purpose | Status |
|------|---------|--------|
| `nvda_cycle_analysis.py` | Basic FFT analysis | Original - still useful for exploration |
| `nvda_cycle_forecast.py` | Basic forecast (old method) | Superseded by improved versions |
| `nvda_advanced_cycle_analysis.py` | Advanced visualizations | Reference |

## 🔍 Understanding the Results

### Confidence Levels

**HIGH (75-100):**
- Multiple active cycles
- High persistence (>70%)
- Strong phase correlation
- → Reliable forecast

**MEDIUM (50-75):**
- Fewer active cycles
- Moderate persistence (50-70%)
- → Use with caution

**LOW (<50):**
- Few/no active cycles
- Poor persistence
- → Not reliable, don't trade on this

### Reading the Forecasts

**Each forecast includes 6 charts:**

1. **Price Chart:** Actual prices + forecast with turning points
2. **Detrended View:** Pure cycles without trend
3. **Individual Cycles:** Each active cycle shown separately
4. **Phase Diagram:** Where each cycle is in its phase
5. **Detailed Forecast:** Zoomed view with dates and prices
6. **Summary Table:** Statistics, turning points, confidence

## 📋 Typical Workflow

### Monthly Update:

1. **Download latest data:**
   ```bash
   # Update NVDA.csv with current prices
   ```

2. **Run complete forecast:**
   ```bash
   python nvda_complete_forecast.py
   ```

3. **Generate detailed cycle comparisons:**
   ```bash
   python nvda_detailed_cycle_comparison.py
   ```

4. **Generate phase interaction analysis:**
   ```bash
   python nvda_phasing_analysis.py
   ```

5. **Generate stacked cycle view:**
   ```bash
   python nvda_stacked_cycle_view.py
   ```

6. **Review results:**
   - Open `nvda_forecast_3month.png` - See predicted turning points
   - Open `nvda_forecast_6month.png` - See longer-term trend
   - Open `nvda_detailed_cycle_comparison_3month.png` - Validate cycle quality
   - Open `nvda_detailed_cycle_comparison_6month.png` - Check detrended fit
   - Open `nvda_phasing_analysis_3month.png` - Check phase interactions
   - Open `nvda_phasing_analysis_6month.png` - See reinforcement zones
   - Open `nvda_stacked_view_3month.png` - See all cycles + phases stacked
   - Open `nvda_stacked_view_6month.png` - Comprehensive vertical view
   - Read console output for turning points

7. **Validate forecast quality:**
   - In detailed comparison charts, check:
     - Is Combined Fit R > 0.7? (Row 1, Panel 3)
     - Are most cycles "Currently Active = YES"? (Each cycle's Panel 3)
     - Is Recent Persistence > 60% for key cycles?
   - In phasing charts, check:
     - Are cycles reinforcing (green in matrix) or canceling (red)?
     - Are forecast periods showing reinforcement zones (green)?
     - Where are cycles in their phase (clock diagram)?
   - Read `DETAILED_VISUALIZATION_GUIDE.md` and `PHASING_ANALYSIS_GUIDE.md` if unsure

8. **Read detailed analysis:**
   - Open `FORECAST_RESULTS_SUMMARY.md`
   - Check confidence metrics
   - Note predicted turning points

9. **Plan actions:**
   - Set calendar reminders for predicted peaks/troughs
   - Adjust positions based on forecast direction
   - Re-run if actual price diverges significantly

## 🎓 Methodology

### What Makes This Different?

**❌ Basic FFT Approach:**
```
1. Run FFT
2. Find strongest cycles
3. Use ALL of them
4. Forecast
Problem: Uses historically strong but currently inactive cycles
```

**✅ Our Improved Approach:**
```
1. Run FFT → Find candidates
2. Extract actual cyclic components (bandpass filter)
3. Compare with theoretical cycles (Cycle Highlighter)
4. Measure persistence over time
5. Filter: Keep ONLY currently active cycles
6. Weight by reliability
7. Forecast with confidence metrics
Result: More accurate, reliable forecasts
```

### Key Concepts

**Cycle Highlighter:**
- Compares real data to "perfect" sinusoidal wave
- When they match → cycle is active
- When they don't → cycle is dormant

**Persistence:**
- % of time cycle has been active
- Recent persistence > overall persistence = good
- Currently active = must be true

**Data Windows:**
- 3-month forecast: Use last 12 months (250 days)
- 6-month forecast: Use last 18-24 months (450 days)
- Don't use more than 3x longest cycle (avoids old irrelevant cycles)

## 📊 Interpreting 3-Month vs 6-Month

### Why Different Results?

| 3-Month | 6-Month | Why? |
|---------|---------|------|
| Uses short cycles (30-150 days) | Uses long cycles (150-300 days) | Different time scales |
| Last 250 days of data | Last 450 days of data | Different windows |
| Shows noise/volatility | Shows trend | Zoom level |
| More turning points | Fewer turning points | Granularity |

### How to Use Both Together:

**Short-term traders:**
- Focus on 3-month forecast
- More detail, more turning points
- Good for tactical entries/exits

**Long-term investors:**
- Focus on 6-month forecast
- Overall direction, major moves
- Good for strategic positioning

**Best approach:**
- Use 6-month for direction (bullish/bearish)
- Use 3-month for timing (when to enter/exit)

## 🔧 Customization

### Change Forecast Horizon:

Edit `nvda_complete_forecast.py`:
```python
# In main(), change these lines:
results_3m = run_complete_forecast(forecast_horizon_months=3)
results_6m = run_complete_forecast(forecast_horizon_months=6)

# Can use any number, e.g.:
results_1m = run_complete_forecast(forecast_horizon_months=1)
results_12m = run_complete_forecast(forecast_horizon_months=12)
```

### Adjust Persistence Thresholds:

Edit `nvda_complete_forecast.py`, find `filter_active_cycles`:
```python
active_cycles = filter_active_cycles(
    cycle_analyses,
    min_persistence=0.4,          # Lower = more cycles (less strict)
    min_recent_persistence=0.5,   # Lower = more cycles (less strict)
    require_currently_active=True # Set False to allow dormant cycles
)
```

### Change Cycle Detection Range:

Edit the `run_complete_forecast` function:
```python
# For 3-month, default is:
min_cycle_period = 30
max_cycle_period = 150

# For 6-month, default is:
min_cycle_period = 40
max_cycle_period = 300

# Adjust as needed for your analysis
```

## ⚠️ Important Disclaimers

### What This Is:
- ✅ Statistical projection based on historical cycle patterns
- ✅ Probabilistic forecast, not certainty
- ✅ One input among many for decision-making
- ✅ Educational tool for understanding cycle analysis

### What This Is NOT:
- ❌ Financial advice
- ❌ Guaranteed prediction
- ❌ Only tool you should use
- ❌ Substitute for fundamental analysis

### Always:
- Use proper risk management
- Combine with other analysis (fundamentals, technicals, sentiment)
- Set stop-losses
- Don't bet more than you can afford to lose
- Monitor for regime changes that invalidate cycles

## 🆘 Troubleshooting

### "No active cycles found"

**Possible causes:**
- Market in transition/regime change
- Persistence thresholds too strict
- Insufficient data

**Solutions:**
- Lower persistence thresholds (0.3, 0.4 instead of 0.5)
- Use more historical data
- Check if market structure has changed

### "Confidence is LOW"

**Possible causes:**
- Few active cycles
- Low persistence
- Poor phase correlation

**Solutions:**
- Don't trade on this forecast (wait for better signal)
- Re-run analysis with updated data
- Consider non-cycle methods

### "Forecast doesn't match recent price action"

**Possible causes:**
- Cycles have shifted
- New regime/structural change
- Major news events disrupted patterns

**Solutions:**
- Re-run analysis to see if cycles are still active
- Update data and regenerate forecast
- May need to wait for new cycle patterns to establish

## 📞 Support

### For Issues:
1. Check this README first
2. Review `IMPROVEMENTS_SUMMARY.md` for methodology
3. Check `HISTORICAL_DATA_REQUIREMENTS.md` for data window questions
4. Review code comments in the scripts

### For Understanding Results:
1. Read `FORECAST_RESULTS_SUMMARY.md` for detailed interpretation
2. Look at the visualizations (images tell the story)
3. Check confidence metrics (trust HIGH, question LOW)

## 🔄 Update Schedule

**Recommended:**
- Run forecasts: **Monthly** (after market close on last trading day)
- Update data: **Monthly** (download latest NVDA.csv)
- Review accuracy: **Monthly** (compare predictions to actual)

**Optional:**
- Weekly updates for active traders
- Quarterly reviews for long-term investors

## 📈 Track Record

**To build confidence in the method:**

1. Save each month's forecast
2. Compare predicted turning points to actual
3. Calculate accuracy metrics
4. Adjust trust level based on performance

**Suggested tracking:**
```
Month | 3M Forecast | 6M Forecast | Actual | 3M Accuracy | 6M Accuracy
Jan   | $200       | $210       | $205   | Good        | Good
Feb   | $205       | $215       | $208   | Excellent   | Good
...
```

## 🎯 Success Metrics

### The forecast is working if:
- ✅ Predicted turning points occur within ±5 trading days
- ✅ Predicted prices within ±5% of actual
- ✅ Predicted direction (bullish/bearish) is correct >70% of time
- ✅ Confidence levels correlate with accuracy

### Consider updating methodology if:
- ❌ Consistently wrong on direction
- ❌ Turning points miss by >10 days
- ❌ Price targets miss by >10%
- ❌ Market has fundamentally changed

## 🏁 Quick Reference

**Need a forecast fast?**
```bash
python nvda_complete_forecast.py
```

**Want to validate cycles first?**
```bash
python nvda_cycle_activity_detector.py
```

**Read the latest analysis:**
```bash
cat FORECAST_RESULTS_SUMMARY.md
# or open in your text editor
```

**Check the visualizations:**
```bash
open nvda_forecast_3month.png
open nvda_forecast_6month.png
# or open in image viewer
```

---

## 📚 Further Reading

**Original Research:**
- Lars von Thienen: "Time-Frequency Dilemma" (YouTube)
- JM Hurst: Cycle Analysis Theory
- Brian Milot: Cycle Highlighter Concept

**Our Documentation:**
- `IMPROVEMENTS_SUMMARY.md` - Why this is better than basic FFT
- `HISTORICAL_DATA_REQUIREMENTS.md` - How much data to use
- `FORECAST_RESULTS_SUMMARY.md` - Current forecast analysis

---

**Version:** 2.0
**Last Updated:** Based on data through October 31, 2025
**Maintained by:** Your cycle analysis suite

---

## 🎓 Educational Value

This suite demonstrates:
- Advanced time-series analysis
- Frequency domain vs time domain validation
- Cycle persistence measurement
- Confidence quantification
- Forecast horizon optimization
- Data window selection methodology

**Great for learning:**
- Python financial analysis
- Signal processing (FFT, bandpass filters)
- Statistical forecasting
- Risk assessment
- Combining multiple indicators

---

**Remember: Trading is risky. Use this as ONE tool among many. Always practice proper risk management.**

📊 **For educational and research purposes only.**
