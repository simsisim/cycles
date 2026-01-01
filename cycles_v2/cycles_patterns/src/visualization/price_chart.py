"""
Price chart visualization component.
Creates interactive candlestick and line charts with cycle overlays.
"""

import plotly.graph_objects as go
import pandas as pd
import numpy as np
from typing import Optional, List


def create_price_chart(df: pd.DataFrame,
                       cycle_overlay: Optional[np.ndarray] = None,
                       title: str = "Price History",
                       analysis_range: Optional[tuple] = None,
                       cycle_overlays: Optional[List] = None,
                       chart_type: str = 'line') -> go.Figure:
    """
    Create price chart visualization.

    Args:
        df: DataFrame with columns: timestamp, open, high, low, close
        cycle_overlay: Optional single cycle component (legacy)
        title: Chart title
        analysis_range: Optional (start_date, end_date) tuple for visual markers
        cycle_overlays: List of cycle overlays to display
            Each dict: {'length': int, 'component': np.ndarray, 'amplitude': float}
        chart_type: 'line' for line chart (default) or 'candlestick' for candlestick chart

    Returns:
        Plotly figure object
    """
    # Convert timestamp to datetime
    if 'timestamp' in df.columns:
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')

    fig = go.Figure()

    # Check if OHLC data is available
    has_ohlc = all(col in df.columns and df[col].notna().any()
                   for col in ['open', 'high', 'low', 'close'])

    # Use chart_type parameter to determine display mode
    # Use chart_type parameter to determine display mode
    if chart_type == 'candlestick' and has_ohlc:
        # Candlestick chart
        # If analysis range is provided, we could try to dim outside bars, 
        # but Plotly candlestick doesn't support varying opacity easily per bar in one trace.
        # So we'll stick to the vrect/shading for candlestick mode, OR render two traces.
        # Rendering two candlestick traces is heavy. Let's stick to the vrect for candlestick 
        # but for LINE chart (which is default/requested context) we do the dual-line.
        
        fig.add_trace(go.Candlestick(
            x=df['datetime'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name='Price',
            increasing_line_color='#26a69a',
            decreasing_line_color='#ef5350'
        ))
    else:
        # Line chart (close only) - DEFAULT
        # Implement Dual-Color Logic
        if analysis_range:
            start_date, end_date = analysis_range
            start_ts = pd.Timestamp(start_date)
            # End date is inclusive for the range, so we include data up to end of that day
            import datetime
            end_datetime = datetime.datetime.combine(end_date, datetime.time.max)
            end_ts = pd.Timestamp(end_datetime)
            
            # 1. Full History (Background/Inactive)
            fig.add_trace(go.Scatter(
                x=df['datetime'],
                y=df['close'],
                mode='lines', # Keep history as lines only to reduce clutter
                name='History (Inactive)',
                line=dict(color='rgba(135, 206, 250, 0.4)', width=1.5), # Light Blue, low opacity
                # hoverinfo='skip' removed to allow selection
            ))
            
            # 2. Active Range (Foreground)
            mask = (df['datetime'] >= start_ts) & (df['datetime'] <= end_ts)
            df_active = df[mask]
            
            if not df_active.empty:
                fig.add_trace(go.Scatter(
                    x=df_active['datetime'],
                    y=df_active['close'],
                    mode='lines+markers', # Add markers to make it clickable
                    name='Analysis Data',
                    line=dict(color='#2196F3', width=2.5), # Deep Blue
                    marker=dict(size=4, color='#2196F3') # Small clickable markers
                ))
        else:
            # No range specified, show all as active
            fig.add_trace(go.Scatter(
                x=df['datetime'],
                y=df['close'],
                mode='lines+markers', # Add markers
                name='Close Price',
                line=dict(color='#2196F3', width=2),
                marker=dict(size=4, color='#2196F3') # Small clickable markers
            ))
    
    # Add cycle overlay if provided
    if cycle_overlay is not None:
        # Align with price data
        if len(cycle_overlay) == len(df):
            fig.add_trace(go.Scatter(
                x=df['datetime'],
                y=cycle_overlay,
                mode='lines',
                name='Cycle Component',
                line=dict(color='#FF6B6B', width=2, dash='dash'),
                opacity=0.7
            ))
    
    # Add analysis range visual markers if provided
    if analysis_range is not None:
        start_date, end_date = analysis_range
        
        # Convert to pandas Timestamps
        start_ts = pd.Timestamp(start_date)
        # For end date, add one day using datetime arithmetic
        import datetime
        end_datetime = datetime.datetime.combine(end_date, datetime.time.max)
        end_ts = pd.Timestamp(end_datetime)
        
        # Add shaded region for analyzed period
        fig.add_vrect(
            x0=start_ts,
            x1=end_ts,
            fillcolor="yellow",
            opacity=0.1,
            layer="below",
            line_width=0
        )
        
        # Add vertical lines at start and end (without annotations to avoid timestamp issues)
        fig.add_shape(
            type="line",
            x0=start_ts,
            x1=start_ts,
            y0=0,
            y1=1,
            yref="paper",
            line=dict(color="yellow", width=2, dash="dash")
        )
        
        fig.add_shape(
            type="line",
            x0=end_ts,
            x1=end_ts,
            y0=0,
            y1=1,
            yref="paper",
            line=dict(color="yellow", width=2, dash="dash")
        )
        
        # Add annotations separately
        fig.add_annotation(
            x=start_ts,
            y=1.05,
            yref="paper",
            text="Analysis Start",
            showarrow=False,
            font=dict(size=10, color="yellow")
        )
        
        fig.add_annotation(
            x=end_ts,
            y=1.05,
            yref="paper",
            text="Analysis End",
            showarrow=False,
            font=dict(size=10, color="yellow")
        )
    
    # Add multiple cycle overlays if provided
    if cycle_overlays is not None and len(cycle_overlays) > 0:
        # ================================================================
        # DUAL Y-AXIS: Price on left, Cycle Amplitude on right
        # ================================================================

        # 8-color palette for cycles
        colors = [
            '#FF6B6B',  # Red
            '#4ECDC4',  # Teal
            '#45B7D1',  # Blue
            '#FFA07A',  # Salmon
            '#98D8C8',  # Mint
            '#FFE66D',  # Yellow
            '#A8E6CF',  # Light green
            '#FF8B94',  # Pink
        ]

        for idx, overlay in enumerate(cycle_overlays):
            # Use GOLD for composite, otherwise cycle through palette
            if overlay.get('is_composite', False):
                color = '#FFD700'  # GOLD for composite
                line_width = 3
                cycle_label = overlay['length']  # Already formatted like "Composite (3 cycles)"
            else:
                color = colors[idx % len(colors)]
                line_width = 2
                cycle_label = f"Cycle {overlay['length']}d"

            cycle_component = overlay['component']

            # Align cycle with price data
            if len(cycle_component) == len(df):
                # Use TRUE amplitude values on secondary Y-axis (no scaling!)
                fig.add_trace(go.Scatter(
                    x=df['datetime'],
                    y=cycle_component,  # TRUE amplitude (e.g., 7, 10)
                    mode='lines',
                    name=f'{cycle_label}',
                    line=dict(color=color, width=line_width),
                    opacity=0.8,
                    yaxis='y2',  # Secondary Y-axis for cycle amplitude
                    hovertemplate=f'<b>{cycle_label}</b><br>' +
                                 'Date: %{x}<br>' +
                                 'Amplitude: %{y:.2f}<br>' +
                                 '<extra></extra>'
                ))
    
    # Update layout with dual Y-axes
    layout_config = dict(
        title=dict(text=title, font=dict(size=16)),
        xaxis_title="Date",
        yaxis_title="Price",
        template="plotly_dark",
        hovermode='x unified',
        clickmode='event+select',  # Enable click-to-select
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        ),
        xaxis=dict(
            rangeslider=dict(visible=False), # Disable native range slider (using Streamlit slider instead)
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)',
            hoverformat='%Y-%m-%d'  # Show full date on hover
        ),
        yaxis=dict(
            title="Price",
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)',
            side='left'
        ),
        plot_bgcolor='rgba(0, 0, 0, 0.1)',
        paper_bgcolor='rgba(0, 0, 0, 0)',
        margin=dict(l=50, r=80, t=50, b=50),  # More right margin for 2nd axis
        height=650 # Increased height
    )

    # Add secondary Y-axis for cycle amplitudes (if cycles are present)
    if cycle_overlays is not None and len(cycle_overlays) > 0:
        layout_config['yaxis2'] = dict(
            title=dict(
                text="Cycle Amplitude",
                font=dict(color='#FF6B6B')
            ),
            tickfont=dict(color='#FF6B6B'),
            overlaying='y',
            side='right',
            showgrid=False,
            zeroline=True,
            zerolinecolor='rgba(255, 255, 255, 0.2)',
            zerolinewidth=1
        )

    fig.update_layout(**layout_config)
    
    return fig


