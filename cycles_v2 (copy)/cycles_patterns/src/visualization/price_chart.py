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
                       cycle_overlays: Optional[List] = None) -> go.Figure:
    """
    Create price chart visualization.
    
    Args:
        df: DataFrame with columns: timestamp, open, high, low, close
        cycle_overlay: Optional single cycle component (legacy)
        title: Chart title
        analysis_range: Optional (start_date, end_date) tuple for visual markers
        cycle_overlays: List of cycle overlays to display
            Each dict: {'length': int, 'component': np.ndarray, 'amplitude': float}
        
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
    
    if has_ohlc:
        # Candlestick chart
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
        # Line chart (close only)
        fig.add_trace(go.Scatter(
            x=df['datetime'],
            y=df['close'],
            mode='lines',
            name='Close Price',
            line=dict(color='#2196F3', width=2)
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
            color = colors[idx % len(colors)]
            cycle_length = overlay['length']
            cycle_component = overlay['component']
            
            # Align cycle with price data
            if len(cycle_component) == len(df):
                # Add cycle component to actual closing price for true overlay
                # This shows the cyclic pattern on top of the actual price movement
                cycle_values = df['close'].values + cycle_component
                
                fig.add_trace(go.Scatter(
                    x=df['datetime'],
                    y=cycle_values,
                    mode='lines',
                    name=f'Cycle {cycle_length}d',
                    line=dict(color=color, width=2, dash='dash'),
                    opacity=0.7,
                    hovertemplate=f'<b>Cycle {cycle_length}d</b><br>' +
                                 'Date: %{x}<br>' +
                                 'Value: %{y:.2f}<br>' +
                                 '<extra></extra>'
                ))
    
    # Update layout
    fig.update_layout(
        title=dict(text=title, font=dict(size=16)),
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
