# Daily Sector Cycle Analysis

Automated sector cycle analysis tool that provides daily investment insights across 16 major market sectors.

## Features

### 📊 Comprehensive Analysis
- **16 Sectors**: Technology, Healthcare, Financials, Energy, Industrials, Consumer Discretionary, Consumer Staples, Utilities, Materials, Real Estate, Communications, Semiconductors, Aerospace/Defense, Clean Energy, Robotics/AI, and Biotech
- **Cycle Scoring**: -10 to +10 scale showing sector position in market cycle
- **3-Month Predictions**: Green (perfect cycle), Red (real cycle), Cyan (actual score) forecasts
- **Ranked by Entry Attractiveness**: Best opportunities at the top

### 🎯 Stock Intelligence
- **Top 5 Holdings**: Sector leaders with live 10-day performance (↑ ↓ →)
- **3 Rising Stars**: High-growth opportunities per sector with performance indicators
- **Color-Coded Performance**:
  - 🟢 Green ↑: Rising (>2% gain)
  - 🔴 Red ↓: Declining (<-2% loss)
  - 🟠 Orange →: Stable (±2%)

### 📈 Technical Analysis
- **Bandpass Filtering**: Isolates major cycles (60-500 days)
- **Hilbert Transform**: Adaptive cycle envelopes
- **Current + Future Scores**: "Now" and "Next" predictions

## Daily Usage

### Run the Analysis
```bash
/datadisk/work/pur/delMe/.venv/bin/python /datadisk/work/pur/delMe/sector_cycle_plotter.py
```

### Output
- **File**: `YYYYMMDD-sector_cycles_grid.png` (e.g., `20251123-sector_cycles_grid.png`)
- **Resolution**: 300 DPI
- **Grid**: 4x4 layout (16 sectors)
- **Size**: Optimized for file size while maintaining quality

### Automated Daily Run
To run daily automatically, add to crontab:
```bash
# Run every trading day at 6 PM (after market close)
0 18 * * 1-5 cd /datadisk/work/pur/delMe && ./.venv/bin/python sector_cycle_plotter.py
```

## Data Sources

- **Market Data**: Yahoo Finance (`yfinance`) - real-time and historical
- **Refresh**: Automatically fetches latest data on each run
- **No Manual Updates**: Fully automated

## Detailed Methodology

### 1. Cycle Score Calculation (-10 to +10 Scale)

The Cycle Score is a **composite metric** combining three technical indicators, each normalized using Z-scores and then scaled to fit the -10 to +10 range.

#### Component Indicators (Raw Calculations):

**A. Price Trend (40% weight)**
```
Trend_Raw = (Current_Price / 200_Day_Moving_Average) - 1
```
- Measures price position relative to long-term trend
- Positive values = above 200-DMA (bullish)
- Negative values = below 200-DMA (bearish)

**B. RSI Momentum (30% weight)**
```
RSI_Raw = RSI(14-day)
Delta = Price_Change
Gain = Average(Positive_Deltas, 14)
Loss = Average(Negative_Deltas, 14)
RS = Gain / Loss
RSI = 100 - (100 / (1 + RS))
```
- Range: 0-100
- < 30 = Oversold
- > 70 = Overbought

**C. MACD Signal (30% weight)**
```
MACD_Raw = MACD_Line - Signal_Line
MACD_Line = EMA(12) - EMA(26)
Signal_Line = EMA(MACD_Line, 9)
```
- Positive = Bullish momentum
- Negative = Bearish momentum

#### Normalization Process:

1. **Z-Score Normalization** (per component):
   ```
   Z_Score = (Value - Mean) / Standard_Deviation
   ```
   - Calculated on 3-year rolling window
   - Removes scale differences between indicators

2. **Weighted Average**:
   ```
   Composite_Z = (0.40 × Trend_Z) + (0.30 × RSI_Z) + (0.30 × MACD_Z)
   ```

3. **Min-Max Scaling to -10 to +10**:
   ```
   Cycle_Score = ((Composite_Z - Min_Z) / (Max_Z - Min_Z)) × 20 - 10
   ```
   - Applied to visible 3-year window
   - Ensures full range utilization

4. **Bandpass Filtering** (Final smoothing):
   ```
   Butterworth Filter (60-500 day periods)
   Low_Cutoff = 1/500 days
   High_Cutoff = 1/60 days
   Order = 3
   ```
   - Isolates major market cycles
   - Removes noise and short-term fluctuations

### 2. Forward Prediction Methodology (3-Month Forecasts)

Three separate predictions are generated, each using different approaches:

#### **Green Line (Perfect Theoretical Cycle)**

Uses **sine wave extrapolation** based on FFT-detected cycle period:

```python
# 1. Detect dominant cycle period (FFT on 2-year data)
FFT_Frequencies = fft(filtered_data[-2_years:])
Dominant_Period = 1 / frequency_with_max_power

# 2. Fit sine wave to filtered data
fit_sine_wave(amplitude, frequency, phase, offset)

# 3. Extrapolate forward
Green_Prediction(t) = Amplitude × sin(2π × t / Period + Phase) + Offset
```

- **Period**: 60-500 days (from FFT analysis)
- **Amplitude**: Fixed width band (±1.0)
- **Purpose**: Shows ideal cyclical behavior benchmark

#### **Red Line (Real Adaptive Cycle)**

Uses **Hilbert Transform** to capture non-regular cycle behavior:

