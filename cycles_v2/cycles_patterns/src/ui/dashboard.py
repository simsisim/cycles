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
import os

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
    # Core Data
    if 'current_symbol' not in st.session_state:
        st.session_state.current_symbol = None
    if 'price_data' not in st.session_state:
        st.session_state.price_data = None
    if 'full_price_data' not in st.session_state:
        st.session_state.full_price_data = None
    if 'cycles' not in st.session_state:
        st.session_state.cycles = []
    if 'analysis_date_range' not in st.session_state:
        st.session_state.analysis_date_range = (None, None)
    
    # Analysis State
    if 'detector' not in st.session_state:
        st.session_state.detector = None
    if 'diagnostics' not in st.session_state:
        st.session_state.diagnostics = None
    if 'spectrum_data' not in st.session_state:
        st.session_state.spectrum_data = None
        
    # UI State
    if 'selected_cycle_lengths' not in st.session_state:
        st.session_state.selected_cycle_lengths = []
    if 'selected_cycle_overlays' not in st.session_state:
        st.session_state.selected_cycle_overlays = []
    if 'use_composite_overlay' not in st.session_state:
        st.session_state.use_composite_overlay = False
        
    # Settings Defaults (for Dialog)
    defaults = {
        'detrend_method': 'hp',
        'lambda_mode': 'Auto (Cutoff Period)',
        'cutoff_period': 200,
        'lambda_str': '1600',
        'stiffness_mode': 'Standard (k=1)',
        'custom_k': 1,
        'hamilton_h': 0,
        'enable_denoise': False,
        'denoise_cutoff': 10,
        'enable_bartels': True,
        'market_mode': True,
        'use_bandpass_bartels': True,
        'use_spectrum_window': True,
        'spectrum_window_type': 'hann',
        'spectrum_scale': 'Power (amplitude²)',
        'use_log_scale': False,
        'enable_adaptive_prominence': False,
        'adaptive_method': 'percentile',
        'enable_qspectrum': False,
        'wfa_training_pct': 70,
        'enable_harmonic_validation': True,
        'wfa_error_threshold': 25,
        'enable_fsm': True,
        'harmonic_tolerance_pct': 15,
        'harmonic_min_count': 1,
        'default_analysis_length': 1200,
        'data_amount_mode': 'Latest 1200 bars',
        'custom_analysis_length': 1200
    }
    
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


