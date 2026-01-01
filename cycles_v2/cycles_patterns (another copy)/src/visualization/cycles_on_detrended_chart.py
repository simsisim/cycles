"""
Detrended price with cycle overlays visualization.
Shows cycles overlaid on the detrended data.
"""

import plotly.graph_objects as go
import pandas as pd
import numpy as np
from typing import Optional, List


def create_cycles_on_detrended_chart(df: pd.DataFrame,
                                     detrended: np.ndarray,
                                     cycle_overlays: Optional[List] = None,
                                     title: str = "Selected Cycles on Detrended Data") -> go.Figure:
    """
    Create detrended data with cycle overlays.
    
    Args:
        df: DataFrame with timestamp column
        detrended: Detrended price array
        cycle_overlays: List of cycle overlays
            Each dict: {'length': int, 'component': np.ndarray}
        title: Chart title
        
    Returns:
        Plotly figure object
    """
    # Convert timestamp to datetime
    if 'timestamp' in df.columns:
        df = df.copy()
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')
    
    fig = go.Figure()
    
    # Add detrended data (base layer)
    fig.add_trace(go.Scatter(
        x=df['datetime'],
        y=detrended,
        mode='lines',
        name='Detrended Price',
        line=dict(color='#4ECDC4', width=1.5),
        opacity=0.5,
        hovertemplate='<b>Detrended</b><br>' +
                     'Date: %{x}<br>' +
                     'Value: %{y:.2f}<br>' +
                     '<extra></extra>'
    ))
    
    # Add zero line for reference
    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray",
        line_width=1,
        annotation_text="Zero",
        annotation_position="right"
    )
    
    # Add cycle overlays if provided
    if cycle_overlays is not None and len(cycle_overlays) > 0:
        # 8-color palette for individual cycles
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

        # Track color index separately (don't count composite)
        color_idx = 0

        for overlay in cycle_overlays:
            cycle_length = overlay['length']
            cycle_component = overlay['component']
            is_composite = overlay.get('is_composite', False)

            # Overlay cycle on detrended data (just the component itself)
            if len(cycle_component) == len(df):
                # Special styling for COMPOSITE
                if is_composite:
                    fig.add_trace(go.Scatter(
                        x=df['datetime'],
                        y=cycle_component,
                        mode='lines',
                        name=f'🔷 {cycle_length}',  # Icon to distinguish
                        line=dict(color='#FFD700', width=4.0, dash='solid'),  # GOLD, THICK
                        opacity=1.0,  # Full opacity
                        hovertemplate=f'<b>{cycle_length}</b><br>' +
                                     'Date: %{x}<br>' +
                                     'Value: %{y:.2f}<br>' +
                                     '<extra></extra>'
                    ))
                else:
                    # Regular individual cycle
                    color = colors[color_idx % len(colors)]
                    color_idx += 1  # Increment only for non-composite

                    fig.add_trace(go.Scatter(
                        x=df['datetime'],
                        y=cycle_component,
                        mode='lines',
                        name=f'Cycle {cycle_length}d',
                        line=dict(color=color, width=2.5, dash='solid'),
                        opacity=0.8,
                        hovertemplate=f'<b>Cycle {cycle_length}d</b><br>' +
                                     'Date: %{x}<br>' +
                                     'Value: %{y:.2f}<br>' +
                                     '<extra></extra>'
                    ))
    
    # Update layout
    fig.update_layout(
        title=dict(
            text=title + "<br><sub>Raw cycle components extracted from detrended data</sub>",
            font=dict(size=14)
        ),
        xaxis_title="Date",
        yaxis_title="Detrended Value",
        template="plotly_dark",
        hovermode='x unified',
        showlegend=True,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01,
            bgcolor="rgba(0,0,0,0.5)"
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)'
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)',
            zeroline=True,
            zerolinecolor='rgba(128, 128, 128, 0.3)',
            zerolinewidth=2
        ),
        plot_bgcolor='rgba(0, 0, 0, 0.1)',
        paper_bgcolor='rgba(0, 0, 0, 0)',
        margin=dict(l=50, r=20, t=60, b=50),
        height=900  # Increased height x3 (300 -> 900)
    )

    return fig