```python
# 1. Apply Hilbert Transform
Analytic_Signal = hilbert(filtered_data)

# 2. Extract envelope (amplitude variation)
Envelope = abs(Analytic_Signal)
Smoothed_Envelope = moving_average(Envelope, 20_days)

# 3. Extract instantaneous phase
Phase = angle(Analytic_Signal)
Instantaneous_Frequency = diff(unwrap(Phase))

# 4. Predict using learned phase velocity
Red_Prediction(t) = Envelope(t) × cos(Phase(t) + ΔPhase × t)
```

- **Adaptive**: Adjusts to changing cycle amplitude
- **Non-uniform**: Captures irregular market cycles
- **Purpose**: Realistic cycle forecast

#### **Cyan Line (Actual Score Prediction)**

Combines **trend, momentum, and noise** modeling:

```python
# 1. Start from last actual value (seamless continuation)
Start_Value = Cycle_Score[-1]

# 2. Extract recent trend (5-day slope)
Recent_Trend = (Score[-1] - Score[-5]) / 5

# 3. Extract cycle component from red prediction
Cycle_Component = Red_Prediction - mean(Red_Prediction)

# 4. Model historical volatility
Historical_Noise = std(Cycle_Score - Red_Cycle) × random_walk

# 5. Combine components
Cyan_Prediction(t) = Start_Value + 
                     (Recent_Trend × t) + 
                     (0.7 × Cycle_Component) + 
                     (0.3 × Noise_Component)
```

- **Seamless**: Starts exactly at last actual value
- **Trend-aware**: Incorporates recent momentum
- **Realistic**: Includes expected volatility
- **Purpose**: Most likely actual path

### 3. Buy Suggestion Order (Sector Ranking)

Sectors are ranked using an **Attractiveness Score** that favors oversold sectors with upward momentum:

```python
def rank_sector_by_attractiveness(sector):
    """
    Lower score = Better entry opportunity
    """
    # Get current cycle position
    Current_Score = Cycle_Score[-1]  # -10 to +10
    
    # Get recent 5-day trend
    Recent_Trend = Cycle_Score[-1] - Cycle_Score[-5]
    
    # Calculate attractiveness
    Attractiveness = Current_Score - (2 × Recent_Trend)
    
    return Attractiveness
```

#### Ranking Logic:

**Best Opportunities (Low Attractiveness Score):**
- **Current_Score**: -8 to -2 (oversold, in trough)
- **Recent_Trend**: +0.5 to +2.0 (turning upward)
- **Example**: Score = -6, Trend = +1.5 → Attractiveness = -6 - (2×1.5) = **-9.0** ✅

**Worst Opportunities (High Attractiveness Score):**
- **Current_Score**: +6 to +10 (overbought, at peak)
- **Recent_Trend**: -0.5 to -2.0 (turning downward)
- **Example**: Score = +8, Trend = -1.0 → Attractiveness = +8 - (2×-1.0) = **+10.0** ❌

#### Trend Weighting (×2 multiplier):

The **2× multiplier** on trend emphasizes momentum:
- Upward trend **doubles** its positive effect (reduces attractiveness score)
- Downward trend **doubles** its negative effect (increases attractiveness score)

**This means:**
- A sector at -5 with +1 trend (Score: -7) ranks **better** than
- A sector at -6 with +0 trend (Score: -6)

#### Final Sort Order:

```python
sorted_sectors = sort(sectors, key=attractiveness_score, ascending=True)
```

**Grid Layout:**
- **Row 1 (Top), Left to Right**: Ranks 1-4 (best buys)
- **Row 2**: Ranks 5-8
- **Row 3**: Ranks 9-12
- **Row 4 (Bottom), Left to Right**: Ranks 13-16 (avoid or sell)

### Summary Table

| Calculation | Method | Purpose |
|-------------|--------|---------|
| **Cycle Score** | Weighted Z-score of Trend + RSI + MACD, scaled to -10 to +10 | Current market cycle position |
| **Green Prediction** | Sine wave extrapolation (FFT-based) | Perfect theoretical cycle |
| **Red Prediction** | Hilbert Transform envelope + phase | Real adaptive cycle |
| **Cyan Prediction** | Trend + Cycle + Noise model | Most likely actual path |
| **Buy Ranking** | Score - (2 × Trend), lower is better | Entry opportunity order |



## Files

- `sector_cycle_plotter.py` - Main analysis script
- `sector_analysis.md` - Detailed sector breakdown
- `README.md` - This file
- `YYYYMMDD-sector_cycles_grid.png` - Daily output

## Dependencies

```bash
pip install yfinance pandas numpy matplotlib scipy
```

All dependencies are already installed in `.venv/`.

## Interpretation Guide

### Cycle Scores
- **-10 to -6**: Deep trough - potential buying opportunity
- **-5 to -1**: Early recovery - watch for confirmation
- **0 to +4**: Mid-cycle - stable growth phase
- **+5 to +7**: Late cycle - consider taking profits
- **+8 to +10**: Peak/euphoria - high risk zone

### Entry Strategy
1. **Top rows** = Best risk/reward (oversold + turning up)
2. **Green stars** ⭐ = Rising momentum stocks
3. **Now < 0 & Next > Now** = Ideal entry timing
4. **Red cycle forecast trending up** = Cycle support

## Updates

Script automatically:
- ✅ Fetches latest market data
- ✅ Recalculates all indicators
- ✅ Ranks sectors by attractiveness
- ✅ Updates stock performance arrows
- ✅ Generates new predictions
- ✅ Creates date-stamped output

**No manual intervention required** - just run daily after market close.
