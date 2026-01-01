import numpy as np
import pandas as pd
from scipy import signal
import matplotlib.pyplot as plt

# ======================================================
# 0. Load or define your price series
# ======================================================

# Example synthetic series (replace with your own data)
np.random.seed(0)
N = 2000
T_true = 147  # true cycle for the synthetic example

t = np.arange(N)
trend_true = 0.001 * t
cycle_true = 5 * np.sin(2 * np.pi * t / T_true)
noise = np.random.normal(scale=1.0, size=N)
price = 100 + trend_true + cycle_true + noise

# If using pandas Series:
# price = df['Close'].values
# t = np.arange(len(price))

# ======================================================
# 1. Detrend price (log-price minus linear trend)
# ======================================================

log_price = np.log(price)
t = np.arange(len(log_price))

A = np.vstack([np.ones_like(t), t]).T
coef, _, _, _ = np.linalg.lstsq(A, log_price, rcond=None)
trend = A @ coef
x = log_price - trend          # detrended series

# ======================================================
# 2. Band-pass filter around target period
# ======================================================

T = 147                        # target cycle length, change as needed
fs = 1.0                       # 1 bar per sample

# Choose period band, e.g. 120–190 bars around 147
f_low  = 1.0 / 190
f_high = 1.0 / 120

b, a = signal.butter(
    N=4,
    Wn=[f_low, f_high],
    btype='bandpass',
    fs=fs
)

price_comp = signal.filtfilt(b, a, x)   # "component price" (blue)

# ======================================================
# 3. Fit sine of period T to the component
# ======================================================

omega = 2 * np.pi / T
sine   = np.sin(omega * t)
cosine = np.cos(omega * t)

B = np.vstack([sine, cosine]).T
beta, _, _, _ = np.linalg.lstsq(B, price_comp, rcond=None)
a_sin, b_cos = beta

A_fit = np.sqrt(a_sin**2 + b_cos**2)      # fitted amplitude
phi   = np.arctan2(b_cos, a_sin)         # fitted phase

theor_cycle = A_fit * np.sin(omega * t + phi)  # theoretical cycle (red)

# ======================================================
# 4. Plot: top = price, bottom = cycles
# ======================================================

print(f"Estimated amplitude for T={T} bars: {A_fit:.4f}")

fig, (ax_price, ax_cycle) = plt.subplots(
    nrows=2, ncols=1, figsize=(12, 8), sharex=True,
    gridspec_kw={'height_ratios': [2, 1]}
)

# Top panel: real price
ax_price.plot(t, price, label='Price', color='black')
ax_price.set_ylabel('Price')
ax_price.set_title('Price and Extracted Cycle')
ax_price.legend(loc='upper left')
ax_price.grid(True, alpha=0.3)

# Bottom panel: component vs theoretical cycle
ax_cycle.plot(t, price_comp, label='Filtered price component (blue)', color='steelblue', alpha=0.8)
ax_cycle.plot(t, theor_cycle, label=f'Theoretical {T}-bar cycle (red), A={A_fit:.2f}',
              color='red', linewidth=2)
ax_cycle.axhline(0, color='k', linewidth=0.5)
ax_cycle.set_xlabel('Bar')
ax_cycle.set_ylabel('Cycle units')
ax_cycle.legend(loc='upper left')
ax_cycle.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