def create_multi_cycle_overlay(df: pd.DataFrame, 
                               cycles_data: List[dict],
                               selected_cycles: List[int]) -> go.Figure:
    """
    Create price chart with multiple cycle overlays.
    
    Args:
        df: Price DataFrame
        cycles_data: List of cycle dictionaries
        selected_cycles: List of cycle lengths to display
        
    Returns:
        Plotly figure object
    """
    # Convert timestamp to datetime
    if 'timestamp' in df.columns:
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
    
    fig = create_price_chart(df, title="Price with Cycle Overlays")
    
    # Colors for different cycles
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8']
    
    for idx, cycle_length in enumerate(selected_cycles):
        color = colors[idx % len(colors)]
        
        # Generate cycle overlay (simplified sine wave for now)
        # In production, this would use the actual extracted cycle component
        t = np.arange(len(df))
        phase = 0  # Get from cycle data
        amplitude = df['close'].mean() * 0.1  # Simplified
        
        cycle = amplitude * np.sin(2 * np.pi * t / cycle_length + phase)
        cycle_overlay = df['close'].mean() + cycle
        
        fig.add_trace(go.Scatter(
            x=df['datetime'],
            y=cycle_overlay,
            mode='lines',
            name=f'Cycle {cycle_length}',
            line=dict(color=color, width=1.5, dash='dash'),
            opacity=0.6
        ))

    return fig


