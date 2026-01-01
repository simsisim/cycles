import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

np.random.seed(42)

# 1. length and time index
n = 2000
t = np.arange(n)

# 2. five sine waves (period = length, amplitude as given)
waves = [
    {'length': 30,  'ampl': 40},
    {'length': 50,  'ampl': 60},
    {'length': 95,  'ampl': 55},
    {'length': 195, 'ampl': 110},
    {'length': 230, 'ampl': 150},
]

cycles = np.zeros(n)
for w in waves:
    freq = 1.0 / w['length']
    cycles += w['ampl'] * np.sin(2 * np.pi * t * freq)

# 3. four linear trends matching the image:
# 0–800: strong down, 800–1300: flat, 1300–1700: strong up, 1700–2000: strong down

trend = np.zeros(n)

# choose anchors so that overall level is around 1000
start_level   = 1200.0
end_800       = 300.0                 # after first downtrend
flat_level    = end_800               # flat section
end_1700_up   = 2200.0                # after strong up
end_2000_down = 1400.0                # after final down

# segment 1: 0–800
trend[0:800] = np.linspace(start_level, end_800, 800, endpoint=False)

# segment 2: 800–1300 (flat)
trend[800:1300] = flat_level

# segment 3: 1300–1700 (up)
trend[1300:1700] = np.linspace(flat_level, end_1700_up, 400, endpoint=False)

# segment 4: 1700–2000 (down)
trend[1700:2000] = np.linspace(end_1700_up, end_2000_down, 300, endpoint=True)

# fill the missing 1300–1700 indices that weren't set yet (1300 already set, 1700 handled)
trend[800:1300] = flat_level  # ensure continuity

# 4. add noise and center around mean ≈ 1000
noise_std = 30.0   # adjust volatility
noise = np.random.normal(0.0, noise_std, n)

price_raw = trend + cycles + noise

# shift mean to exactly 1000 if you want
price_raw = price_raw - price_raw.mean() + 1000.0

print(f"n={n}, mean={price_raw.mean():.1f}, std={price_raw.std():.1f}")

# 5. plot to visually compare to the image
plt.figure(figsize=(14,5))
plt.plot(t, price_raw, color='green', linewidth=1, label='Price Raw')
plt.title('Synthetic 2000‑point dataset: 4 trends + 5 cycles + noise')
plt.xlabel('Index (bars)')
plt.ylabel('Price')
plt.legend()
plt.tight_layout()
plt.show()

# 6. save for your detrending tests
df = pd.DataFrame({
    'bar': t,
    'price_raw': price_raw,
    'trend_true': trend,
    'cycles_true': cycles,
})
df.to_csv('cycles_2000bars_example.csv', index=False)


# Assume you already created price_raw (length n) as before
n = len(price_raw)
time = np.arange(n)  # X = time index (0..n-1)

df = pd.DataFrame({
    'X': time,
    'Y': price_raw
})

df.to_csv('cycles_dataset_XY.csv', index=False)
print("Saved to cycles_dataset_XY.csv")

