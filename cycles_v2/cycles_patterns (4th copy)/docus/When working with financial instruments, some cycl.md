<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# When working with financial instruments, some cycles fit the price chart better than others. It is possible to collect all these cycles and compare how they fit the data. This is represented by a graph that shows the length of the cycle versus how well it fits the financial instrument. A graph like this is called a spectrogram.

A sample of a spectrogram produced by Timing Solution software is shown below:

This spectrogram is also called a periodogram. The X axis on this diagram corresponds to the period of the cycle, while Y is the strength of this cycle (more exactly, spectrum density). The highest peaks on this chart indicate cycles that are the strongest in this data set (in other words, they fit the analysed data the best way). The spectrogram simplifies our life: when we have it, our task is only picking up these top cycles and asking the program to make a projection line based on these selected cycles. How to excatly calculate the strength?

“Strength” on the Y‑axis is the **spectral power (or amplitude) of a sinusoidal component at a given period**, computed from a harmonic/spectral transform of your detrended series. In practice, you can implement it almost exactly like a standard Fourier/periodogram estimate.

## What “strength” means mathematically

You first transform your detrended time series $X_t$ (e.g. PPO, RSI, etc., not raw price) into the frequency/period domain. For each candidate period $T$ (frequency $f = 1/T$) you estimate how much of a sine/cosine of that period is present in the data:[^1]

- Fit a harmonic of period $T$:
$X_t \approx A_T \sin(2\pi f t) + B_T \cos(2\pi f t)$
- The **cycle strength** at period $T$ is derived from these coefficients:
$\text{Power}(T) = A_T^2 + B_T^2$ (or a scaled version of this)
or equivalently amplitude $=\sqrt{A_T^2 + B_T^2}$.[^2][^3]

This “power” or amplitude is what appears on the Y‑axis as spectrum density: higher value ⇒ that period’s sine wave explains more variance of $X_t$, hence “fits the data better”.[^4][^1]

## How to compute it in code (conceptually)

For a series $X_0, \dots, X_{N-1}$ sampled at equal time steps:

1. Option A – Use a standard FFT‑based periodogram:

- Compute the discrete Fourier transform $X(f_k)$.
- Strength at frequency $f_k$:
$\text{PSD}(f_k) = \frac{1}{N} |X(f_k)|^2$.[^2][^3]
- Convert $f_k$ to period $T_k = 1/f_k$; plot $T_k$ on X‑axis, PSD on Y‑axis.

2. Option B – Direct sinusoidal regression for specific periods:

For each trial period $T$ in a grid:

- Build regressors:
$s_t = \sin(2\pi t/T)$, $c_t = \cos(2\pi t/T)$.
- Regress $X_t$ on $s_t, c_t$ (ordinary least squares) to estimate $A_T, B_T$.
- Define strength as $A_T^2 + B_T^2$ (or its square root).

That gives a periodogram where each point is directly “how much energy is concentrated at this cycle length”.[^5][^4]

## Why this matches Timing Solution’s description

- They say Y‑axis is “spectrum density” and peaks show cycles that “fit the analysed data the best way”, which is exactly the definition of spectral power/amplitude at that frequency in standard spectral analysis.[^6][^1][^4]
- Their later steps (picking narrow, high peaks; adding overtones; superposing cycles) all assume you already have $A_T, B_T$ or an equivalent amplitude measure from such a spectrum.[^1]

If you tell which language you code in (Python, C\#, etc.), a minimal code skeleton for this regression‑style strength calculation can be provided.

<div align="center">⁂</div>

[^1]: https://www.timingsolution.com/Doc/level_1/4.htm

[^2]: https://www.mathworks.com/help/signal/ref/periodogram.html

[^3]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html

[^4]: https://stats.libretexts.org/Bookshelves/Advanced_Statistics/Time_Series_Analysis_(Aue)/4:_Spectral_Analysis/4.2:_The_Spectral_Density_and_the_Periodogram

[^5]: https://vlyubchich.github.io/tsar/l13_spectral.html

[^6]: https://timingsolution.com/Doc/level_1/4.htm

