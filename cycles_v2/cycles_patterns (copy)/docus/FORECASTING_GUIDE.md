<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

## Core Development Steps

Design a Python-based cycles analysis app by replicating the Foundation for the Study of Cycles (FSC) app's key modules: scanner for cycle detection, spectrum visualization, watchlists, and data management. Use libraries like Streamlit or Dash for the web UI, Pandas/NumPy for data handling, SciPy for FFT-based cycle analysis, and Plotly for interactive charts.[^1][^2][^3]

## Technical Implementation Steps

1. **Data Ingestion**: Build a search bar supporting Yahoo Finance (yfinance library) with ":yfi" tags and custom CSV uploads requiring 'time' and 'close' columns; parse Unix timestamps.[^2]
2. **Cycle Detection**: Compute periodograms via SciPy's `scipy.signal.periodogram` or Lomb-Scargle for uneven data; calculate Bartels significance, amplitude, strength; default to 850 bars, allow range extension via highs/lows anchoring.[^2]
3. **Visualization Modules**: Render price history (Plotly candlestick), spectrum (peak-highlighted line plot with narrow/tall indicators), and table (sortable by Bartels/length).[^2]
4. **Analysis Tools**: Add spectrum refresh button, cycle selection checkboxes, out-of-sample forecasting with phase/pivot projections.[^2]
5. **Persistence Features**: Implement save "Publish Idea" (SQLite/MongoDB for private/public studies with expiration), watchlists (clusters of symbols showing dominant cycle stats).[^2]
6. **Dashboard Assembly**: Homepage with watchlist panels (phase, next pivot), dominant cycle corner widget; auto-update via scheduled data pulls.[^2]

## Designer Communication Workflow

Present wireframes mirroring the video tutorial: top-left price chart with zoom, top-right spectrum peaks (green triangles for high Bartels), table below for sorting, range tab for data extension. Emphasize intuitive flow—search symbol → select timeframe/cycles → save/watch—for traders spotting strong signals (tall, narrow spectrum peaks).[^2]

**UI Prioritization Table**


| Module | Key Visuals | User Interaction |
| :-- | :-- | :-- |
| Scanner | Price chart, spectrum peaks | Search bar, cycle checkboxes [^2] |
| Watchlist | Symbol list w/ phase/pivot | Cluster creation, add symbols [^2] |
| Save Idea | Modal w/ title/notes/expiry | Public/private toggle [^2] |
| Data Upload | Drag-drop CSV preview | Column validation (time/close) [^2] |

Reference timestamped video sections (e.g., 0:47 search, 12:45 watchlist) for exact layouts; prototype in Figma first.[^2]

<div align="center">⁂</div>

[^1]: https://cycles.org/cycle_app/

[^2]: https://www.youtube.com/watch?v=0dhp6Do3-qg

[^3]: https://docs.marketcycles.blog/books/cycle-tools-app-manual

