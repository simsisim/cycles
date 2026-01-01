import numpy as np
import matplotlib.pyplot as plt

# --- 1. Synthetic data with theoretical 345-bar cycle ---
np.random.seed(0)
N = 2000
T = 345

t = np.arange(N)
trend = 0.01 * t
cycle_345_true = 5 * np.sin(2 * np.pi * t / T)
noise = np.random.normal(scale=1.0, size=N)
price = 100 + trend + cycle_345_true + noise

# --- 2. Extract 345-bar cycle via FFT band-pass ---
freqs = np.fft.rfftfreq(N, d=1.0)
fft_price = np.fft.rfft(price)

f_target = 1.0 / T
band_width = 1.0 / 200  # adjust to taste

mask = (freqs >= (f_target - band_width)) & (freqs <= (f_target + band_width))
fft_cycle = np.zeros_like(fft_price, dtype=complex)
fft_cycle[mask] = fft_price[mask]

cycle_345_extracted = np.fft.irfft(fft_cycle, n=N)

# --- 3. Plot theoretical vs extracted cycles only (no price) ---
plt.figure(figsize=(10, 6))
plt.plot(t, cycle_345_true, label='Theoretical 345-bar cycle', linewidth=2)
plt.plot(t, cycle_345_extracted - np.mean(cycle_345_extracted),
         label='Extracted 345-bar cycle (demeaned)', linewidth=2, alpha=0.7)
plt.legend()
plt.xlabel('Bar')
plt.ylabel('Value')
plt.title('Theoretical vs Extracted 345-bar Cycle')
plt.tight_layout()
plt.savefig('cycle_345_compare.png', dpi=150)  # PNG file
plt.show()

