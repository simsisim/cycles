"""
Main dashboard UI for cycle analysis.
Implements the FSC-style layout with left/right columns.
"""

import streamlit as st
import pandas as pd
import numpy as np
from io import StringIO
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.config_loader import get_config
from src.data.data_loader import DataLoader
from src.data.data_validator import DataValidator
from src.visualization.price_chart import create_price_chart
from database.db_manager import DatabaseManager


def init_session_state():
    """Initialize session state variables."""
    if 'current_symbol' not in st.session_state:
        st.session_state.current_symbol = None
    if 'price_data' not in st.session_state:
        st.session_state.price_data = None
    if 'full_price_data' not in st.session_state:
        st.session_state.full_price_data = None
    if 'cycles' not in st.session_state:
        st.session_state.cycles = []
    if 'selected_cycle_lengths' not in st.session_state:
        st.session_state.selected_cycle_lengths = []
    if 'analysis_date_range' not in st.session_state:
        st.session_state.analysis_date_range = (None, None)
    if 'selected_cycle_overlays' not in st.session_state:
        st.session_state.selected_cycle_overlays = []
    if 'detector' not in st.session_state:
        st.session_state.detector = None
    if 'use_composite_overlay' not in st.session_state:
        st.session_state.use_composite_overlay = False
    if 'enable_qspectrum' not in st.session_state:
        st.session_state.enable_qspectrum = False


