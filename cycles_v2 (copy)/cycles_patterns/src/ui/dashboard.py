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
            - **HP λ=14400** (auto for long data): Removes long cycles (300+ days), focuses on 50-150 day swings
            - **HP λ=100**: Gentle - keeps long cycles (200-500 days)
            - **Linear**: Simple - best for detecting long-term cycles, minimal filtering
            """)
            
            col1, col2 = st.columns(2)
            
            with col1:
                detrend_method = st.selectbox(
                    "Detrending Method",
                    options=['hp', 'linear', 'poly', 'ma'],
                    index=0,
                    format_func=lambda x: {
                        'hp': 'HP Filter (Hodrick-Prescott)',
                        'linear': 'Linear Detrend',
                        'poly': 'Polynomial',
                        'ma': 'Moving Average'
                    }[x],
                    help="HP Filter is standard but removes long cycles. Use Linear for 200-500 day cycles."
                )
            
            with col2:
                if detrend_method == 'hp':
                    st.caption("**Common values:** 100 (gentle), 1600 (medium), 14400 (aggressive)")
                    lambda_input = st.number_input(
                        "HP Lambda (Smoothing)",
                        min_value=0,
                        max_value=100000,
                        value=0,
                        step=100,
                        help="0 = Auto-adaptive. Higher λ = more aggressive. Typical: 100-14400. Use 100 for long cycles (300+ days)."
                    )
                    lambda_param = None if lambda_input == 0 else float(lambda_input)
                else:
                    lambda_param = None
                    st.info("💡 Lambda parameter only applies to HP Filter")
            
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

        st.caption(
            f"📊 Analyzing **{bars_count} bars** ({bars_pct:.1f}% of total) "
            f"from **{start_date}** to **{end_date}**"
        )
        
        # Run cycle detection on filtered data
        if bars_count >= 100:  # Minimum bars required
            with st.spinner("Detecting cycles using whitepaper methodology..."):
                from src.analysis.enhanced_cycle_detector import EnhancedCycleDetector
                
                detector = EnhancedCycleDetector(
                    min_length=config.min_cycle_length,
                    max_length=config.max_cycle_length,
                    detrend_method=detrend_method,     # From UI
                    lambda_param=lambda_param,         # From UI
                    bartels_threshold=config.bartels_threshold,
                    use_dual_validation=True,  # Bartels + autocorr
                    use_windowed_bartels=config.use_windowed_bartels,  # Whitepaper methodology
                    enable_denoise=enable_denoise,     # From UI
                    denoise_method='butterworth',      # Fixed for now
                    denoise_cutoff=denoise_cutoff,     # From UI
                    adaptive_prominence=enable_adaptive_prominence,  # From UI
                    adaptive_prominence_method=adaptive_method       # From UI
                )
                
                # Store detector in session state for cycle extraction
                st.session_state.detector = detector
                
                close_prices = df_filtered['close'].values
                
                # Run cycle detection
                cycles, diagnostics = detector.detect_cycles(
                    close_prices,
                    top_n=config.max_cycles,  # Use config value
                    return_diagnostics=True,
                    return_all_cycles=not enable_bartels  # If Bartels disabled, return all cycles
                )
                
                # Get full spectrum for visualization (with optional smoothing)
                periods, amplitudes, smoothed_amplitudes = detector.get_spectrum_data(
                    close_prices,
                    step=1,  # High resolution: scan every bar
                    return_smoothed=enable_spectrum_smoothing,
                    smoothing_method=smoothing_method
                )

                st.session_state.cycles = cycles
                st.session_state.spectrum_data = (periods, amplitudes, smoothed_amplitudes)
                st.session_state.enable_spectrum_smoothing = enable_spectrum_smoothing
                st.session_state.diagnostics = diagnostics
                
                # Store detrended data if available in diagnostics
                if diagnostics and 'detrended' in diagnostics:
                    st.session_state.detrended_data = diagnostics['detrended']
                    st.session_state.trend_data = diagnostics.get('trend', None)
                else:
                    st.session_state.detrended_data = None
                    st.session_state.trend_data = None
                
                # Show diagnostics
                if diagnostics:
                    st.success(f"✅ Detected {diagnostics.get('genuine_cycles_count', 0)} genuine cycles " +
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
    
    # FSC-style layout: Left 65%, Right 35%
    col_left, col_right = st.columns([0.65, 0.35])
    
    with col_left:
        st.subheader("📈 Price History")
        
        # Get analysis range from session state for visual markers
        analysis_range = st.session_state.get('analysis_date_range', None)

        # Create price chart WITHOUT cycle overlays (cycles shown only on detrended chart)
        df_full = st.session_state.get('full_price_data', df)

        fig_price = create_price_chart(
            df_full,
            title=f"{st.session_state.current_symbol} - Price History",
            analysis_range=analysis_range,
            cycle_overlays=None  # No overlays on price chart
        )
        st.plotly_chart(fig_price, use_container_width=True, config={'displayModeBar': True})
        
        st.subheader("🔍 Cycle Spectrum (GDFT)")
        
        # Enhanced spectrum chart
        from src.visualization.spectrum_chart import create_enhanced_spectrum_chart
        
        if periods is not None and amplitudes is not None:
            fig_spectrum = create_enhanced_spectrum_chart(
                periods,
                amplitudes,
                cycles,
                bartels_threshold=config.bartels_threshold,
                show_full_spectrum=True,
                smoothed_amplitudes=smoothed_amplitudes,
                show_smoothed=enable_spectrum_smoothing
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
            st.subheader("📉 Detrended Price Data")
            
            from src.visualization.detrended_chart import create_detrended_chart
            
            detrended = st.session_state.detrended_data
            trend = st.session_state.get('trend_data', None)
            
            # Use filtered data for x-axis alignment
            fig_detrended = create_detrended_chart(
                df,
                detrended,
                trend,
                title="Detrended Price Data"
            )
            st.plotly_chart(fig_detrended, use_container_width=True, config={'displayModeBar': True})
            
            # (Note: Cycle overlays on detrended data are shown in separate section below)
            
        # Optional: Detrended data with cycle overlays
        if st.session_state.get('detrended_data') is not None:
            st.markdown("---")
            st.subheader("🌊 Detrended Data with Cycle Overlays")
            st.caption("Shows HP-filtered detrended price with selected cycles overlaid")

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
                fig_detrended = create_cycles_on_detrended_chart(
                    df,
                    st.session_state.detrended_data,
                    cycle_overlays=detrended_cycle_overlays,
                    title="Selected Cycles on Detrended Data"
                )
            else:
                fig_detrended = create_cycles_on_detrended_chart(
                    df,
                    st.session_state.detrended_data,
                    cycle_overlays=None,
                    title="Detrended Data (No Cycles Selected)"
                )

            st.plotly_chart(fig_detrended, use_container_width=True)

            if not detrended_cycle_overlays:
                st.info("💡 Select cycles in the table above to see them overlaid on detrended data")
    
    with col_right:
        st.subheader("📊 Cycle Ranking")
        st.caption("Ranked by Cycle Strength (Amplitude/Length) • Check 'Overlay' to display on detrended chart")
        
        # Enhanced cycle table with checkboxes
        from src.visualization.table_component import (
            render_enhanced_cycle_table,
            create_enhanced_dataframe_config
        )
        
        df_cycles = render_enhanced_cycle_table(cycles, config.bartels_threshold, editable=True)
        
        if not df_cycles.empty:
            # Use data_editor for interactive checkboxes
            edited_df = st.data_editor(
                df_cycles,
                use_container_width=True,
                column_config=create_enhanced_dataframe_config(editable=True),
                height=650,
                hide_index=True,
                key="cycle_table_editor",
                disabled=["#", "Length", "Amplitude", "Strength", 
                         "Bartels (%)", "Status", "Phase (°)"]  # Only 'Overlay' editable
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

                        # Extract cycle component
                        try:
                            component = detector.extract_cycle_component(
                                close_prices,
                                cycle_length,
                                use_gdft=True
                            )
                            cycle_overlays.append({
                                'length': cycle_length,
                                'component': component,
                                'amplitude': cycle_data['Amplitude']
                            })
                        except Exception as e:
                            st.error(f"Error extracting cycle {cycle_length}: {str(e)}")

                    # Store in session state (always update, no rerun needed)
                    st.session_state.selected_cycle_overlays = cycle_overlays
            else:
                # No cycles selected, clear overlays
                st.session_state.selected_cycle_overlays = []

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
            
            # Info about ranking
            st.info("""
            **Cycle Strength** = Amplitude / Length  
            Higher strength = more influence per bar  
            Green = Bartels ≥ 49% (genuine cycles)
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


if __name__ == "__main__":
    run_dashboard()