def create_cycle_alignment_chart(df: pd.DataFrame,
                                 cycle_overlays: Optional[List] = None,
                                 chart_type: str = 'line') -> go.Figure:
    """
    Create cycle-price alignment chart with two-step normalization.

    Shows close price and theoretical cycles as separate lines for visual
    alignment comparison. Cycles are normalized using collective min/max
    to preserve relative amplitude relationships while fitting to price range.

    Args:
        df: DataFrame with columns: timestamp, open, high, low, close
        cycle_overlays: List of cycle overlays to display
            Each dict: {'length': int, 'component': np.ndarray, 'amplitude': float}
        chart_type: 'line' or 'candlestick' for price display

    Returns:
        Plotly figure object
    """
    # Convert timestamp to datetime
    if 'timestamp' in df.columns:
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')

    fig = go.Figure()

    # Get price range for normalization
    price_min = df['close'].min()
    price_max = df['close'].max()
    price_range = price_max - price_min

    # Add cycle overlays if provided (with two-step normalization)
    if cycle_overlays is not None and len(cycle_overlays) > 0:
        # ================================================================
        # TWO-STEP NORMALIZATION:
        # Step 1: Cycles already preserve relative amplitudes (from unified scaling)
        # Step 2: Collective min-max normalization to fit price range
        # ================================================================

        # Find collective min/max across ALL cycle components
        collective_min = min([overlay['component'].min() for overlay in cycle_overlays])
        collective_max = max([overlay['component'].max() for overlay in cycle_overlays])
        collective_range = collective_max - collective_min

        if collective_range == 0:
            collective_range = 1.0  # Avoid division by zero

        # Color palette for cycles
        colors = [
            '#FF6B6B',  # Red
            '#4ECDC4',  # Teal
            '#45B7D1',  # Blue
            '#FFA07A',  # Salmon
            '#98D8C8',  # Mint
            '#FFE66D',  # Yellow
            '#A8E6CF',  # Light green
            '#FF8B94',  # Pink
        ]

        # Normalize and plot each cycle
        for idx, overlay in enumerate(cycle_overlays):
            # Use GOLD for composite, otherwise cycle through palette
            if overlay.get('is_composite', False):
                color = '#FFD700'  # GOLD for composite
                line_width = 3
                cycle_label = overlay['length']  # Already formatted like "Composite (3 cycles)"
            else:
                color = colors[idx % len(colors)]
                line_width = 2
                cycle_label = f"Cycle {overlay['length']}d"

            cycle_component = overlay['component']

            # Align cycle with price data
            if len(cycle_component) == len(df):
                # Step 2: Normalize to [0, 1] using COLLECTIVE bounds
                normalized = (cycle_component - collective_min) / collective_range

                # Scale to price range
                aligned_cycle = price_min + (normalized * price_range)

                # Plot as separate line
                fig.add_trace(go.Scatter(
                    x=df['datetime'],
                    y=aligned_cycle,
                    mode='lines',
                    name=f'{cycle_label} (aligned)',
                    line=dict(color=color, width=line_width),
                    opacity=0.8,
                    hovertemplate=f'<b>{cycle_label}</b><br>' +
                                 'Date: %{x}<br>' +
                                 'Aligned: %{y:.2f}<br>' +
                                 '<extra></extra>'
                ))

    # Add close price as reference (on top for visibility)
    if chart_type == 'candlestick':
        # Check if OHLC data is available
        has_ohlc = all(col in df.columns and df[col].notna().any()
                       for col in ['open', 'high', 'low', 'close'])

        if has_ohlc:
            fig.add_trace(go.Candlestick(
                x=df['datetime'],
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='Price',
                increasing_line_color='#26a69a',
                decreasing_line_color='#ef5350'
            ))
        else:
            # Fallback to line if OHLC not available
            fig.add_trace(go.Scatter(
                x=df['datetime'],
                y=df['close'],
                mode='lines',
                name='Close Price',
                line=dict(color='#2196F3', width=2.5),
                opacity=1.0,
                hovertemplate='<b>Close Price</b><br>' +
                             'Date: %{x}<br>' +
                             'Price: %{y:.2f}<br>' +
                             '<extra></extra>'
            ))
    else:
        # Line chart (default)
        fig.add_trace(go.Scatter(
            x=df['datetime'],
            y=df['close'],
            mode='lines',
            name='Close Price',
            line=dict(color='#2196F3', width=2.5),
            opacity=1.0,
            hovertemplate='<b>Close Price</b><br>' +
                         'Date: %{x}<br>' +
                         'Price: %{y:.2f}<br>' +
                         '<extra></extra>'
        ))

    # Update layout
    fig.update_layout(
        title=dict(text="Cycle-Price Alignment Analysis", font=dict(size=16)),
        xaxis_title="Date",
        yaxis_title="Price",
        template="plotly_dark",
        hovermode='x unified',
        showlegend=True,
        xaxis=dict(
            rangeslider=dict(visible=False),
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)'
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)'
        ),
        plot_bgcolor='rgba(0, 0, 0, 0.1)',
        paper_bgcolor='rgba(0, 0, 0, 0)',
        margin=dict(l=50, r=20, t=50, b=50)
    )

    return fig
