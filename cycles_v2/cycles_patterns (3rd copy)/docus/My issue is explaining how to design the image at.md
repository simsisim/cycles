<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

## Corrected Layout Design Document

**Correction**: At 7:50 timestamp, the **RIGHT COLUMN** displays the **Cycle Spectrum in TABLE FORMAT** (not controls). Here's the updated explanation:

***

## Accurate 7:50 Layout Structure

```
┌─────────────────────────────────────────────────────────┐
│                    HEADER: Symbol Search Bar             │
│                    "AAPL:yfi"                            │
└─────────────────────────────────────────────────────────┘

┌────────────────────────────┬────────────────────────────┐
│      LEFT COLUMN (65%)      │    RIGHT COLUMN (35%)      │
│                            │                            │
│  ┌──────────────────────┐  │  ┌──────────────────────┐  │
│  │ ROW 1: PRICE CHART   │  │  │ CYCLE SPECTRUM       │  │
│  │ (Historical Close)   │  │  │ TABLE FORMAT         │  │
│  │ - Candlestick/Line   │  │  │                      │  │
│  │ - Zoom/Pan           │  │  │ ┌──────────────────┐ │  │
│  │ - Date range slider  │  │  │ │ Length │ Amplit.  │ │  │
│  └──────────────────────┘  │  │ │ Streng │ Bartels  │ │  │
│                            │  │ │ Status │ Phase    │ │  │
│  ┌──────────────────────┐  │  │ │ 85    │ 45.3    │ │  │
│  │ ROW 2: CYCLE         │  │  │ │ 0.92  │ 92%     │ │  │
│  │ SPECTRUM GRAPH       │  │  │ │ Active│ +12°    │ │  │
│  │ - FFT peaks          │  │  │ └──────────────────┘ │  │
│  │ - Tall/narrow peaks  │  │  │ [Sort: Bartels ▼]    │  │
│  │ - Green triangles    │  │  │                      │  │
│  └──────────────────────┘  │  └──────────────────────┘  │
└────────────────────────────┴────────────────────────────┘
```


## Updated Designer Instructions

### **LEFT COLUMN (65%) - Visual Analysis**

```
Row 1: PRICE HISTORY CHART
├── Candlestick of closing prices
├── Zoom controls (drag to select)
├── Date range selector (850 bars default)
└── Cycle overlays (when selected from table)

Row 2: CYCLE SPECTRUM GRAPH  
├── X-axis: Cycle Length (20-500 bars)
├── Y-axis: Power/Magnitude
├── Line plot (spectrum curve)
├── Peak markers (green triangles = high Bartels)
└── Hover shows [Length, Amplitude, Bartels]
```


### **RIGHT COLUMN (35%) - CYCLE SPECTRUM TABLE**

**Exact columns from 7:50 video:**

```
Length | Amplitude | Strength | Bartels | Status | Phase
85     | 45.32     | 0.92     | 92%     | Active | +12°
56     | 32.10     | 0.78     | 71%     | Active | -5°
153    | 67.50     | 0.85     | 68%     | Active | +8°
```

**Table Features:**

- **Sortable headers** (click Bartels to sort high→low)
- **Color-coded Bartels** (green >80%, yellow 50-80%, red <50%)
- **Clickable rows** → selects cycle for price chart overlay
- **Real-time updates** when spectrum refreshes

***

## Updated Streamlit Code

```python
# Two-column layout matching 7:50 exactly
col_left, col_right = st.columns([0.65, 0.35])

with col_left:
    st.subheader("📈 Price History & 🔍 Cycle Spectrum")
    
    # ROW 1: Price Chart (Top of left column)
    fig_price = create_price_chart(df)
    st.plotly_chart(fig_price, height=350, use_container_width=True)
    
    # ROW 2: Spectrum Graph (Bottom of left column)  
    fig_spectrum = create_spectrum_chart(close_prices, cycles_df)
    st.plotly_chart(fig_spectrum, height=300, use_container_width=True)

with col_right:
    st.subheader("📊 Cycle Spectrum Table")
    
    # RIGHT COLUMN: TABLE FORMAT (Exact 7:50 layout)
    cycle_table = cycles_df[['length', 'amplitude', 'strength', 'bartels', 'status', 'phase']].round(2)
    
    st.dataframe(
        cycle_table.sort_values('bartels', ascending=False),
        use_container_width=True,
        column_config={
            "length": st.column_config.NumberColumn("Length", format="%d"),
            "amplitude": st.column_config.NumberColumn("Amplitude"),
            "strength": st.column_config.NumberColumn("Strength", format="%.2f"),
            "bartels": st.column_config.ProgressColumn("Bartels", min_value=0, max_value=100),
            "status": st.column_config.TextColumn("Status"),
            "phase": st.column_config.NumberColumn("Phase", format="%.0f°"),
        },
        height=650  # Full height to match video
    )
```


## Designer Wireframe Instructions

**Send this to your designer:**

```
SPECIFIC 7:50 LAYOUT:

LEFT COLUMN (2/3 width):
┌─────────────────────────────┐
│ PRICE CHART (candlesticks)  │ ← 55% height
│ [zoom controls]             │
├─────────────────────────────┤
│ SPECTRUM GRAPH (peaks)      │ ← 45% height
│ [tall peaks, green △]       │
└─────────────────────────────┘

RIGHT COLUMN (1/3 width):  
┌─────────────────────────────┐
│ Cycle Spectrum Table        │ ← 100% height
│ Length | Ampl | Str | Bartels│
│  85   | 45.3 | 0.92| 92%    │
│  56   | 32.1 | 0.78| 71%    │
│ [sortable headers]          │
└─────────────────────────────┘

INTERACTIONS:
1. Click table row → overlay cycle on PRICE CHART
2. Sort Bartels column → strongest cycles rise to top
3. Green Bartels % = statistically significant (>49%)
4. Hover spectrum peaks → highlight matching table row
```

**Key Visual Priority**: Table takes **full right column height** (no controls above/below), exactly like 7:50 video.[^1]

Would you like me to update the full design document with this corrected layout?

<div align="center">⁂</div>

[^1]: https://www.youtube.com/watch?v=0dhp6Do3-qg

