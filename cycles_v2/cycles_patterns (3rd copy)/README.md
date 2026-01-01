# Cycle Analysis Dashboard

A Python-based cycle analysis dashboard that replicates the Foundation for the Study of Cycles (FSC) app functionality. Detect, visualize, and analyze market cycles in historical financial data using FFT-based spectral analysis.

## Features

- **Multi-Source Data Loading**
  - Yahoo Finance API integration (use `:yfi` suffix)
  - Existing market data directory support
  - Custom CSV file uploads
  - Automatic data caching

- **Cycle Detection**
  - FFT-based periodogram analysis
  - Automatic peak detection
  - Bartels significance testing
  - Configurable cycle length ranges (default: 20-500 bars)

- **Interactive Visualizations**
  - Price history charts (candlestick/line)
  - Cycle spectrum visualization
  - Color-coded significance markers
  - Sortable cycle data table

- **Dashboard Features**
  - FSC-style layout (left: charts, right: table)
  - Symbol search with auto-completion
  - Real-time cycle analysis
  - Export capabilities

## Project Structure

```
cycles_patterns/
├── main.py                    # Application entry point
├── config.ini                 # Configuration file
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── database/
│   ├── schema.sql            # Database schema
│   └── db_manager.py         # Database operations
├── src/
│   ├── data/
│   │   ├── data_loader.py    # Multi-source data loading
│   │   └── data_validator.py # Data validation
│   ├── analysis/
│   │   ├── cycle_detector.py # FFT cycle detection
│   │   └── bartels_test.py   # Statistical significance
│   ├── visualization/
│   │   ├── price_chart.py    # Price visualizations
│   │   ├── spectrum_chart.py # Spectrum visualizations
│   │   └── table_component.py # Data tables
│   ├── ui/
│   │   └── dashboard.py      # Main dashboard UI
│   └── utils/
│       └── config_loader.py  # Configuration management
└── data/
    └── cache/                # Cached data files
```

## Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd /home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure settings (optional):**
   Edit `config.ini` to customize:
   - Database path
   - Market data directory path
   - Analysis parameters (bars, cycle ranges)
   - UI preferences

## Usage

### Running the Dashboard

```bash
python main.py
```

Or directly with Streamlit:

```bash
streamlit run src/ui/dashboard.py
```

The dashboard will open in your browser at `http://localhost:8501`

### Using the Dashboard

1. **Search for a Symbol:**
   - Enter a symbol in the search bar (e.g., `AAPL:yfi` for Yahoo Finance)
   - Or select from available symbols in market data
   - Click "Analyze" to load and analyze data

2. **View Results:**
   - **Left Column:** Price history chart and cycle spectrum
   - **Right Column:** Sortable table of detected cycles
   - Cycles are color-coded by Bartels significance

3. **Interpret Cycles:**
   - **Length:** Cycle period in bars
   - **Amplitude:** Cycle magnitude
   - **Strength:** Normalized power (0-1)
   - **Bartels (%):** Statistical significance (higher = more reliable)
   - **Status:** Overall cycle quality assessment
   - **Phase (°):** Current position in cycle (0-360°)

### Data Sources

**Yahoo Finance** (`:yfi` suffix):
```
AAPL:yfi
MSFT:yfi
```

**Market Data Directory:**
- Configured in `config.ini` as `market_data_path`
- Automatically detects available symbols
- Supports CSV files or subdirectories with `data.csv`

**CSV Upload:**
- Must contain 'time' and 'close' columns
- Time can be Unix timestamp or datetime string
- Optional: open, high, low, volume

## Configuration

### config.ini

```ini
[database]
db_path = database/cycles_patterns.db

[data_sources]
market_data_path = /path/to/market_data
enable_yfinance = true
cache_dir = data/cache

[analysis]
default_bars = 850
min_cycle_length = 20
max_cycle_length = 500
bartels_threshold = 49.0

[ui]
app_title = Cycle Analysis Dashboard
layout = wide
theme = dark
```

## Database

The application uses SQLite to store:
- Symbol information
- Historical price data
- Detected cycles
- Watchlists (future feature)
- Saved studies (future feature)
- User settings

Database is automatically initialized on first run.

## Development

### Key Components

**Data Loader (`src/data/data_loader.py`):**
- Handles multiple data sources
- Automatic source detection
- Data caching
- Format standardization

**Cycle Detector (`src/analysis/cycle_detector.py`):**
- FFT-based periodogram computation
- Peak detection algorithm
- Phase calculation using Hilbert transform
- Cycle extraction and forecasting

**Bartels Test (`src/analysis/bartels_test.py`):**
- Statistical significance testing
- Autocorrelation-based validation

**Dashboard (`src/ui/dashboard.py`):**
- Streamlit-based UI
- FSC-style layout implementation
- Interactive visualizations

### Future Features

- [ ] Watchlist management
- [ ] Save/publish ideas
- [ ] Out-of-sample forecasting
- [ ] Phase/pivot projections
- [ ] Multi-symbol comparison
- [ ] Alerts and notifications

## Requirements

- Python 3.8+
- streamlit >= 1.28.0
- pandas >= 2.0.0
- numpy >= 1.24.0
- scipy >= 1.10.0
- plotly >= 5.17.0
- yfinance >= 0.2.28

## References

- [Foundation for the Study of Cycles](https://cycles.org)
- FSC Cycle Tools App Manual
- [FFT-Based Cycle Analysis](https://en.wikipedia.org/wiki/Fourier_analysis)

## License

This project is for educational and research purposes.

## Support

For issues or questions, please refer to the implementation plan and documentation.
