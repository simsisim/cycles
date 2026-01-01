import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import sparse
from scipy.sparse.linalg import spsolve

# -------------------------------------------------
# Load your dataset
# -------------------------------------------------
df = pd.read_csv("cycles_dataset_XY.csv")
# adjust column names if needed
if "Y" in df.columns:
    price = df["Y"].values
elif "close" in df.columns:
    price = df["close"].values
elif "price_raw" in df.columns:
    price = df["price_raw"].values
else:
    raise ValueError("No price column found (Y / close / price_raw).")

n = len(price)
x = np.arange(n)

# -------------------------------------------------
# HP + boosting implementation (matrix version)
# -------------------------------------------------
def hp_trend(y, lam: float) -> np.ndarray:
    n = len(y)
    I = sparse.eye(n)
    D2 = sparse.diags([1, -2, 1], [0, 1, 2], shape=(n-2, n))
    A = I + lam * (D2.T @ D2)
    return spsolve(A, y)

def boosted_hp_trend(y, lam: float, k: int) -> np.ndarray:
    """
    Boosted HP: apply HP to residuals k times and recombine.
    Trend_k = y - residual_k
    """
    residual = y.copy()
    total_trend = np.zeros_like(y)
    for _ in range(k):
        trend_i = hp_trend(residual, lam)
        total_trend += trend_i
        residual -= trend_i
    return total_trend  # final boosted trend

# -------------------------------------------------
# Different λ and k to study
# -------------------------------------------------
configs = [
    (1e8,    120, "λ=1e8,   k=120"),
    (5e8,    120, "λ=5e8,   k=120"),
    (1e9,    120, "λ=1e9,   k=120"),
    (5e9,    120, "λ=5e9,   k=120"),   # near “single big curve”
    (1e10,   120, "λ=1e10,  k=120"),   # essentially global cubic-like trend
]




trends = []
for lam, k, label in configs:
    tr = boosted_hp_trend(price, lam, k)
    trends.append((tr, label))

# -------------------------------------------------
# Plot similar to the video: price (green) + trend (mustard)
# -------------------------------------------------
fig, axes = plt.subplots(len(trends), 1, figsize=(14, 10), sharex=True)

for ax, (trend, label) in zip(axes, trends):
    ax.plot(x, price, color="green", lw=0.8, label="Price Raw")
    ax.plot(x, trend, color="#d4a017", lw=2.0, label=f"HP Trend {label}")
    ax.set_ylabel("Price")
    ax.legend(loc="upper left")
    ax.grid(True, alpha=0.2)

axes[-1].set_xlabel("Bars")

plt.suptitle("HP Detrending with Different λ and Boosting k", fontsize=14)
plt.tight_layout(rect=[0, 0.03, 1, 0.96])
plt.show()

