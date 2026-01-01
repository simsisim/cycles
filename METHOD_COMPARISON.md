# Cycle Analysis Methods Comparison for Financial Time Series

## Executive Summary

**FFT is a good starting point but has significant limitations for financial data.** Better alternatives exist that handle the non-stationary, nonlinear nature of stock markets more effectively.

## The Problem with FFT for Financial Data

### Key Limitations

1. **Assumes Stationarity**: FFT assumes frequencies remain constant over time
   - NVDA's AI boom dramatically changed its behavior
   - Market regimes shift (bull/bear markets)
   - Volatility changes over time

2. **No Time Localization**: FFT tells you "what frequencies exist" but not "when they occur"
   - Can't detect when cycles start/stop
   - Can't identify regime changes

3. **Linear Decomposition**: Real markets are nonlinear and chaotic
   - FFT assumes linear superposition of sine waves
   - Markets exhibit nonlinear dynamics (feedback loops, herding)

4. **Edge Effects**: Requires windowing (Hamming) which distorts data
   - Assumes periodic repetition
   - Trading calendars are irregular (weekends, holidays)

---

## Better Alternative Methods

### 1. Wavelet Transform (BEST FOR MOST CASES)

**Rating: ⭐⭐⭐⭐⭐**

#### Advantages
- **Time-Frequency Localization**: Shows when cycles occur AND their frequency
- **Multi-Resolution Analysis**: Analyzes at multiple time scales simultaneously
- **Handles Non-Stationarity**: Adapts to changing market conditions
- **No Stationarity Assumption**: Works with real-world financial data

#### How It Works
```
Wavelet = Small wave that can be shifted and scaled
- Shift → Time localization (when does cycle occur?)
- Scale → Frequency analysis (what is the cycle period?)
```

#### Best For
- Detecting regime changes
- Time-varying cycles
- Market crisis detection
- Volatility clustering

#### Python Libraries
- `pywt` (PyWavelets)
- `scipy.signal.cwt`

#### Example Applications
- Detecting 2024 AI boom impact on NVDA cycles
- Identifying when quarterly earnings cycles strengthen/weaken
- Crisis detection (cycles break down during crashes)

---

### 2. Empirical Mode Decomposition (EMD) + Hilbert-Huang Transform (HHT)

**Rating: ⭐⭐⭐⭐⭐**

#### Advantages
- **Fully Adaptive**: No predefined basis functions (unlike FFT/wavelets)
- **Data-Driven**: Extracts cycles inherent to the data itself
- **Handles Nonlinearity**: Designed for nonlinear, non-stationary data
- **Instantaneous Frequency**: Can track frequency changes over time
- **No Mathematical Assumptions**: Works with any data type

#### How It Works
```
1. EMD decomposes signal into Intrinsic Mode Functions (IMFs)
   - Each IMF represents a natural oscillation mode
   - Adaptive, determined by data characteristics

2. Hilbert Transform computes instantaneous frequency
   - Shows how cycle frequency changes over time
   - Produces time-frequency spectrum
```

#### Best For
- Highly non-stationary data (like NVDA with AI boom)
- Detecting natural market rhythms
- Forecasting when combined with machine learning
- Technical trading signals

#### Python Libraries
- `PyEMD`
- `emd` (Neurodynamics library)

#### Research Evidence
- "EMD-based forecasting more accurate than 14 competing methods" (PLOS One, 2018)
- "HHT most suited for financial time series" (Applied Stochastic Models, 2021)

---

### 3. Singular Spectrum Analysis (SSA)

**Rating: ⭐⭐⭐⭐**

#### Advantages
- **Trend-Cycle Separation**: Automatically separates trend from cycles
- **Noise Reduction**: Built-in denoising
- **No Stationarity Assumption**: Works with trending data
- **Multivariate Capability**: Can analyze multiple stocks together

#### How It Works
```
1. Embed time series in trajectory matrix
2. Apply Singular Value Decomposition (SVD)
3. Group components into trend, cycles, noise
4. Reconstruct separate components
```

#### Best For
- Separating long-term trend from cycles
- Denoising financial data
- Change-point detection
- Short time series (works with less data than FFT)

#### Python Libraries
- `pySSA`
- `ssg` (Singular Spectrum Analysis)

---

### 4. Variational Mode Decomposition (VMD)

**Rating: ⭐⭐⭐⭐**

#### Advantages
- **Robust to Noise**: Better than EMD for noisy data
- **No Mode Mixing**: Cleaner separation than EMD
- **Mathematical Foundation**: Optimization-based (more principled than EMD)
- **Fixed Number of Modes**: You specify how many cycles to find

#### How It Works
```
Optimization problem:
Minimize bandwidth of each mode while reconstructing original signal
Result: Clean separation of cycles at different scales
```

#### Best For
- Very noisy financial data
- When you know approximately how many cycles exist
- High-frequency trading data
- Robust cycle extraction

#### Python Libraries
- `vmdpy`