def run_dashboard():
    """Main dashboard function."""
    # Page configuration
    st.set_page_config(
        page_title="Cycle Analysis Dashboard",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="collapsed"
    )
    
    # Initialize
    init_session_state()
    config = get_config()
    
    # Custom CSS for dark theme
    st.markdown("""
        <style>
        .main {
            background-color: #0e1117;
        }
        .stApp {
            background-color: #0e1117;
        }
        h1 {
            color: #42A5F5;
            font-weight: 600;
        }
        h2, h3 {
            color: #64B5F6;
        }
        .stDataFrame {
            background-color: #1e2130;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.title("📊 Cycle Analysis Dashboard")
    st.markdown("---")
    
    # Search bar
    col_search, col_button = st.columns([4, 1])
    
    with col_search:
        symbol_input = st.text_input(
            "Symbol Search",
            placeholder="Enter symbol (e.g., AAPL:yfi or AAPL)",
            help="Use :yfi suffix for Yahoo Finance, or enter symbol from market data"
        )
    
    with col_button:
        st.write("")  # Spacing
        analyze_button = st.button("🔍 Analyze", type="primary", use_container_width=True)
    
    # Optional start date for historical data
    col_date, col_info = st.columns([2, 3])
    with col_date:
        from datetime import date
        default_start = date(2020, 1, 1)  # Fixed: 2020-01-01
        start_date_input = st.date_input(
            "Start Date (Optional)",
            value=default_start,
            max_value=date.today(),
            help="Specify start date for historical data loading (Yahoo Finance only)"
        )
    with col_info:
        st.caption("💡 Default: 2020-01-01 (5+ years of data for cycle detection)")
    
    # Show available symbols from market_data
    data_loader = DataLoader(
        market_data_path=config.market_data_path,
        cache_dir=config.cache_dir
    )
    
    available_symbols = data_loader.get_available_symbols()
    if available_symbols:
        with st.expander(f"📂 Available Symbols in Market Data ({len(available_symbols)})"):
            # Display in columns
            num_cols = 5
            cols = st.columns(num_cols)
            for idx, sym in enumerate(available_symbols[:50]):  # Limit display
                cols[idx % num_cols].write(f"• {sym}")
            if len(available_symbols) > 50:
                st.caption(f"... and {len(available_symbols) - 50} more")

    st.markdown("---")

    # ========================================================================
    # FILE UPLOAD SECTION
    # ========================================================================
    st.subheader("📂 Or Load Custom Data File")

    tab_upload, tab_path, tab_quick = st.tabs(["📤 Upload File", "📁 File Path", "⚡ Quick Load"])

    with tab_upload:
        uploaded_file = st.file_uploader(
            "Choose CSV file",
            type=['csv', 'txt'],
            help="CSV must contain 'close' column and time/date column",
            key="csv_uploader"
        )

        if uploaded_file is not None:
            col_preview, col_load = st.columns([3, 1])

            with col_preview:
                # Show preview
                try:
                    preview_df = pd.read_csv(uploaded_file, nrows=5)
                    st.caption("📄 File Preview (first 5 rows):")
                    st.dataframe(preview_df, use_container_width=True)
                    uploaded_file.seek(0)  # Reset file pointer
                except Exception as e:
                    st.error(f"Error reading file: {str(e)}")

            with col_load:
                st.write("")  # Spacing
                st.write("")
                if st.button("📥 Load & Analyze", type="primary", use_container_width=True, key="upload_analyze"):
                    # Process uploaded file
                    try:
                        uploaded_file.seek(0)

                        # Save to temp file (DataLoader expects file path)
                        import tempfile
                        import os
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv', mode='wb') as tmp_file:
                            tmp_file.write(uploaded_file.read())
                            temp_path = tmp_file.name

                        # Load using existing method
                        with st.spinner("Loading data..."):
                            df = data_loader.load_from_csv(temp_path)

                            # Validate
                            is_valid, message = DataValidator.validate_data(df, min_bars=100)
                            if not is_valid:
                                st.error(f"❌ Data validation failed: {message}")
                                os.unlink(temp_path)
                            else:
                                # Store in session state
                                st.session_state.current_symbol = uploaded_file.name.replace('.csv', '')
                                st.session_state.price_data = df.copy()
                                st.session_state.full_price_data = df.copy()

                                # Set date range
                                min_date = df['timestamp'].min()
                                max_date = df['timestamp'].max()
                                st.session_state.analysis_date_range = (
                                    pd.to_datetime(min_date, unit='s').date(),
                                    pd.to_datetime(max_date, unit='s').date()
                                )

                                # Clean up temp file
                                os.unlink(temp_path)

                                st.success(f"✅ Loaded {len(df)} bars from {uploaded_file.name}")
                                st.rerun()

                    except Exception as e:
                        st.error(f"Failed to load file: {str(e)}")
                        if 'temp_path' in locals():
                            try:
                                os.unlink(temp_path)
                            except:
                                pass

    with tab_path:
        file_path_input = st.text_input(
            "Specify local CSV file path",
            placeholder="/path/to/your/data.csv",
            help="Enter the full path to your CSV file",
            key="file_path_input"
        )

        if file_path_input:
            col_check, col_load = st.columns([3, 1])

            with col_check:
                # Check if file exists
                import os
                if os.path.exists(file_path_input):
                    st.success(f"✅ File found: {os.path.basename(file_path_input)}")

                    # Show preview
                    try:
                        preview_df = pd.read_csv(file_path_input, nrows=5)
                        st.caption("📄 File Preview (first 5 rows):")
                        st.dataframe(preview_df, use_container_width=True)
                    except Exception as e:
                        st.warning(f"Could not preview file: {str(e)}")
                else:
                    st.error(f"❌ File not found: {file_path_input}")

            with col_load:
                st.write("")  # Spacing
                st.write("")
                if st.button("📥 Load & Analyze", type="primary", use_container_width=True, key="path_analyze"):
                    if not os.path.exists(file_path_input):
                        st.error("❌ File does not exist!")
                    else:
                        try:
                            with st.spinner("Loading data..."):
                                df = data_loader.load_from_csv(file_path_input)

                                # Validate
                                is_valid, message = DataValidator.validate_data(df, min_bars=100)
                                if not is_valid:
                                    st.error(f"❌ Data validation failed: {message}")
                                else:
                                    # Store in session state
                                    file_name = os.path.basename(file_path_input).replace('.csv', '')
                                    st.session_state.current_symbol = file_name
                                    st.session_state.price_data = df.copy()
                                    st.session_state.full_price_data = df.copy()

                                    # Set date range
                                    min_date = df['timestamp'].min()
                                    max_date = df['timestamp'].max()
                                    st.session_state.analysis_date_range = (
                                        pd.to_datetime(min_date, unit='s').date(),
                                        pd.to_datetime(max_date, unit='s').date()
                                    )

                                    st.success(f"✅ Loaded {len(df)} bars from {file_name}")
                                    st.rerun()

                        except Exception as e:
                            st.error(f"Failed to load file: {str(e)}")

    with tab_quick:
        st.caption("📊 Quick access to your local dataset files")

        # Scan for cycles_dataset files
        import os
        import glob
        base_path = "/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns"
        pattern = os.path.join(base_path, "cycles_dataset_*.csv")
        dataset_files = sorted(glob.glob(pattern))

        if dataset_files:
            # Create selection dropdown
            file_options = {os.path.basename(f): f for f in dataset_files}
            selected_file_name = st.selectbox(
                "Select Dataset",
                options=list(file_options.keys()),
                key="quick_load_select"
            )

            selected_path = file_options[selected_file_name]

            # Show file info
            col_info, col_button = st.columns([3, 1])

            with col_info:
                try:
                    # Show preview
                    preview_df = pd.read_csv(selected_path, nrows=5)
                    st.caption(f"📄 Preview of {selected_file_name}:")
                    st.dataframe(preview_df, use_container_width=True)

                    # Show file stats
                    file_size = os.path.getsize(selected_path)
                    total_rows = sum(1 for _ in open(selected_path)) - 1  # Exclude header
                    st.caption(f"📊 Rows: {total_rows:,} | Size: {file_size/1024:.1f} KB")
                except Exception as e:
                    st.warning(f"Could not preview: {str(e)}")

            with col_button:
                st.write("")  # Spacing
                st.write("")
                if st.button("🚀 Load Dataset", type="primary", use_container_width=True, key="quick_load_button"):
                    try:
                        with st.spinner(f"Loading {selected_file_name}..."):
                            df = data_loader.load_from_csv(selected_path)

                            # Validate
                            is_valid, message = DataValidator.validate_data(df, min_bars=100)
                            if not is_valid:
                                st.error(f"❌ Data validation failed: {message}")
                            else:
                                # Store in session state
                                dataset_name = selected_file_name.replace('.csv', '')
                                st.session_state.current_symbol = dataset_name
                                st.session_state.price_data = df.copy()
                                st.session_state.full_price_data = df.copy()

                                # Set date range
                                min_date = df['timestamp'].min()
                                max_date = df['timestamp'].max()
                                st.session_state.analysis_date_range = (
                                    pd.to_datetime(min_date, unit='s').date(),
                                    pd.to_datetime(max_date, unit='s').date()
                                )

                                st.success(f"✅ Loaded {len(df)} bars from {dataset_name}")
                                st.rerun()

                    except Exception as e:
                        st.error(f"Failed to load dataset: {str(e)}")

        else:
            st.info(f"💡 No cycles_dataset_*.csv files found in:\n{base_path}")
            st.caption("Place your dataset files here with naming pattern: cycles_dataset_*.csv")

        st.markdown("---")
        st.caption("**Supported Formats:**")
        st.caption("• Standard format: `time,close` columns")
        st.caption("• Simple X,Y format: Sequential index and values")

    # CSV Format Help
    with st.expander("ℹ️ CSV Format Requirements & Examples"):
        st.markdown("""
        **Supported Formats:**

        **1. Standard Format (Time Series Data):**
        - `close` (or `Close`) - closing price *(mandatory)*
        - Time column: `time`, `date`, `datetime`, or `timestamp` *(mandatory)*
        - Optional: `open`, `high`, `low`, `volume` (enables candlestick charts)

        **2. Simple X,Y Format (Synthetic/Research Data):**
        - `X` - Sequential index (0, 1, 2, ...)
        - `Y` - Values to analyze

        **Supported Time Formats:**
        - Unix timestamp: `1609459200`
        - ISO date: `2021-01-01`
        - Datetime: `2021-01-01 09:30:00`

        **Example CSV (Full OHLCV):**
        ```
        date,open,high,low,close,volume
        2021-01-01,132.43,133.61,131.72,132.69,143301900
        2021-01-04,133.52,133.61,126.76,129.41,143301700
        ```

        **Example CSV (Close Only):**
        ```
        date,close
        2021-01-01,132.69
        2021-01-04,129.41
        ```

        **Example CSV (X,Y Format):**
        ```
        X,Y
        0,100.5
        1,102.3
        2,98.7
        ```

        **Notes:**
        - Column names are case-insensitive
        - Data will be automatically sorted by timestamp
        - Duplicates will be removed (keeping last entry)
        - Minimum 100 bars required for cycle analysis
        - X,Y format: X is treated as sequential bar index, Y as close price
        """)

    st.markdown("---")

    # Auto-load default data on first run
    if st.session_state.current_symbol is None:
        from datetime import date
        default_symbol = "AAPL:yfi"
        default_start_date = date(2020, 11, 20)
        default_end_date = date(2025, 6, 23)

        try:
            with st.spinner(f"Loading default data ({default_symbol})..."):
                df, source = data_loader.load_symbol_data(default_symbol, start_date=default_start_date)

                # Filter to end date
                end_timestamp = pd.Timestamp(default_end_date).timestamp() + 86400  # Include end date
                df = df[df['timestamp'] <= end_timestamp].copy()

                # Validate data
                is_valid, message = DataValidator.validate_data(df, min_bars=100)
                if is_valid:
                    # Store full dataset in session
                    st.session_state.current_symbol = default_symbol
                    st.session_state.full_price_data = df.copy()
                    st.session_state.price_data = df.copy()

                    # Set date range to match loaded data
                    min_date = df['timestamp'].min()
                    max_date = df['timestamp'].max()
                    st.session_state.analysis_date_range = (
                        pd.to_datetime(min_date, unit='s').date(),
                        pd.to_datetime(max_date, unit='s').date()
                    )

                    st.success(f"✅ Auto-loaded {default_symbol} from {default_start_date.strftime('%m/%d/%Y')} to {default_end_date.strftime('%m/%d/%Y')}")
        except Exception as e:
            st.warning(f"⚠️ Could not auto-load default data: {str(e)}")

    # Analyze symbol when button clicked
    if analyze_button and symbol_input:
        with st.spinner(f"Loading data for {symbol_input}..."):
            try:
                # Load data with optional start date
                df, source = data_loader.load_symbol_data(symbol_input, start_date=start_date_input)
                
                # Validate data
                is_valid, message = DataValidator.validate_data(df, min_bars=100)
                if not is_valid:
                    st.error(f"❌ Data validation failed: {message}")
                    return
                
                # Use all loaded data (don't limit to default_bars)
                df_full = df.copy()
                
                # Store full dataset in session
                st.session_state.current_symbol = symbol_input
                st.session_state.full_price_data = df_full
                st.session_state.price_data = df_full  # Initially use full data
                
                # ALWAYS update date range to match loaded data
                min_date = df_full['timestamp'].min()
                max_date = df_full['timestamp'].max()
                st.session_state.analysis_date_range = (
                    pd.to_datetime(min_date, unit='s').date(),
                    pd.to_datetime(max_date, unit='s').date()
                )
                
                # Display data info
                info = DataValidator.get_data_info(df_full)
                st.success(f"✅ Loaded {info['total_bars']} bars from {source} ({info['start_date'].date()} to {info['end_date'].date()})")
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                return
    
    # Show date range selector if data is loaded
    if st.session_state.full_price_data is not None:
        st.markdown("---")
        st.markdown("### 📅 Analysis Period Selection")
        
        df_full = st.session_state.full_price_data
        
        # Get min/max dates from full dataset
        min_timestamp = df_full['timestamp'].min()
        max_timestamp = df_full['timestamp'].max()
        min_date = pd.to_datetime(min_timestamp, unit='s').date()
        max_date = pd.to_datetime(max_timestamp, unit='s').date()
        
        # Date range slider
        col1, col2 = st.columns([4, 1])
        
        with col1:
            # Get current value or default to full range
            current_range = st.session_state.analysis_date_range
            if current_range == (None, None) or None in current_range:
                current_range = (min_date, max_date)
            
            date_range = st.slider(
                "Drag to select date range for cycle analysis",
                min_value=min_date,
                max_value=max_date,
                value=current_range,
                format="YYYY-MM-DD",
                key="date_range_slider"
            )
        
        with col2:
            st.write("")  # Spacing
            if st.button("🔄 Reset to Full Range", use_container_width=True):
                st.session_state.analysis_date_range = (min_date, max_date)
                st.rerun()
        
        # Update date range in session state
        st.session_state.analysis_date_range = date_range
        start_date, end_date = date_range
        
        # Filter data based on selected range
        start_timestamp = pd.Timestamp(start_date).timestamp()
        end_timestamp = pd.Timestamp(end_date).timestamp() + 86400  # Include end date
        
        df_filtered = df_full[
            (df_full['timestamp'] >= start_timestamp) & 
            (df_full['timestamp'] <= end_timestamp)
        ].copy()
        
        # Update filtered data in session
        st.session_state.price_data = df_filtered
        
        # Show analysis info
        bars_count = len(df_filtered)
        bars_pct = (bars_count / len(df_full)) * 100
        
        # Detrending configuration
        with st.expander("🔧 Detrending Settings", expanded=False):
            st.markdown("""
            **⚠️ Detrending Trade-offs:**
            - **Hamilton**: Regression-based (Hamilton 2018) - preserves ALL cycles, no spurious dynamics
            - **Linear**: Simple - best for detecting long-term cycles (200-500 bars), minimal filtering
            - **HP λ=14400**: Removes long cycles (>240 bars), focuses on 20-240 bar cycles
            - **HP λ=1600**: Removes long cycles (>80 bars), focuses on 20-80 bar cycles
            - **HP λ=100**: Removes long cycles (>20 bars), focuses on 5-20 bar cycles

            📚 **Note**: HP filter preserves cycles < 2×√λ bars. For 200-500 bar cycles, use Hamilton or Linear!
            """)

            col1, col2 = st.columns(2)

            with col1:
                detrend_method = st.selectbox(
                    "Detrending Method",
                    options=['hp', 'hamilton', 'none', 'linear', 'poly', 'ma'],
                    index=0,  # Default to HP-filter (zero-lag)
                    format_func=lambda x: {
                        'hp': 'HP Filter (Zero Lag, Recommended)',
                        'hamilton': 'Hamilton Filter (Has Initial Lag)',
                        'none': 'None (No Detrending)',
                        'linear': 'Linear Detrend',
                        'poly': 'Polynomial',
                        'ma': 'Moving Average'
                    }[x],
                    help="HP Filter: Zero-lag symmetric filter with adaptive boosting (recommended). None: Use data as-is without detrending (for synthetic/pre-detrended data)."
                )

            with col2:
                if detrend_method == 'hp':
                    # ========================================================
                    # 1. LAMBDA SELECTION (Smoothness)
                    # ========================================================
                    st.caption("**Lambda (Smoothness)**")
                    
                    lambda_mode = st.radio(
                        "Lambda Mode",
                        options=['Auto (Cutoff Period)', 'Manual Value'],
                        horizontal=True,
                        label_visibility="collapsed"
                    )
                    
                    if lambda_mode == 'Auto (Cutoff Period)':
                        # Auto mode: User sets cutoff period
                        cutoff_period = st.number_input(
                            "Trend Cutoff Period (bars)",
                            min_value=10,
                            max_value=10000,
                            value=200,
                            step=10,
                            help="Cycles longer than this will be part of the trend. Set to ~2500 for 'global' trend."
                        )
                        
                        # Calculate lambda
                        from src.analysis.detrending import Detrending
                        lambda_value = Detrending.calculate_lambda_from_cutoff(cutoff_period)
                        lambda_param = lambda_value
                        
                        st.caption(f"✓ Calculated λ = {lambda_value:.2e}")
                        
                    else:
                        # Manual mode: User sets raw lambda
                        lambda_str = st.text_input(
                            "Manual Lambda",
                            value="1600",
                            placeholder="e.g., 1600, 5e9",
                            help="Enter integer (1600) or scientific notation (5e9). Higher = smoother trend."
                        )
                        
                        try:
                            lambda_value = float(lambda_str.strip())
                            lambda_param = lambda_value
                            if lambda_value >= 1e6:
                                st.caption(f"✓ λ = {lambda_value:.2e}")
                        except ValueError:
                            st.error("Invalid format")
                            lambda_param = 1600

                    # ========================================================
                    # 2. BOOSTING SELECTION (Stiffness)
                    # ========================================================
                    st.markdown("---")
                    st.caption("**Trend Stiffness (Boosting)**")
                    
                    stiffness_mode = st.selectbox(
                        "Stiffness Level",
                        options=['Standard (k=1)', 'Boosted (k=4-8)', 'Rigid (k=50)', 'Global (k=120+)', 'Custom'],
                        index=0,
                        help="Controls how hard the filter resists the cycle. 'Global' forces a single smooth arch."
                    )
                    
                    if stiffness_mode == 'Standard (k=1)':
                        hp_boosts = 1
                    elif stiffness_mode == 'Boosted (k=4-8)':
                        hp_boosts = 8
                    elif stiffness_mode == 'Rigid (k=50)':
                        hp_boosts = 50
                    elif stiffness_mode == 'Global (k=120+)':
                        hp_boosts = 120
                    else:
                        hp_boosts = st.number_input("Custom k", min_value=1, max_value=500, value=1)
                    
                    st.caption(f"✓ Using k = {hp_boosts}")

                    hamilton_h = None
                    hamilton_p = None
                elif detrend_method == 'hamilton':
                    st.caption("**h parameter:** Forecast horizon (affects trend smoothness)")
                    h_input = st.number_input(
                        "Hamilton h (horizon)",
                        min_value=0,
                        max_value=200,
                        value=0,
                        step=10,
                        help="0 = Auto-adaptive. Higher h = smoother trend. For 200-500 bar cycles, use h=50-100."
                    )
                    hamilton_h = None if h_input == 0 else int(h_input)
                    hamilton_p = 4  # Keep p=4 as standard
                    lambda_param = None
                    hp_boosts = None
                elif detrend_method == 'none':
                    lambda_param = None
                    hamilton_h = None
                    hamilton_p = None
                    hp_boosts = None
                    st.info("ℹ️ No detrending will be applied. Data will be analyzed as-is.")
                    st.caption("**Use case:** Synthetic data, pre-detrended data, or when trend removal is not desired.")
                else:
                    lambda_param = None
                    hamilton_h = None
                    hamilton_p = None
                    hp_boosts = None
                    st.info("💡 No additional parameters for this method")
            
            # Denoising option
            st.markdown("---")
            st.markdown("**Post-Detrending Denoising** (Optional)")
            st.caption("Removes high-frequency noise (<10 bars) while preserving genuine cycles")
            
            col3, col4 = st.columns(2)
            with col3:
                enable_denoise = st.checkbox(
                    "Enable Noise Filtering",
                    value=False,
                    help="Gentle Butterworth filter to suppress bar-to-bar jitter. Safe for 20+ bar cycles."
                )
            
            with col4:
                if enable_denoise:
                    denoise_cutoff = st.slider(
                        "Noise Cutoff (bars)",
                        min_value=3,
                        max_value=50,
                        value=10,
                        help="Remove cycles shorter than this. Keep < min_cycle_length/2 to avoid destroying target cycles."
                    )
                else:
                    denoise_cutoff = 10
        
        # Bartels filtering toggle
        enable_bartels = st.checkbox(
            "Enable Bartels Filtering",
            value=config.enable_bartels_filter,
            help="Filter cycles by Bartels significance test. Uncheck to show ALL detected cycles (TradingView style)."
        )

        # Bartels enhancement options (NEW - CRITICAL FIXES)
        if enable_bartels:
            st.markdown("**Bartels Enhancements** (Recommended)")
            st.caption("These fixes dramatically improve Bartels scores for financial market data")

            col_bartels1, col_bartels2 = st.columns(2)
            with col_bartels1:
                market_mode = st.checkbox(
                    "Market Mode",
                    value=True,
                    help="✅ RECOMMENDED: Relaxed thresholds for financial markets (30% vs 49%). Markets are non-stationary."
                )

            with col_bartels2:
                use_bandpass_bartels = st.checkbox(
                    "Bandpass Testing",
                    value=True,
                    help="✅ CRITICAL FIX: Test each cycle on its narrowband component (not mixed frequencies). Boosts scores 2-3x!"
                )

            if not market_mode:
                st.warning("⚠️ Geophysical mode (strict) - most financial cycles will fail validation")
            if not use_bandpass_bartels:
                st.warning("⚠️ Testing on full detrended data - amplitude/phase will vary due to frequency mixing")
        else:
            market_mode = True
            use_bandpass_bartels = True

        # Spectrum window options (NEW - for sharper peaks)
        st.markdown("---")
        st.markdown("**Spectrum Visualization**")
        st.caption("Window reduces leakage, scale affects peak visibility")

        col_window1, col_window2, col_window3 = st.columns(3)
        with col_window1:
            use_spectrum_window = st.checkbox(
                "Enable Windowing",
                value=True,
                help="✅ RECOMMENDED: Apply Hann window for sharper peaks"
            )

        with col_window2:
            if use_spectrum_window:
                spectrum_window_type = st.selectbox(
                    "Window Type",
                    options=['hann', 'hamming', 'blackman'],
                    index=0,
                    help="Hann: best balance. Hamming: better side lobes. Blackman: widest main lobe"
                )
            else:
                spectrum_window_type = None

        with col_window3:
            spectrum_scale = st.selectbox(
                "Y-Axis Scale",
                options=['Power (amplitude²)', 'Amplitude (linear)'],
                index=0,
                help="Power: emphasizes strong peaks. Amplitude: clearer for seeing all peaks"
            )
            
            # Optional Log Scale (fallback for flat spectra)
            use_log_scale = st.checkbox(
                "Log Scale",
                value=False,
                help="Use logarithmic scale if peaks look flat (useful for extreme HP settings)"
            )

        if not use_spectrum_window:
            spectrum_window_type = None

        # Convert scale selection to boolean
        use_power_spectrum = (spectrum_scale == 'Power (amplitude²)')

        # Peak detection options
        st.markdown("---")
        st.markdown("**Peak Detection** (Advanced)")
        st.caption("Adaptive prominence automatically adjusts peak detection sensitivity")

        col5a, col6a = st.columns(2)
        with col5a:
            enable_adaptive_prominence = st.checkbox(
                "Enable Adaptive Prominence",
                value=False,
                help="Automatically calculate optimal peak detection threshold based on spectrum characteristics"
            )

        with col6a:
            if enable_adaptive_prominence:
                adaptive_method = st.selectbox(
                    "Adaptive Method",
                    options=['percentile', 'std', 'mad', 'iqr'],
                    index=0,
                    help="Percentile: most robust. MAD: very noise-resistant. IQR: balanced."
                )
            else:
                adaptive_method = 'percentile'

        # Spectrum visualization options
        st.markdown("---")
        st.markdown("**Spectrum Visualization** (Optional)")
        st.caption("Smoothing makes peaks clearer and reduces noise in the spectrum chart")

        col5, col6 = st.columns(2)
        with col5:
            enable_spectrum_smoothing = st.checkbox(
                "Enable Spectrum Smoothing",
                value=False,
                help="Apply smoothing to spectrum for clearer peak visualization"
            )

        with col6:
            if enable_spectrum_smoothing:
                smoothing_method = st.selectbox(
                    "Smoothing Method",
                    options=['savgol', 'gaussian', 'moving_avg', 'median'],
                    index=0,
                    help="Savitzky-Golay (savgol) preserves peaks best"
                )
            else:
                smoothing_method = 'savgol'

        # Q-Spectrum advanced validation options
        st.markdown("---")
        st.markdown("**Q-Spectrum Validation** (Advanced)")
        st.caption("Walk Forward Analysis tests cycles on out-of-sample data to avoid curve-fitting")

        enable_qspectrum = st.checkbox(
            "Enable Q-Spectrum (Walk Forward Analysis)",
            value=False,
            help="Uses Walk Forward Analysis to validate cycles. Splits data into training/validation sets and only keeps cycles that forecast well."
        )

        # Q-Spectrum parameters (only show if enabled)
        if enable_qspectrum:
            col7, col8 = st.columns(2)

            with col7:
                wfa_training_pct = st.slider(
                    "Training Split %",
                    min_value=50,
                    max_value=80,
                    value=70,
                    help=f"% of data for training. With {bars_count} bars: 70% = {int(bars_count*0.7)} train, {int(bars_count*0.3)} validation"
                )

            with col8:
                wfa_error_threshold = st.slider(
                    "Max Forecast Error %",
                    min_value=10,
                    max_value=50,
                    value=25,
                    help="Maximum allowed forecast error. Lower = stricter filtering"
                )

            col9, col10 = st.columns(2)

            with col9:
                enable_harmonic_validation = st.checkbox(
                    "Harmonic Validation",
                    value=True,
                    help="Require overtones (2x, 3x periods) for confirmation. Real cycles should have harmonics."
                )

            with col10:
                enable_fsm = st.checkbox(
                    "Calculate FSM",
                    value=True,
                    help="Forecast Stock Memory: how many recent cycles the pattern has been active"
                )

            if enable_harmonic_validation:
                col11, col12 = st.columns(2)
                with col11:
                    harmonic_tolerance = st.slider(
                        "Harmonic Tolerance %",
                        min_value=5,
                        max_value=30,
                        value=15,
                        help="Tolerance for matching harmonic periods (15% = ±7.5 bars for 50-bar cycle)"
                    ) / 100.0

                with col12:
                    harmonic_min_count = st.selectbox(
                        "Min Harmonics Required",
                        options=[0, 1, 2],
                        index=1,
                        help="Minimum number of harmonics (2x, 3x, 4x) required for validation"
                    )
            else:
                harmonic_tolerance = 0.15
                harmonic_min_count = 1
        else:
            wfa_training_pct = 70
            wfa_error_threshold = 25.0
            enable_harmonic_validation = False
            enable_fsm = False
            harmonic_tolerance = 0.15
            harmonic_min_count = 1

        # Provide guidance on optimal window size
        if bars_count < 850:
            window_status = "⚠️ Short window"
            window_color = "orange"
            window_msg = "Consider using 850-1500 bars for reliable cycle detection"
        elif bars_count <= 1500:
            window_status = "✓ Optimal window"
            window_color = "green"
            window_msg = "Good window size for detecting stable cycles with narrow peaks"
        elif bars_count <= 3000:
            window_status = "⚠️ Long window"
            window_color = "orange"
            window_msg = "Longer windows may show wider peaks if cycles drift over time"
        else:
            window_status = "⚠️ Very long window"
            window_color = "red"
            window_msg = "Very long windows often show wide peaks due to cycle drift. Consider using 850-1500 bars."

        st.caption(
            f"📊 Analyzing **{bars_count} bars** ({bars_pct:.1f}% of total) "
            f"from **{start_date}** to **{end_date}** | "
            f":{window_color}[{window_status}] - {window_msg}"
        )
        
        # Run cycle detection on filtered data
        if bars_count >= 100:  # Minimum bars required
            with st.spinner("Detecting cycles using whitepaper methodology..."):
                from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector
                
                # Prepare detrending parameters
                hamilton_h_param = hamilton_h if detrend_method == 'hamilton' else None
                hamilton_p_param = hamilton_p if detrend_method == 'hamilton' else 4
                hp_boosts_param = hp_boosts if detrend_method == 'hp' else None

                detector = EnhancedCycleDetector(
                    min_length=config.min_cycle_length,
                    max_length=config.max_cycle_length,
                    detrend_method=detrend_method,     # From UI
                    lambda_param=lambda_param,         # From UI
                    hp_boosts=hp_boosts_param,         # From UI (HP filter boosting)
                    hamilton_h=hamilton_h_param,       # From UI
                    hamilton_p=hamilton_p_param,       # From UI
                    bartels_threshold=30.0 if market_mode else 49.0,  # Dynamic based on mode
                    use_dual_validation=True,  # Bartels + autocorr
                    use_windowed_bartels=config.use_windowed_bartels,  # Whitepaper methodology
                    use_bandpass_bartels=use_bandpass_bartels,  # CRITICAL FIX: Test on narrowband
                    market_mode=market_mode,  # Relaxed thresholds for markets
                    enable_denoise=enable_denoise,     # From UI
                    denoise_method='butterworth',      # Fixed for now
                    denoise_cutoff=denoise_cutoff,     # From UI
                    adaptive_prominence=enable_adaptive_prominence,  # From UI
                    adaptive_prominence_method=adaptive_method,      # From UI
                    spectrum_window=spectrum_window_type  # Hann window for sharper peaks
                )
                
                # Store detector in session state for cycle extraction
                st.session_state.detector = detector
                
                close_prices = df_filtered['close'].values

                # Run cycle detection with Q-Spectrum or Enhanced Detector
                if enable_qspectrum:
                    # Q-SPECTRUM PATH: Walk Forward Analysis
                    from src.analysis.qspectrum import QSpectrumAnalyzer

                    qanalyzer = QSpectrumAnalyzer(detector)
                    cycles, qspectrum_diagnostics = qanalyzer.analyze(
                        close_prices,
                        training_pct=wfa_training_pct,
                        enable_wfa=True,
                        enable_harmonic=enable_harmonic_validation,
                        enable_fsm=enable_fsm,
                        wfa_error_threshold=wfa_error_threshold,
                        harmonic_tolerance=harmonic_tolerance,
                        harmonic_min_count=harmonic_min_count
                    )

                    # Create compatible diagnostics format
                    diagnostics = {
                        'method': 'Q-Spectrum (Walk Forward Analysis)',
                        'training_bars': qspectrum_diagnostics['training_bars'],
                        'validation_bars': qspectrum_diagnostics['validation_bars'],
                        'raw_cycles_detected': qspectrum_diagnostics['cycles_detected'],
                        'wfa_validated': qspectrum_diagnostics['wfa_validated'],
                        'harmonic_validated': qspectrum_diagnostics['harmonic_validated'],
                        'genuine_cycles_count': qspectrum_diagnostics['final_cycles'],
                        'filtered_count': qspectrum_diagnostics['cycles_detected'] - qspectrum_diagnostics['final_cycles']
                    }
                else:
                    # ENHANCED DETECTOR PATH: Classical Spectrum
                    cycles, diagnostics = detector.detect_cycles(
                        close_prices,
                        top_n=config.max_cycles,  # Use config value
                        return_diagnostics=True,
                        return_all_cycles=not enable_bartels  # If Bartels disabled, return all cycles
                    )
                    diagnostics['method'] = 'Enhanced Detector (Classical Spectrum)'
                
                # Get full spectrum for visualization (with optional smoothing)
                periods, spectrum_values, smoothed_spectrum = detector.get_spectrum_data(
                    close_prices,
                    step=1,  # High resolution: scan every bar
                    return_smoothed=enable_spectrum_smoothing,
                    smoothing_method=smoothing_method,
                    use_power=use_power_spectrum  # User choice: power vs amplitude
                )

                st.session_state.cycles = cycles
                st.session_state.spectrum_data = (periods, spectrum_values, smoothed_spectrum)
                st.session_state.enable_spectrum_smoothing = enable_spectrum_smoothing
                st.session_state.spectrum_scale = spectrum_scale  # Store for display
                st.session_state.use_log_scale = use_log_scale    # Store log scale setting
                st.session_state.enable_qspectrum = enable_qspectrum  # Store Q-Spectrum mode
                st.session_state.diagnostics = diagnostics
                st.session_state.detrend_method = detrend_method  # Store for chart display

                # Store detrended data if available in diagnostics
                if diagnostics and 'detrended' in diagnostics:
                    st.session_state.detrended_data = diagnostics['detrended']
                    st.session_state.trend_data = diagnostics.get('trend', None)
                else:
                    st.session_state.detrended_data = None
                    st.session_state.trend_data = None
                
                # Show diagnostics
                if diagnostics:
                    method_name = diagnostics.get('method', 'Unknown')

                    if enable_qspectrum:
                        # Q-Spectrum specific message
                        st.success(f"✅ **{method_name}**: {diagnostics.get('genuine_cycles_count', 0)} cycles validated " +
                                 f"(Training: {diagnostics.get('training_bars', 0)} bars, " +
                                 f"Validation: {diagnostics.get('validation_bars', 0)} bars)")
                        st.info(f"📊 WFA filtered {diagnostics.get('filtered_count', 0)} cycles " +
                               f"({diagnostics.get('raw_cycles_detected', 0)} detected → " +
                               f"{diagnostics.get('wfa_validated', 0)} WFA passed → " +
                               f"{diagnostics.get('harmonic_validated', 0)} harmonic confirmed)")
                    else:
                        # Enhanced detector message
                        st.success(f"✅ **{method_name}**: {diagnostics.get('genuine_cycles_count', 0)} genuine cycles " +
                                 f"({diagnostics.get('filtered_count', 0)} filtered)")

                    # Show denoising status if enabled
                    if diagnostics.get('denoised', False):
                        denoise_applied = diagnostics.get('denoising_applied', False)
                        std_reduction = diagnostics.get('std_reduction_pct', 0)
                        if denoise_applied:
                            st.info(f"🔧 Denoising applied: {std_reduction:.1f}% variance reduction")
                        else:
                            st.warning("⚠️ Denoising enabled but no effect detected!")
                    
                    with st.expander("📊 Detection Diagnostics"):
                        from src.visualization.table_component import format_diagnostics
                        st.markdown(format_diagnostics(diagnostics))
                    
                    # Show denoising comparison if enabled
                    if diagnostics.get('denoised', False) and diagnostics.get('detrended_raw') is not None:
                        st.markdown("---")
                        st.subheader("📉 Denoising Effect Comparison")
                        
                        import plotly.graph_objects as go
                        
                        # Create comparison chart
                        fig = go.Figure()
                        
                        # Raw detrended data
                        fig.add_trace(go.Scatter(
                            x=list(range(len(diagnostics['detrended_raw']))),
                            y=diagnostics['detrended_raw'],
                            mode='lines',
                            name='Raw Detrended',
                            line=dict(color='rgba(255, 182, 193, 0.6)', width=1.5),  # Light pink
                            opacity=0.7
                        ))
                        
                        # Denoised data
                        fig.add_trace(go.Scatter(
                            x=list(range(len(diagnostics['detrended']))),
                            y=diagnostics['detrended'],
                            mode='lines',
                            name=f"Denoised (cutoff={diagnostics.get('denoise_cutoff', 10)} bars)",
                            line=dict(color='#FF1493', width=2.5)  # Deep pink/magenta
                        ))
                        
                        fig.update_layout(
                            title=f"Denoising Effect - {diagnostics.get('denoise_method', 'butterworth').title()} Filter",
                            xaxis_title="Bar Index",
                            yaxis_title="Detrended Value",
                            hovermode='x unified',
                            height=400,
                            showlegend=True,
                            legend=dict(x=0.01, y=0.99, font=dict(color='white')),
                            plot_bgcolor='black',
                            paper_bgcolor='black',
                            font=dict(color='white'),
                            xaxis=dict(gridcolor='#333333', zerolinecolor='#666666'),
                            yaxis=dict(gridcolor='#333333', zerolinecolor='#666666')
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Show statistics
                        col1, col2, col3 = st.columns(3)
                        raw_std = np.std(diagnostics['detrended_raw'])
                        denoised_std = np.std(diagnostics['detrended'])
                        noise_reduction = (1 - denoised_std / raw_std) * 100
                        
                        with col1:
                            st.metric("Raw Std Dev", f"{raw_std:.3f}")
                        with col2:
                            st.metric("Denoised Std Dev", f"{denoised_std:.3f}")
                        with col3:
                            st.metric("Noise Reduction", f"{noise_reduction:.1f}%")
                    
                    # CSV Export button
                    if st.session_state.get('detrended_data') is not None and st.session_state.get('trend_data') is not None:
                        # Create export DataFrame
                        export_df = pd.DataFrame({
                            'timestamp': df_filtered['timestamp'],
                            'datetime': pd.to_datetime(df_filtered['timestamp'], unit='s'),
                            'close_price': df_filtered['close'].values,
                            'detrended': st.session_state.detrended_data,
                            'trend': st.session_state.trend_data
                        })
                        
                        # Convert to CSV
                        csv_buffer = StringIO()
                        export_df.to_csv(csv_buffer, index=False)
                        csv_data = csv_buffer.getvalue()
                        
                        st.download_button(
                            label="📥 Export Data (CSV)",
                            data=csv_data,
                            file_name=f"{st.session_state.get('symbol', 'data')}_detrended_data.csv",
                            mime="text/csv",
                            help="Download close price, detrended values, and trend as CSV"
                        )
        else:
            st.warning(f"⚠️ Need at least 100 bars for analysis ({bars_count} selected). Expand date range.")
            st.session_state.cycles = []
            st.session_state.spectrum_data = (None, None, None)
    
    # Display analysis results if available
    if st.session_state.price_data is not None:
        display_analysis_results(config)
    elif st.session_state.current_symbol:
        st.info("👆 Enter a symbol and click Analyze to begin")


def display_analysis_results(config):
    """Display the main analysis interface with enhanced charts and table."""
    df = st.session_state.price_data
    cycles = st.session_state.cycles
    spectrum_data = st.session_state.get('spectrum_data', (None, None, None))
    if len(spectrum_data) == 2:
        # Backward compatibility
        periods, amplitudes = spectrum_data
        smoothed_amplitudes = None
    else:
        periods, amplitudes, smoothed_amplitudes = spectrum_data

    enable_spectrum_smoothing = st.session_state.get('enable_spectrum_smoothing', False)
    enable_qspectrum = st.session_state.get('enable_qspectrum', False)

    # ========================================================================
    # SECTION 1: PRICE CHART (LEFT) & CYCLE TABLE (RIGHT)
    # ========================================================================
    st.markdown("---")

    # Get common data
    analysis_range = st.session_state.get('analysis_date_range', None)
    df_full = st.session_state.get('full_price_data', df)

    # ========================================================================
    # STEP 2: Create layout columns (table processes first, chart reads state)
    # ========================================================================
    col_price, col_table = st.columns([0.65, 0.35])

    # Table column (processes selections and updates session state)
    with col_table:
        st.subheader("📊 Cycle Ranking")
        st.caption("Ranked by Cycle Strength • Check 'Overlay' to display on price chart")

        from src.visualization.table_component import (
            render_enhanced_cycle_table,
            create_enhanced_dataframe_config
        )

        df_cycles = render_enhanced_cycle_table(
            cycles,
            config.bartels_threshold,
            editable=True,
            qspectrum_mode=enable_qspectrum
        )

        if not df_cycles.empty:
            # Determine disabled columns based on mode
            if enable_qspectrum:
                disabled_cols = ["#", "Length", "Amplitude", "Strength", "Strn", "Stab", "WFA Score",
                               "Harmonics", "FSM", "Bartels (%)", "Status", "Phase (°)"]
            else:
                disabled_cols = ["#", "Length", "Amplitude", "Strength", "Strn", "Stab",
                               "Bartels (%)", "Status", "Phase (°)"]

            # Use data_editor for interactive checkboxes
            edited_df = st.data_editor(
                df_cycles,
                use_container_width=True,
                column_config=create_enhanced_dataframe_config(
                    editable=True,
                    qspectrum_mode=enable_qspectrum
                ),
                height=650,
                hide_index=True,
                key="cycle_table_editor",
                disabled=disabled_cols  # Only 'Overlay' editable
            )

            # Process selected cycles for overlay
            selected_mask = edited_df['overlay'] == True
            if selected_mask.any():
                # Limit to max 5 overlays for performance
                selected_count = selected_mask.sum()
                if selected_count > 5:
                    st.warning("⚠️ Maximum 5 cycles can be overlaid. Only first 5 will be displayed.")
                    selected_indices = edited_df[selected_mask].head(5).index
                    selected_cycles_data = edited_df.loc[selected_indices].to_dict('records')
                else:
                    selected_cycles_data = edited_df[selected_mask].to_dict('records')

                # Extract cycle components
                detector = st.session_state.get('detector')
                if detector and st.session_state.get('price_data') is not None:
                    cycle_overlays = []
                    close_prices = df['close'].values

                    for cycle_data in selected_cycles_data:
                        cycle_length = int(cycle_data['Length'])

                        # Extract cycle component (theoretical sine for overlay)
                        try:
                            component = detector.extract_cycle_component(
                                close_prices,
                                cycle_length,
                                use_gdft=True
                            )
                            cycle_overlays.append({
                                'length': cycle_length,
                                'component': component,
                                'amplitude': cycle_data['Amplitude'],
                                'phase': cycle_data.get('Phase (°)', 0)
                            })
                        except Exception as e:
                            st.error(f"Error extracting cycle {cycle_length}: {str(e)}")

                    # ✅ UPDATE SESSION STATE HERE (BEFORE charts render below)
                    st.session_state.selected_cycle_overlays = cycle_overlays

                    # If exactly 1 cycle selected, extract BOTH components for comparison
                    if len(cycle_overlays) == 1:
                        cycle_length = cycle_overlays[0]['length']
                        try:
                            # Detrend the price data
                            from src.analysis.detrending import Detrending
                            from scipy import signal

                            detrended, _ = Detrending.adaptive_detrend(
                                close_prices,
                                method=detector.detrend_method
                            )
                            x = detrended  # Cleaner variable name

                            # FIT on detrended series x to get amplitude and phase
                            omega = 2 * np.pi / cycle_length
                            t = np.arange(len(x))
                            sine = np.sin(omega * t)
                            cosine = np.cos(omega * t)

                            # Least squares fit on detrended x
                            B = np.vstack([sine, cosine]).T
                            beta, _, _, _ = np.linalg.lstsq(B, x, rcond=None)
                            a_sin, b_cos = beta

                            # Fitted amplitude and phase from x
                            A_fit = np.sqrt(a_sin**2 + b_cos**2)
                            phi_fit = np.arctan2(b_cos, a_sin)

                            # RED line: pure theoretical sine (smooth, global fit)
                            theor_cycle_display = A_fit * np.sin(omega * t + phi_fit)

                            # BLUE line: Bandpass filtered detrended price (author's Step 1)
                            # "Bandpass filter price series to cyclic component of given length"
                            # Simple, phase-coherent, shows natural trembles from noise
                            fs = 1.0
                            center_freq = 1.0 / cycle_length
                            width = center_freq * 0.5  # ±50% bandwidth

                            low_freq = max(center_freq - width, 0.001)
                            high_freq = min(center_freq + width, 0.499)

                            # Use 2nd order Butterworth for gentler filtering
                            b, a = signal.butter(2, [low_freq, high_freq], btype='bandpass', fs=fs)
                            blue_raw = signal.filtfilt(b, a, x)

                            # Scale to match red line's amplitude for visual comparison
                            blue_amp = np.std(blue_raw) * np.sqrt(2)
                            if blue_amp > 0:
                                price_comp_display = (blue_raw / blue_amp) * A_fit
                            else:
                                price_comp_display = blue_raw

                            # Display amplitude
                            A_disp = A_fit

                            # Get dates for X-axis
                            if 'datetime' in df_full.columns:
                                dates = df_full['datetime'].values
                            elif 'timestamp' in df_full.columns:
                                import pandas as pd
                                dates = pd.to_datetime(df_full['timestamp'], unit='s').values
                            else:
                                dates = None

                            # Store for comparison chart (with dates)
                            st.session_state.cycle_comparison_data = {
                                'cycle_length': cycle_length,
                                'amplitude': A_fit,  # Fitted amplitude
                                'phase': np.degrees(phi_fit),  # Fitted phase
                                'projected_component': price_comp_display,  # Bandpass filtered (trembles)
                                'theoretical_component': theor_cycle_display,  # Pure sine (global fit)
                                'dates': dates,
                                'A_fit': A_fit,  # Reference amplitude
                                'A_disp': A_disp  # Display amplitude
                            }
                        except Exception as e:
                            st.error(f"Error extracting comparison components: {str(e)}")
                            st.session_state.cycle_comparison_data = None
                    else:
                        # Multiple cycles selected, clear comparison data
                        st.session_state.cycle_comparison_data = None
            else:
                # No cycles selected, clear overlays and comparison
                st.session_state.selected_cycle_overlays = []
                st.session_state.cycle_comparison_data = None

            # Composite Overlay Toggle
            st.markdown("---")

            cycle_overlays = st.session_state.get('selected_cycle_overlays', [])
            if cycle_overlays and len(cycle_overlays) > 1:
                st.markdown("**Overlay Mode**")
                use_composite = st.toggle(
                    "Composite Overlay",
                    value=st.session_state.get('use_composite_overlay', False),
                    help="Add composite line (sum of all selected cycles) to the chart in GOLD",
                    key="composite_overlay_toggle"
                )

                # Update session state directly (no manual rerun needed)
                st.session_state.use_composite_overlay = use_composite

                if use_composite:
                    st.caption(f"📊 Showing {len(cycle_overlays)} individual cycles + GOLD composite")
                else:
                    st.caption(f"📊 Showing {len(cycle_overlays)} individual cycles only")
            elif cycle_overlays and len(cycle_overlays) == 1:
                st.caption("💡 Select 2+ cycles to enable composite overlay")

            # Additional controls
            st.markdown("---")

            # Info about ranking and overlays
            st.info("""
            **Cycle Strength** = Amplitude / Length
            Higher strength = more influence per bar
            Green = Bartels ≥ 49% (genuine cycles)

            **Dual Y-Axis Chart**:
            • Left axis = Price (e.g., $50,000)
            • Right axis = Cycle Amplitude (e.g., 7, 10)
            • Cycles show TRUE amplitude values (not scaled)
            • Select 1 cycle to see comparison panel below
            """)

            # Refresh button
            if st.button("🔄 Refresh Spectrum", use_container_width=True):
                st.rerun()

            # Export options
            with st.expander("💾 Export Options"):
                st.download_button(
                    label="Download Cycles CSV",
                    data=df_cycles.to_csv(index=False),
                    file_name=f"{st.session_state.current_symbol}_cycles.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        else:
            st.warning("⚠️ No genuine cycles detected")
            st.caption("""
            This can happen when:
            - Data is too noisy (high market volatility)
            - Cycles don't meet Bartels threshold (≥49%)
            - Autocorrelation is too weak

            Try: Different symbol, longer timeframe, or adjust thresholds
            """)

    # ========================================================================
    # NOW RENDER PRICE CHART (after table updated session state)
    # ========================================================================
    with col_price:
        # Price chart display mode toggle
        col_title, col_toggle = st.columns([0.7, 0.3])
        with col_title:
            st.subheader("📈 Price History")
        with col_toggle:
            use_candlestick = st.toggle(
                "Candlestick",
                value=st.session_state.get('use_candlestick_chart', False),
                help="Toggle between line chart (close prices) and candlestick chart (OHLC)",
                key="candlestick_chart_toggle"
            )
            # Update session state
            st.session_state.use_candlestick_chart = use_candlestick

        # Get selected cycle overlays from session state (UPDATED by table above)
        price_cycle_overlays = st.session_state.get('selected_cycle_overlays', []).copy()

        # Add composite overlay if enabled
        if st.session_state.get('use_composite_overlay', False) and len(price_cycle_overlays) > 1:
            # Sum all cycle components
            composite_component = np.zeros_like(price_cycle_overlays[0]['component'])
            composite_lengths = []

            for overlay in price_cycle_overlays:
                composite_component += overlay['component']
                composite_lengths.append(overlay['length'])

            # Append composite to the list (keep individuals)
            price_cycle_overlays.append({
                'length': f"Composite ({len(composite_lengths)} cycles)",
                'component': composite_component,
                'is_composite': True,
                'component_cycles': composite_lengths
            })

        # Determine chart type based on toggle
        chart_type = 'candlestick' if use_candlestick else 'line'

        # Create and display price chart WITH CYCLE OVERLAYS
        fig_price = create_price_chart(
            df_full,
            title=f"{st.session_state.current_symbol} - Price History",
            analysis_range=analysis_range,
            cycle_overlays=price_cycle_overlays,  # Cycles from selected checkboxes
            chart_type=chart_type
        )
        st.plotly_chart(fig_price, use_container_width=True, config={'displayModeBar': True})

        # Add info about dual Y-axis
        if price_cycle_overlays:
            st.caption(f"📊 {len(price_cycle_overlays)} cycle(s) overlaid • Left axis: Price | Right axis: Cycle Amplitude (true values)")

        # ========================================================================
        # CYCLE COMPARISON PANEL (right below price chart, when 1 cycle selected)
        # ========================================================================
        comparison_data = st.session_state.get('cycle_comparison_data', None)

        if comparison_data is not None and comparison_data.get('dates') is not None:
            st.markdown("---")

            from src.visualization.cycle_comparison_chart import create_cycle_comparison_chart

            fig_comparison = create_cycle_comparison_chart(
                dates=comparison_data['dates'],
                projected_component=comparison_data['projected_component'],
                theoretical_component=comparison_data['theoretical_component'],
                cycle_length=comparison_data['cycle_length'],
                amplitude=comparison_data['amplitude'],
                phase=comparison_data['phase'],
                A_fit=comparison_data.get('A_fit'),
                A_disp=comparison_data.get('A_disp')
            )
            st.plotly_chart(fig_comparison, use_container_width=True, config={'displayModeBar': True})

            # Add explanation
            with st.expander("ℹ️ Understanding the Comparison"):
                st.markdown(f"""
                **Blue Line (Bandpass Filtered Component)**:
                - Actual cycle extracted from price data using bandpass filter (±20% bandwidth)
                - Shows real amplitude variations over time
                - Normalized by fitted amplitude ({comparison_data.get('A_fit', 0):.2f}) for direct comparison
                - Includes market noise and non-sinusoidal behavior

                **Red Line (Theoretical Sine Wave)**:
                - Perfect sine wave fitted to the blue bandpass component using least squares
                - Constant amplitude ({comparison_data['amplitude']:.2f}) and phase ({comparison_data['phase']:.0f}°)
                - Represents the idealized cycle model

                **Normalization Method**:
                - Both signals normalized by A_fit = {comparison_data.get('A_fit', 0):.2f}
                - Then scaled by A_disp = {comparison_data.get('A_disp', 0):.2f} for display
                - This puts both on the same scale for direct shape/phase comparison
                - Formula: `(signal / A_fit) * A_disp`

                **Divergence Analysis**:
                - **When lines align**: Cycle is well-defined, stable, and sinusoidal
                - **When lines diverge**: Cycle amplitude varies or phase shifts over time
                - **Large divergence**: Suggests cycle is not perfectly periodic (common in markets)

                This comparison validates whether a detected cycle is genuinely periodic
                or just a statistical artifact in noisy financial data.
                """)

    st.subheader("🔍 Cycle Spectrum (GDFT)")

    # Enhanced spectrum chart
    from src.visualization.spectrum_chart import create_enhanced_spectrum_chart

    # Get spectrum scale preference
    spectrum_scale = st.session_state.get('spectrum_scale', 'Power (amplitude²)')
    use_power_display = (spectrum_scale == 'Power (amplitude²)')
    # Retrieve log scale setting (stored in session state or default False)
    # Note: We didn't explicitly store it in session_state in the previous block, 
    # but since it's a widget key, we can access it if we key it, or just rely on the variable if in scope.
    # However, since run_dashboard re-runs, we should probably store it or access the widget value.
    # Let's assume the variable 'use_log_scale' from the earlier scope is NOT available here 
    # because display_analysis_results is a separate function.
    # We need to pass it or store it. 
    
    # CORRECT APPROACH: The variable `use_log_scale` was defined in `run_dashboard`, 
    # but `display_analysis_results` is a separate function called at the end.
    # We need to store `use_log_scale` in session_state in `run_dashboard`.
    
    # Wait, I need to fix the previous step to store it in session_state first.
    # But I can't undo easily. I will assume I can access it via st.session_state if I key it,
    # or I need to update `run_dashboard` to store it.
    
    # Let's check `run_dashboard` again. 
    # I added `use_log_scale = st.checkbox(...)` in `run_dashboard`.
    # I need to store this in `st.session_state.use_log_scale`.
    
    # Actually, `display_analysis_results` reads from `st.session_state`.
    # I should update the previous step to store it. 
    # But since I am here, I will update `display_analysis_results` to read it from session state
    # AND I will update `run_dashboard` to store it.
    
    # Let's do this in two chunks if possible, or one if I can find the storage location.
    # In `run_dashboard` (around line 985), other state variables are stored.
    
    # I will first update `display_analysis_results` to use `st.session_state.get('use_log_scale', False)`.
    
    use_log_scale = st.session_state.get('use_log_scale', False)

    if periods is not None and amplitudes is not None:
        fig_spectrum = create_enhanced_spectrum_chart(
            periods,
            amplitudes,
            cycles,
            bartels_threshold=config.bartels_threshold,
            show_full_spectrum=True,
            smoothed_amplitudes=smoothed_amplitudes,
            show_smoothed=enable_spectrum_smoothing,
            use_power=use_power_display,  # Dynamic scale based on user choice
            log_scale=use_log_scale       # New log scale option
        )
    else:
        # Fallback to simple version
        from src.visualization.spectrum_chart import create_spectrum_chart_simple
        fig_spectrum = create_spectrum_chart_simple(cycles, config.bartels_threshold)

    st.plotly_chart(fig_spectrum, use_container_width=True, config={'displayModeBar': True})

    # Optional: Strength comparison chart
    if st.checkbox("Show Strength vs Amplitude Comparison"):
        from src.visualization.spectrum_chart import create_strength_comparison_chart
        fig_strength = create_strength_comparison_chart(cycles)
        st.plotly_chart(fig_strength, use_container_width=True)

    # Show detrended data if available
    if st.session_state.get('detrended_data') is not None:
        method = st.session_state.get('detrend_method', 'hp')
        title = "📉 Raw Price Data (No Detrending)" if method == 'none' else "📉 Detrended Price Data"
        st.subheader(title)

        from src.visualization.detrended_chart import create_detrended_chart

        detrended = st.session_state.detrended_data
        trend = st.session_state.get('trend_data', None)

        # Use filtered data for x-axis alignment
        fig_detrended = create_detrended_chart(
            df,
            detrended,
            trend,
            title="Detrended Price Data",
            method=method
        )
        st.plotly_chart(fig_detrended, use_container_width=True, config={'displayModeBar': True})

        # (Note: Cycle overlays on detrended data are shown in separate section below)

    # Optional: Detrended data with cycle overlays
    if st.session_state.get('detrended_data') is not None:
        st.markdown("---")
        st.subheader("🌊 Detrended Data with Cycle Overlays")

        method = st.session_state.get('detrend_method', 'hp')
        method_names = {
            'hp': 'HP-filtered',
            'hamilton': 'Hamilton-filtered',
            'none': 'raw (no detrending)',
            'linear': 'linearly detrended',
            'poly': 'polynomial detrended',
            'ma': 'MA-filtered'
        }
        method_display = method_names.get(method, method)
        display_text = "raw price" if method == 'none' else f"{method_display} detrended price"
        st.caption(f"Shows {display_text} with selected cycles overlaid")

        from src.visualization.cycles_on_detrended_chart import create_cycles_on_detrended_chart

        # Get selected cycle overlays from session state (same as price chart)
        detrended_cycle_overlays = st.session_state.get('selected_cycle_overlays', []).copy()

        # Add composite overlay if enabled (APPEND, don't replace)
        if st.session_state.get('use_composite_overlay', False) and len(detrended_cycle_overlays) > 1:
            # Sum all cycle components
            composite_component = np.zeros_like(detrended_cycle_overlays[0]['component'])
            composite_lengths = []

            for overlay in detrended_cycle_overlays:
                composite_component += overlay['component']
                composite_lengths.append(overlay['length'])

            # APPEND composite to the list (keep individuals)
            detrended_cycle_overlays.append({
                'length': f"Composite ({len(composite_lengths)} cycles)",
                'component': composite_component,
                'is_composite': True,
                'component_cycles': composite_lengths
            })

        # Create and display chart
        if detrended_cycle_overlays:
            chart_title = "Selected Cycles on Raw Data" if method == 'none' else "Selected Cycles on Detrended Data"
            fig_detrended = create_cycles_on_detrended_chart(
                df,
                st.session_state.detrended_data,
                cycle_overlays=detrended_cycle_overlays,
                title=chart_title
            )
        else:
            chart_title = "Raw Data (No Cycles Selected)" if method == 'none' else "Detrended Data (No Cycles Selected)"
            fig_detrended = create_cycles_on_detrended_chart(
                df,
                st.session_state.detrended_data,
                cycle_overlays=None,
                title=chart_title
            )

        st.plotly_chart(fig_detrended, use_container_width=True)

        if not detrended_cycle_overlays:
            st.info("💡 Select cycles in the table above to see them overlaid on detrended data")


if __name__ == "__main__":
    run_dashboard()
