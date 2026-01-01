<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# [https://www.timingsolution.com/Doc/level_1/4.htm](https://www.timingsolution.com/Doc/level_1/4.htm)  - from this can you fingure out a order in a process? I would like to build the same code, but i dont undertand the orider of the model and processes

Yes. That page actually describes a fairly clear processing pipeline you can recreate in code. Below is the ordered workflow, first in “vanilla Spectrum” terms, then how Q‑Spectrum modifies it. This is implementation‑oriented, not GUI‑oriented.[^1]

## High‑level pipeline

The logical order of the model is:

1. Prepare data (choose series, detrend to an oscillator, set sampling).
2. Compute spectrum (periodogram) over a period range.
3. Select “good” cycles from the spectrum.
4. For each selected cycle, build a time‑domain wave (with overtones and FSM).
5. Superpose all cycle waves to form the projection line.
6. Optionally, re‑run spectrum over rolling windows (Multiframe / dominant vs permanent cycles).
7. For Q‑Spectrum, add a Walk‑Forward step to filter cycles by forecast performance.[^1]

Below is the same process broken down more concretely as if you were coding it.

## Step 1 – Input and detrending

1. Load historical price data $P_t$ at consistent sampling (daily, intraday, etc.).[^1]
2. Choose what to forecast: do not use raw price for the spectrum; use an oscillator:
    - e.g. percentage price oscillator, RSI, ADX, volatility, or similar.[^1]
    - Let this detrended series be $X_t$.[^1]
3. Respect Nyquist‑type constraint:
    - Minimal cycle period ≈ 5–7 bars for financial data (e.g. with daily data, ignore cycles shorter than 5–7 days).[^1]

Implementation hint: in code, this means you define a period search range like $[T_{\min}, T_{\max}]$ where $T_{\min} \ge 5$ bars.

## Step 2 – Spectrum (periodogram) calculation

4. Choose a spectral method (classical version):
    - Standard discrete Fourier transform or a related spectral estimator on $X_t$.[^1]
5. For each candidate period $T$ in a grid (e.g. in bars or calendar days converted to frequency):
    - Compute spectral density / “energy” at that frequency.
6. Build a periodogram: x‑axis = period $T$; y‑axis = spectrum density (cycle strength).[^1]

This produces the “spectrogram/periodogram” the text refers to, with peaks corresponding to strong cycles.[^1]

## Step 3 – Cycle selection from spectrum

7. Identify peaks in the periodogram. For each candidate cycle:
    - Height: higher peak ⇒ larger amplitude, more important.[^1]
    - Width: narrower peak ⇒ energy concentrated, more precise cycle.[^1]
8. Apply the documented rules:
    - Choose only high, narrow peaks (“good” cycles).
    - Limit number of cycles to 1–5; more cycles tend to overfit past data and hurt forecasting.[^1]

In code, this is a peak‑finding + ranking step with constraints on peak prominence and width and a hard cap on count.

## Step 4 – FSM (Forecast Stock Memory) – life expectancy

9. For each selected cycle period $T$: estimate its “life expectancy” FSM.[^1]
Conceptually, FSM = number of last completed cycles over which the cycle has been “live” in the recent data.
    - FSM = 3 for a 100‑day cycle ⇒ you verify that the cycle is active in roughly the last $3 \times 100 = 300$ days.[^1]
10. Use FSM in your algorithm to require that:
    - The cycle must show sufficient strength in a rolling window covering the last FSM×T bars.
    - FSM rarely exceeds 7.[^1]

Practically, this is an additional filter: recompute spectrum in a moving window, check that the peak for $T$ remains strong in the last FSM periods.

## Step 5 – Build each cycle’s time‑domain wave

For each surviving cycle $T$:

11. Fit harmonic parameters on the detrended series $X_t$:
    - Fit sine/cosine coefficients to estimate amplitude $A$ and phase $\phi$ of the base wave.[^1]
    - Base form: $w_0(t) = A \sin(2\pi t/T + \phi)$.
12. Add overtones (harmonics) if desired:
    - For k‑th overtone with period $T/k$, estimate its amplitude/phase as well.
    - Enriched wave: $w(t) = \sum_{k=1}^{K} A_k \sin(2\pi k t/T + \phi_k)$.[^1]
    - K=1 ⇒ pure sine; higher K adds detail but eventually becomes “noise/Chaos” if too large.[^1]
13. Optionally weight cycles differently (“cycle weights”):
    - E.g. if a certain cycle is more important, multiply its amplitude by a factor (e.g. 5× for the 145‑day cycle in their example).[^1]

In the GUI they call this “overtones” and “cycle weights”; in code it is just a truncated Fourier series with custom amplitudes.

## Step 6 – Superposition (projection line)

14. For each time point $t$ (including future points where you want a forecast):
    - Compute each cycle’s wave value $w_j(t)$ (with its own $T_j$, overtones, FSM‑validated parameters).
15. Sum all cycles to form the projection line:
    - $P_{\text{proj}}(t) = \sum_{j=1}^{N} w_j(t)$, where $N \le 5$.[^1]
16. Optionally rescale or shift this composite oscillator to overlay on price (e.g. standardize or regress it to price/returns if you want to map it back).[^1]

This is exactly the “superposition of several cycles” described in the text.[^1]

## Step 7 – Dominant vs permanent \& recalculation

17. Default mode: dominant cycles.
    - Perform the above on a relatively recent window; as new data arrives, recompute the periodogram and re‑select cycles (Multiframe technology).[^1]
18. Permanent cycles mode:
    - Run the spectrum on very long history (e.g. DJIA 1885–2014) and pick cycles that are stable across the whole sample (e.g. 40‑month Kitchen cycle).[^1]

In code this is mostly about how long the window is and whether you require stability across windows when filtering cycles.

## Step 8 – Q‑Spectrum (adding Walk‑Forward / anti–curve‑fitting)

Q‑Spectrum modifies the pipeline mainly in the selection step:

19. Split history into in‑sample and out‑of‑sample segments (Walk Forward Analysis).[^1]
20. For each candidate period $T$ (or each peak region):
    - Estimate cycle parameters on an in‑sample window.
    - Project forward into an out‑of‑sample window.
    - Score forecasting quality (e.g. correlation, directional accuracy, or profit metric).
21. Keep only cycles that show robust out‑of‑sample performance (“suitable for trading”), not just high in‑sample spectral power.[^1]
22. Additional phenomenological filter: confirm cycles by multiples.[^1]
    - Example: a 273.3‑day cycle is considered stronger if its double (546.6 days) and quadruple (1093 days) also appear (even as small peaks).
23. After this extra selection, you again build time‑domain waves and superpose them as before to get the Q‑Spectrum projection line.[^1]

This is the main anti–curve‑fitting element: cycles must both show spectral strength and survive walk‑forward testing.

## Step 9 – Intraday \& Turbo Cycles

24. For intraday data:
    - Use “price bar metric” for period definitions (periods in bars rather than calendar time).[^1]
25. Turbo Cycles module is just an automated version of the above:
    - Automatically computes the spectrum, picks the most important cycles, and builds the superposition projection line in real time as new bars arrive.[^1]

You can think of Turbo Cycles as: “run Steps 2–6 continuously in a streaming fashion with automatic peak selection.”

***

If you want, the next step can be to translate this into pseudocode or into a concrete implementation plan (e.g. Python + NumPy/SciPy) for a simple Spectrum and then an extended Q‑Spectrum version.

<div align="center">⁂</div>

[^1]: https://www.timingsolution.com/Doc/level_1/4.htm