@st.dialog("Configuration", width="large")
def open_settings():
    """Modal dialog for all analysis settings."""
    st.caption("Configure cycle analysis parameters")
    
    # Custom CSS to widen the dialog beyond "large"
    st.markdown("""
        <style>
        div[data-testid="stDialog"] div[role="dialog"] {
            width: 90vw !important;
            max_width: 90vw !important;
        }
        </style>
    """, unsafe_allow_html=True)
    
    tab_detrend, tab_spectral, tab_viz, tab_data = st.tabs(["📉 Detrending", "🔍 Spectral Decomposition", "📊 Visualization", "📅 Data Amount"])
    
    # ========================================================================
    # TAB 1: DETRENDING
    # ========================================================================
    with tab_detrend:
        st.markdown("### Detrending Method")
        st.selectbox(
            "Method",
            options=['hp', 'hamilton', 'none', 'linear', 'poly', 'ma'],
            key='detrend_method',
            format_func=lambda x: {
                'hp': 'HP Filter (Zero Lag)',
                'hamilton': 'Hamilton Filter',
                'none': 'None (Raw Data)',
                'linear': 'Linear',
                'poly': 'Polynomial',
                'ma': 'Moving Average'
            }[x],
            help="HP Filter is recommended for cycle analysis."
        )
        
        if st.session_state.detrend_method == 'hp':
            st.markdown("#### HP Filter Settings")
            
            # Lambda
            st.caption("Smoothing (Lambda)")
            st.radio(
                "Lambda Mode",
                options=['Auto (Cutoff Period)', 'Manual Value'],
                horizontal=True,
                key='lambda_mode',
                label_visibility="collapsed"
            )
            
            if st.session_state.lambda_mode == 'Auto (Cutoff Period)':
                st.number_input(
                    "Trend Cutoff Period (bars)",
                    min_value=10, max_value=10000, step=10,
                    key='cutoff_period',
                    help="Cycles longer than this are considered trend."
                )
                # Show calculated value
                from src.analysis.detrending import Detrending
                calc_lambda = Detrending.calculate_lambda_from_cutoff(st.session_state.cutoff_period)
                st.caption(f"✓ Calculated λ = {calc_lambda:.2e}")
            else:
                st.text_input(
                    "Manual Lambda",
                    placeholder="e.g., 1600, 5e9",
                    key='lambda_str'
                )
            
            # Stiffness
            st.markdown("#### Trend Stiffness")
            st.selectbox(
                "Stiffness Level",
                options=['Standard (k=1)', 'Boosted (k=4-8)', 'Rigid (k=50)', 'Global (k=120+)', 'Custom'],
                key='stiffness_mode'
            )
            
            if st.session_state.stiffness_mode == 'Custom':
                st.number_input("Custom k", min_value=1, max_value=500, key='custom_k')
                
        elif st.session_state.detrend_method == 'hamilton':
            st.number_input("Hamilton h (horizon)", min_value=0, max_value=200, key='hamilton_h')

        # Denoising
        st.markdown("---")
        st.markdown("### Pre-Processing")
        col_dn1, col_dn2 = st.columns(2)
        with col_dn1:
            st.checkbox("Enable Noise Filtering", key='enable_denoise')
        with col_dn2:
            if st.session_state.enable_denoise:
                st.slider("Noise Cutoff (bars)", 3, 50, key='denoise_cutoff')

    # ========================================================================
    # TAB 2: SPECTRAL DECOMPOSITION (Renamed from Analysis)
    # ========================================================================
    with tab_spectral:
        st.markdown("### Cycle Validation")
        st.checkbox("Enable Bartels Filtering", key='enable_bartels')
        
        if st.session_state.enable_bartels:
            col_b1, col_b2 = st.columns(2)
            with col_b1:
                st.checkbox("Market Mode (Relaxed)", key='market_mode', help="Recommended for financial data")
            with col_b2:
                st.checkbox("Bandpass Testing", key='use_bandpass_bartels', help="Test on isolated components")
        
        st.markdown("### Peak Detection")
        st.checkbox("Enable Adaptive Prominence", key='enable_adaptive_prominence')
        if st.session_state.enable_adaptive_prominence:
            st.selectbox("Adaptive Method", options=['percentile', 'std', 'mad', 'iqr'], key='adaptive_method')
            
        st.markdown("### Advanced")
        st.checkbox("Enable Q-Spectrum (experimental)", key='enable_qspectrum')
        
        if st.session_state.enable_qspectrum:
            st.caption("Walk Forward Analysis Parameters")
            col_q1, col_q2 = st.columns(2)
            with col_q1:
                st.slider("Training Split %", 50, 80, 70, key='wfa_training_pct')
                st.checkbox("Harmonic Validation", key='enable_harmonic_validation')
            with col_q2:
                st.slider("Max Forecast Error %", 10, 50, 25, key='wfa_error_threshold')
                st.checkbox("Calculate FSM", key='enable_fsm')
            
            if st.session_state.enable_harmonic_validation:
                st.slider("Harmonic Tolerance %", 5, 30, 15, key='harmonic_tolerance_pct')
                st.selectbox("Min Harmonics", [0, 1, 2], index=1, key='harmonic_min_count')

    # ========================================================================
    # TAB 3: VISUALIZATION
    # ========================================================================
    with tab_viz:
        st.markdown("### Spectrum Chart")
        st.selectbox(
            "Y-Axis Scale",
            options=['Power (amplitude²)', 'Amplitude (linear)'],
            key='spectrum_scale'
        )
        st.checkbox("Log Scale", key='use_log_scale', help="Useful for flat spectra")
        
        st.markdown("### Windowing")
        st.checkbox("Enable Windowing", key='use_spectrum_window')
        if st.session_state.use_spectrum_window:
            st.selectbox("Window Type", options=['hann', 'hamming', 'blackman'], key='spectrum_window_type')

    # ========================================================================
    # TAB 4: DATA AMOUNT
    # ========================================================================
    with tab_data:
        st.markdown("### Analysis Window")
        
        # Radio button selection
        mode = st.radio(
            "Data Amount",
            options=['Latest 1200 bars', 'Custom'],
            horizontal=True,
            key='data_amount_mode'
        )
        
        if mode == 'Custom':
            custom_len = st.number_input(
                "Custom Length (bars)", 
                min_value=100, 
                max_value=5000, 
                value=st.session_state.get('custom_analysis_length', 1200),
                step=100,
                key='custom_analysis_length',
                help="Number of bars to load by default"
            )
            st.session_state.default_analysis_length = custom_len
        else:
            st.session_state.default_analysis_length = 1200
            st.caption("✓ Using standard 1200 bar window")
    
    if st.button("Apply & Close", type="primary", use_container_width=True):
        st.rerun()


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
    
    # Custom CSS for dark theme and larger fonts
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
            font-size: 3.5rem !important;
        }
        h2 {
            color: #64B5F6;
            font-size: 2.5rem !important;
        }
        h3 {
            color: #64B5F6;
            font-size: 2.0rem !important;
        }
        .stDataFrame {
            background-color: #1e2130;
        }
        
        /* --- TAB STYLING --- */
        /* Increase gap between tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 20px;
        }
        /* Style individual tab buttons */
        .stTabs [data-baseweb="tab-list"] button {
            background-color: #1e2130 !important;
            border: 1px solid #444 !important;
            border-radius: 8px !important;
            padding: 10px 25px !important;
            margin-right: 10px !important; /* Extra spacing fallback */
        }
        /* Tab text size */
        .stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {
            font-size: 24px !important; /* 1.5rem -> 24px */
            font-weight: 700 !important;
        }
        /* Selected tab style */
        .stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {
            background-color: #2e3140 !important;
            border-color: #64B5F6 !important;
        }

        /* --- GENERAL TEXT STYLING --- */
        /* Increase general text size */
        p, .stMarkdown, .stText, .stCode {
            font-size: 18px !important; /* 1.1rem -> 18px */
        }
        
        /* --- WIDGET STYLING --- */
        /* Widget Labels (e.g. "Symbol Search", "Start Date") */
        label[data-testid="stWidgetLabel"] p {
            font-size: 22px !important;
            font-weight: 600 !important;
        }
        /* Buttons (e.g. "Load Market Data") */
        .stButton button p {
            font-size: 22px !important;
            font-weight: 600 !important;
        }
        /* Input fields text size */
        .stTextInput input, .stSelectbox div[data-baseweb="select"] div, .stDateInput input {
            font-size: 20px !important;
        }
        /* Expander Headers */
        .streamlit-expanderHeader p {
            font-size: 20px !important;
            font-weight: 600 !important;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.title("📊 Cycle Analysis Dashboard")
    st.markdown("---")
    
    # Top-level Tabs (Reordered)
    # Ideas, Data, Analyse, Scanner, Chart
    tab_ideas, tab_data, tab_analyse, tab_scanner, tab_chart = st.tabs(
        ["💡 Ideas", "💾 Data", "🔍 Analyse", "📡 Scanner", "📈 Chart"]
    )
    
    # Initialize Data Loader
    data_loader = DataLoader(
        market_data_path=config.market_data_path,
        cache_dir=config.cache_dir
    )

    # ========================================================================
    # TAB: DATA (Default View)
    # ========================================================================
    with tab_data:
        # 60/40 Split (Updated from 80/20)
        col_main, col_history = st.columns([0.6, 0.4])
        
        # LEFT COLUMN (60%) - Data Loading Controls
        with col_main:
            st.subheader("📥 Data Loading")
            
            # Sub-tabs for different loading methods
            subtab_market, subtab_upload, subtab_path = st.tabs(
                ["Market Data YFI", "Upload File", "Local Path"]
            )
            
            # 1. Market Data (Symbol Search)
            with subtab_market:
                col_search, col_date, col_tf = st.columns([2, 1, 1])
                with col_search:
                    symbol_input = st.text_input(
                        "Symbol Search",
                        placeholder="Enter symbol (e.g., AAPL:yfi or AAPL)",
                        help="Use :yfi suffix for Yahoo Finance, or enter symbol from market data"
                    )
                with col_date:
                    from datetime import date
                    default_start = date(2020, 1, 1)
                    start_date_input = st.date_input(
                        "Start Date",
                        value=default_start,
                        max_value=date.today(),
                        help="Start date for historical data"
                    )
                with col_tf:
                    timeframe_map = {
                        "Daily": "1d",
                        "Weekly": "1wk",
                        "Monthly": "1mo"
                    }
                    selected_tf = st.selectbox(
                        "Timeframe",
                        options=list(timeframe_map.keys()),
                        index=0,
                        help="Select data interval (Daily, Weekly, Monthly)"
                    )
                    selected_interval = timeframe_map[selected_tf]
                
                if st.button("🔍 Load Market Data", type="primary"):
                    if symbol_input:
                        with st.spinner(f"Loading {symbol_input}..."):
                            try:
                                df, source, cache_file, from_cache = data_loader.load_symbol_data(
                                    symbol_input, 
                                    start_date=start_date_input,
                                    interval=selected_interval
                                )
                                # Adjust validation stringency based on timeframe
                                min_bars_req = 100
                                if selected_tf == "Weekly":
                                    min_bars_req = 52  # ~1 year
                                elif selected_tf == "Monthly":
                                    min_bars_req = 24  # ~2 years
                                
                                is_valid, message = DataValidator.validate_data(df, min_bars=min_bars_req)
                                
                                # Proceed even if validation fails (show warning instead of error)
                                if not is_valid:
                                    st.warning(f"⚠️ Data validation warning: {message}")
                                
                                # Load data into session state
                                st.session_state.current_symbol = symbol_input
                                st.session_state.full_price_data = df.copy()
                                st.session_state.price_data = df.copy()
                                # Set date range (Default: Last 1200 bars)
                                min_date = df['timestamp'].min()
                                max_date = df['timestamp'].max()
                                
                                # Calculate start date for default bars
                                default_len = st.session_state.get('default_analysis_length', 1200)
                                if len(df) > default_len:
                                    start_idx = len(df) - default_len
                                    start_ts = df.iloc[start_idx]['timestamp']
                                    analysis_start = pd.to_datetime(start_ts, unit='s').date()
                                else:
                                    analysis_start = pd.to_datetime(min_date, unit='s').date()
                                    
                                st.session_state.analysis_date_range = (
                                    analysis_start,
                                    pd.to_datetime(max_date, unit='s').date()
                                )
                                
                                # Format success message
                                # TICKER:YFI:TIMEFRAME_START_DATE
                                ticker_clean = symbol_input.split(":")[0].upper()
                                start_str = start_date_input.strftime('%Y-%m-%d')
                                msg = f"✅ **{ticker_clean}:YFI:{selected_tf.upper()}_{start_str}** loaded ({len(df)} bars)"
                                st.success(msg)
                                
                                if cache_file:
                                    if from_cache:
                                        st.info(f"📂 Loaded from existing cache: `{os.path.basename(cache_file)}`")
                                    else:
                                        st.info(f"💾 Downloaded and saved to cache: `{os.path.basename(cache_file)}`")
                                
                                # Removed st.rerun() to keep the success message visible
                                # The history list will update on the next interaction
                            except Exception as e:
                                st.error(f"❌ Error: {str(e)}")

            # 2. File Upload
            with subtab_upload:
                uploaded_file = st.file_uploader("Choose CSV file", type=['csv', 'txt'])
                if uploaded_file:
                    if st.button("📥 Load Uploaded File", type="primary"):
                        try:
                            import tempfile

                            with tempfile.NamedTemporaryFile(delete=False, suffix='.csv', mode='wb') as tmp:
                                tmp.write(uploaded_file.read())
                                temp_path = tmp.name
                            
                            df = data_loader.load_from_csv(temp_path)
                            is_valid, message = DataValidator.validate_data(df, min_bars=100)
                            os.unlink(temp_path)
                            
                            if is_valid:
                                st.session_state.current_symbol = uploaded_file.name.replace('.csv', '')
                                st.session_state.full_price_data = df.copy()
                                st.session_state.price_data = df.copy()
                                min_date = df['timestamp'].min()
                                max_date = df['timestamp'].max()
                                st.session_state.analysis_date_range = (
                                    pd.to_datetime(min_date, unit='s').date(),
                                    pd.to_datetime(max_date, unit='s').date()
                                )
                                st.success(f"✅ Loaded {len(df)} bars")
                                st.rerun()
                            else:
                                st.error(f"❌ Validation failed: {message}")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")

            # 3. Local Path
            with subtab_path:
                file_path_input = st.text_input("Local CSV Path", placeholder="/path/to/data.csv")
                if st.button("📥 Load from Path", type="primary"):
                    if os.path.exists(file_path_input):
                        try:
                            df = data_loader.load_from_csv(file_path_input)
                            is_valid, message = DataValidator.validate_data(df, min_bars=100)
                            if is_valid:
                                st.session_state.current_symbol = os.path.basename(file_path_input).replace('.csv', '')
                                st.session_state.full_price_data = df.copy()
                                st.session_state.price_data = df.copy()
                                min_date = df['timestamp'].min()
                                max_date = df['timestamp'].max()
                                st.session_state.analysis_date_range = (
                                    pd.to_datetime(min_date, unit='s').date(),
                                    pd.to_datetime(max_date, unit='s').date()
                                )
                                st.success(f"✅ Loaded {len(df)} bars")
                                st.rerun()
                            else:
                                st.error(f"❌ Validation failed: {message}")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
                    else:
                        st.error("❌ File not found")

        # RIGHT COLUMN (20%) - History / Quick Load
        with col_history:
            st.subheader("🕒 History")
            st.caption("Recent Datasets")
            
            # Scan for cycles_dataset files
            import glob
            base_path = "/home/imagda/_invest2024/python/cycles/cycles_v2/cycles_patterns"
            
            # 1. Dataset files in root
            pattern_dataset = os.path.join(base_path, "cycles_dataset_*.csv")
            dataset_files = glob.glob(pattern_dataset)
            
            # 2. YFI cache files
            cache_dir = os.path.join(base_path, "data", "cache")
            pattern_yfi = os.path.join(cache_dir, "YFI_*.csv")
            yfi_files = glob.glob(pattern_yfi)
            
            # Combine and sort
            all_files = dataset_files + yfi_files
            sorted_files = sorted(all_files, key=os.path.getmtime, reverse=True)
            
            if sorted_files:
                for f in sorted_files[:15]:  # Show top 15 recent
                    fname = os.path.basename(f)
                    if st.button(f"📄 {fname}", key=f"hist_{fname}", use_container_width=True):
                        with st.spinner(f"Loading {fname}..."):
                            try:
                                df = data_loader.load_from_csv(f)
                                
                                # Validate (non-blocking)
                                is_valid, message = DataValidator.validate_data(df, min_bars=24) # Relaxed validation for history
                                if not is_valid:
                                    st.warning(f"⚠️ Data validation warning: {message}")
                                
                                st.session_state.current_symbol = fname.replace('.csv', '').replace('YFI_', '')
                                st.session_state.full_price_data = df.copy()
                                st.session_state.price_data = df.copy()
                                
                                # Set date range (Default: Last 1200 bars)
                                min_date = df['timestamp'].min()
                                max_date = df['timestamp'].max()
                                
                                # Calculate start date for default bars
                                default_len = st.session_state.get('default_analysis_length', 1200)
                                if len(df) > default_len:
                                    start_idx = len(df) - default_len
                                    start_ts = df.iloc[start_idx]['timestamp']
                                    analysis_start = pd.to_datetime(start_ts, unit='s').date()
                                else:
                                    analysis_start = pd.to_datetime(min_date, unit='s').date()
                                    
                                st.session_state.analysis_date_range = (
                                    analysis_start,
                                    pd.to_datetime(max_date, unit='s').date()
                                )
                                st.success(f"📂 Loaded from history: `{fname}`")
                                # No rerun needed, state is updated
                            except Exception as e:
                                st.error(f"Error: {str(e)}")
            else:
                st.info("No recent files found")

    # ========================================================================
    # TAB: ANALYSE
    # ========================================================================
    with tab_analyse:
        # Settings button in Analyse tab
        col_sets, _ = st.columns([0.2, 0.8])
        with col_sets:
            if st.button("⚙️ Analysis Settings", use_container_width=True):
                open_settings()
        
        # Check if data is loaded
        if st.session_state.full_price_data is not None:
            # Date Range Initialization (Slider moved to results view)
            df_full = st.session_state.full_price_data
            min_date = pd.to_datetime(df_full['timestamp'].min(), unit='s').date()
            max_date = pd.to_datetime(df_full['timestamp'].max(), unit='s').date()
            
            current_range = st.session_state.analysis_date_range
            if current_range == (None, None) or None in current_range:
                current_range = (min_date, max_date)
                st.session_state.analysis_date_range = current_range
            
            # Use current_range for filtering
            date_range = st.session_state.analysis_date_range
            start_ts = pd.Timestamp(date_range[0]).timestamp()
            end_ts = pd.Timestamp(date_range[1]).timestamp() + 86400
            
            df_filtered = df_full[
                (df_full['timestamp'] >= start_ts) & 
                (df_full['timestamp'] <= end_ts)
            ].copy()
            st.session_state.price_data = df_filtered
            
            # Run Analysis Logic (re-implemented from original)
            bars_count = len(df_filtered)
            if bars_count >= 100:
                # Reconstruct parameters
                detrend_method = st.session_state.detrend_method
                # ... (Parameter reconstruction logic simplified for brevity, assuming session state holds values)
                
                # Trigger Analysis Button
                col_run, _ = st.columns([0.2, 0.8])
                with col_run:
                    run_clicked = st.button("🚀 Run Analysis", type="primary", use_container_width=True)
                
                if run_clicked:
                    with st.spinner("Analyzing..."):
                        # ... (Copying the core analysis logic here would be ideal, or refactoring it into a helper)
                        # For now, we'll call the existing logic block if possible, but since we're replacing the function,
                        # we need to include the core logic.
                        
                        # --- CORE ANALYSIS LOGIC START ---
                        from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector
                        from src.analysis.detrending import Detrending
                        
                        # Parameters
                        lambda_param = 1600
                        if detrend_method == 'hp':
                            if st.session_state.lambda_mode == 'Auto (Cutoff Period)':
                                lambda_param = Detrending.calculate_lambda_from_cutoff(st.session_state.cutoff_period)
                            else:
                                try: lambda_param = float(st.session_state.lambda_str)
                                except: lambda_param = 1600
                        
                        hp_boosts = 1
                        if st.session_state.stiffness_mode == 'Boosted (k=4-8)': hp_boosts = 8
                        elif st.session_state.stiffness_mode == 'Rigid (k=50)': hp_boosts = 50
                        elif st.session_state.stiffness_mode == 'Global (k=120+)': hp_boosts = 120
                        elif st.session_state.stiffness_mode == 'Custom': hp_boosts = st.session_state.custom_k
                        
                        detector = EnhancedCycleDetector(
                            min_length=config.min_cycle_length,
                            max_length=config.max_cycle_length,
                            detrend_method=detrend_method,
                            lambda_param=lambda_param,
                            hp_boosts=hp_boosts,
                            hamilton_h=st.session_state.hamilton_h,
                            bartels_threshold=30.0 if st.session_state.market_mode else 49.0,
                            use_dual_validation=True,
                            use_windowed_bartels=config.use_windowed_bartels,
                            use_bandpass_bartels=st.session_state.use_bandpass_bartels,
                            market_mode=st.session_state.market_mode,
                            enable_denoise=st.session_state.enable_denoise,
                            denoise_cutoff=st.session_state.denoise_cutoff,
                            adaptive_prominence=st.session_state.enable_adaptive_prominence,
                            adaptive_prominence_method=st.session_state.adaptive_method,
                            spectrum_window=st.session_state.spectrum_window_type if st.session_state.use_spectrum_window else None
                        )
                        
                        st.session_state.detector = detector
                        close_prices = df_filtered['close'].values
                        
                        # Run detection
                        if st.session_state.enable_qspectrum:
                             from src.analysis.qspectrum import QSpectrumAnalyzer
                             qanalyzer = QSpectrumAnalyzer(detector)
                             cycles, qdiag = qanalyzer.analyze(
                                 close_prices,
                                 training_pct=st.session_state.wfa_training_pct,
                                 enable_wfa=True,
                                 enable_harmonic=st.session_state.enable_harmonic_validation,
                                 enable_fsm=st.session_state.enable_fsm,
                                 wfa_error_threshold=st.session_state.wfa_error_threshold,
                                 harmonic_tolerance=st.session_state.harmonic_tolerance_pct/100.0,
                                 harmonic_min_count=st.session_state.harmonic_min_count
                             )
                             diagnostics = {
                                 'method': 'Q-Spectrum',
                                 'genuine_cycles_count': qdiag['final_cycles'],
                                 'raw_cycles_detected': qdiag['cycles_detected'],
                                 'wfa_validated': qdiag['wfa_validated'],
                                 'harmonic_validated': qdiag['harmonic_validated']
                             }
                        else:
                            cycles, diagnostics = detector.detect_cycles(
                                close_prices,
                                top_n=config.max_cycles,
                                return_diagnostics=True,
                                return_all_cycles=not st.session_state.enable_bartels
                            )
                            diagnostics['method'] = 'Enhanced Detector'
                        
                        # Spectrum
                        periods, spectrum_values, smoothed = detector.get_spectrum_data(
                            close_prices,
                            step=1,
                            return_smoothed=False, # Simplified for now
                            use_power=(st.session_state.spectrum_scale == 'Power (amplitude²)')
                        )
                        
                        st.session_state.cycles = cycles
                        st.session_state.spectrum_data = (periods, spectrum_values, smoothed)
                        st.session_state.diagnostics = diagnostics
                        
                        if diagnostics and 'detrended' in diagnostics:
                            st.session_state.detrended_data = diagnostics['detrended']
                            st.session_state.trend_data = diagnostics.get('trend', None)
                        
                        st.success(f"Analysis Complete: {len(cycles)} cycles found")
                        # --- CORE ANALYSIS LOGIC END ---

            # Display Results (Charts/Tables)
            if st.session_state.cycles:
                display_analysis_results(config)
            elif bars_count < 100:
                st.warning("⚠️ Insufficient data (need 100+ bars)")
            else:
                st.info("👆 Click 'Run Analysis' to detect cycles")
                
        else:
            st.info("👈 Please load data in the 'Data' tab first")

    # ========================================================================
    # OTHER TABS (Placeholders)
    # ========================================================================
    with tab_ideas:
        st.header("💡 Ideas")
        st.caption("Place for trading ideas and notes")
        
    with tab_scanner:
        st.header("📡 Market Scanner")
        st.caption("Scan multiple symbols for cycle alignment")
        
    with tab_chart:
        st.header("📈 Advanced Charting")
        st.caption("Full-screen interactive charts")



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
        
        # Interactive Chart Selection
        selection = st.plotly_chart(
            fig_price, 
            use_container_width=True, 
            config={'displayModeBar': True},
            on_select="rerun",
            selection_mode="points",
            key="price_chart_selection"
        )
        
        # Handle Selection Logic
        # Initialize persistent selection if not exists
        if 'last_selected_date' not in st.session_state:
            st.session_state.last_selected_date = None

        # Check for NEW selection from chart
        if selection and selection.get("selection") and selection["selection"]["points"]:
            # Get the first selected point's x-value (date)
            point = selection["selection"]["points"][0]
            if "x" in point:
                new_date = pd.to_datetime(point["x"]).date()
                st.session_state.last_selected_date = new_date
        
        # Use the persistent date
        selected_date = st.session_state.last_selected_date
        
        # Date Range Slider (Moved ABOVE buttons)
        if df_full is not None:
            min_date = pd.to_datetime(df_full['timestamp'].min(), unit='s').date()
            max_date = pd.to_datetime(df_full['timestamp'].max(), unit='s').date()
            
            # Ensure current range is valid
            current_range = st.session_state.analysis_date_range
            if current_range == (None, None) or None in current_range:
                current_range = (min_date, max_date)

            date_range = st.slider(
                "Select Range",
                min_value=min_date,
                max_value=max_date,
                value=current_range,
                format="YYYY-MM-DD",
                key="analyse_date_slider",
                label_visibility="collapsed" # Hide label to save space, chart axis is enough context
            )
            
            # Update range and filter data
            if date_range != st.session_state.analysis_date_range:
                st.session_state.analysis_date_range = date_range
                st.rerun()
        
        # Selection Controls REMOVED as per user request
        # Relying on Streamlit Slider for range selection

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