---

### 5. MESA (Maximum Entropy Spectral Analysis)

**Rating: ⭐⭐⭐**

#### Advantages
- **Better Frequency Resolution**: Superior to FFT for short data
- **No Window Functions**: No spectral leakage issues
- **Adaptive**: Responds to data characteristics
- **Popular in Trading**: Used by John Ehlers' indicators

#### Disadvantages
- Requires choosing model order
- Can overfit
- Less time localization than wavelets

#### Best For
- Short time series (< 200 points)
- Dominant cycle detection
- Real-time trading systems
- Algorithmic trading

---

## Comparison Table

| Method | Non-Stationary | Time Localization | Adaptivity | Ease of Use | Speed |
|--------|---------------|-------------------|------------|-------------|-------|
| **FFT** | ❌ | ❌ | ❌ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Wavelet** | ✅ | ✅ | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **EMD/HHT** | ✅ | ✅ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| **SSA** | ✅ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| **VMD** | ✅ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| **MESA** | ⭐⭐ | ❌ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |

---

## Recommendations for NVDA Analysis

### Best Choice: Wavelet Transform OR EMD/HHT

#### Why Wavelets for NVDA?
1. **AI Boom Detection**: Can show exactly when NVDA's cycle structure changed (2023-2024)
2. **Time-Varying Cycles**: Quarterly earnings impact varies with AI hype
3. **Regime Changes**: Bull market cycles differ from ranging periods
4. **Scalogram Visualization**: Beautiful time-frequency heatmaps

#### Why EMD/HHT for NVDA?
1. **Fully Adaptive**: No assumptions about NVDA's behavior
2. **Natural Cycles**: Extracts actual market rhythms, not mathematical constructs
3. **Better Forecasting**: Research shows superior prediction accuracy
4. **Nonlinear Market**: Captures feedback loops and herding behavior

### Practical Approach: Use Multiple Methods

**Recommended Workflow:**

```
1. EMD/HHT → Identify natural cycle components
2. Wavelet → Analyze how cycles change over time
3. FFT → Quick validation and comparison
4. VMD → Robust cycle extraction for trading signals
```

---

## For Your NVDA Data Specifically

### Problems with Current FFT Analysis

Looking at your results:
- **Cycle 1: 421 days** → This is just the data length! Not a real cycle
- **Cycle 2: 210 days** → Half the data length (harmonic artifact)
- **Cycle 3: 140 days** → One-third data length (harmonic artifact)

These are likely **spectral leakage artifacts** from the finite data window, not real market cycles!

### What Better Methods Would Show

**EMD/HHT would likely reveal:**
- Pre-AI cycle structure (before Nov 2022)
- AI boom transition period (ChatGPT launch impact)
- Current AI-driven cycles (2023-2024)
- Actual quarterly earnings cycles (60-65 trading days)
- Monthly option expiration cycles (20-21 trading days)

**Wavelet would show:**
- Time-varying strength of quarterly cycle
- Volatility clustering periods
- When cycles break down (news events, earnings surprises)

---

## Implementation Recommendations

### Priority 1: Implement EMD/HHT (HIGHEST IMPACT)
**Why:** Most suited for NVDA's non-stationary, AI-driven behavior

### Priority 2: Implement Wavelet Transform
**Why:** Shows when cycles occur, not just what cycles exist

### Priority 3: Keep FFT as Baseline
**Why:** Fast, simple, good for comparison and validation

---

## Next Steps

Would you like me to:

1. **Implement EMD/HHT analysis** → Best for understanding NVDA's natural cycles
2. **Implement Wavelet analysis** → Best for seeing cycle changes over time
3. **Implement all three and compare** → Most comprehensive understanding
4. **Create a hybrid approach** → Combine strengths of multiple methods

---

## Key Takeaways

### FFT Analysis
✅ **Good for:** Quick overview, validation, stationary signals
❌ **Bad for:** Non-stationary data, time-varying cycles, regime changes
🎯 **NVDA:** Not ideal due to AI boom creating regime change

### Recommended for NVDA
✅ **EMD/HHT** → Adaptive, captures nonlinear dynamics
✅ **Wavelets** → Time-frequency localization
✅ **Combine Both** → Most complete understanding

### Reality Check
Most "cycles" in stock data are:
- **Quasi-periodic** (not perfectly regular)
- **Time-varying** (change frequency/amplitude)
- **Regime-dependent** (different in bull/bear markets)
- **Often weak** (noise dominates signal)

**Best practice:** Use multiple methods, validate with market events, combine with other analysis.

---

## References

1. Huang et al. (2003) "Applications of Hilbert–Huang transform to non-stationary financial time series"
2. Leung et al. (2021) "Financial time series analysis and forecasting with HHT and ML"
3. Tang et al. (2021) "Prediction of Financial Time Series Based on LSTM Using Wavelet Transform"
4. PLOS One (2018) "Improving forecasting accuracy for stock market data using EMD-HW bagging"
