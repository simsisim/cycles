import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# --- 1. Synthetic data with 345-bar cycle ---
np.random.seed(0)
N = 2000
T = 345

t = np.arange(N)
trend = 0.01 * t
cycle_345 = 5 * np.sin(2 * np.pi * t / T)
noise = np.random.normal(scale=1.0, size=N)
price = 100 + trend + cycle_345 + noise

# --- 2. FFT band-pass around 345-bar period ---
freqs = np.fft.rfftfreq(N, d=1.0)
fft_price = np.fft.rfft(price)

f_target = 1.0 / T
band_width = 1.0 / 200  # adjust for narrower/wider band

mask = (freqs >= (f_target - band_width)) & (freqs <= (f_target + band_width))
fft_cycle = np.zeros_like(fft_price, dtype=complex)
fft_cycle[mask] = fft_price[mask]

cycle_component = np.fft.irfft(fft_cycle, n=N)

# --- 3. Plot and save as PNG ---
plt.figure(figsize=(10, 6))
plt.plot(t, price, label='Price', alpha=0.5)
plt.plot(t, cycle_component, label='Extracted 345-bar cycle', linewidth=2)
plt.legend()
plt.xlabel('Bar')
plt.ylabel('Value')
plt.title('Price vs Extracted 345-bar Cycle')
plt.tight_layout()
plt.savefig('cycle_345_example.png', dpi=150)  # writes PNG to current directory
plt.show()

