"""
Detrended data visualization component.
Shows the detrended price data used for cycle analysis.
"""

import plotly.graph_objects as go
import pandas as pd
import numpy as np
from typing import Optional


def create_detrended_chart(df: pd.DataFrame,
                           detrended: np.ndarray,
                           trend: Optional[np.ndarray] = None,
                           title: str = "Detrended Price Data",
                           method: str = "hp") -> go.Figure:
    """
    Create detrended data visualization showing actual close price vs detrended price.

    Args:
        df: DataFrame with timestamp and close columns
        detrended: Detrended price array
        trend: Optional extracted trend array
        title: Chart title
        method: Detrending method name ('hp', 'linear', 'hamilton', etc.)

    Returns:
        Plotly figure object
    """
    # Convert timestamp to datetime
    if 'timestamp' in df.columns:
        df = df.copy()
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')

    fig = go.Figure()

    # Add actual close price
    if 'close' in df.columns:
        fig.add_trace(go.Scatter(
            x=df['datetime'],
            y=df['close'].values,
            mode='lines',
            name='Actual Close Price',
            line=dict(color='#FFD700', width=2),
            opacity=0.8,
            hovertemplate='<b>Date:</b> %{x}<br>' +
                         '<b>Close:</b> %{y:.2f}<br>' +
                         '<extra></extra>'
        ))

    # Add trend if provided
    if trend is not None:
        # Format method name for display
        method_names = {
            'hp': 'HP Filter',
            'hamilton': 'Hamilton Filter',
            'linear': 'Linear Detrend',
            'poly': 'Polynomial Detrend',
            'ma': 'Moving Average'
        }
        method_display = method_names.get(method, method.upper())

        fig.add_trace(go.Scatter(
            x=df['datetime'],
            y=trend,
            mode='lines',
            name=f'Extracted Trend ({method_display})',
            line=dict(color='#FF6B6B', width=2.5),
            opacity=0.9,
            hovertemplate='<b>Date:</b> %{x}<br>' +
                         '<b>Trend:</b> %{y:.2f}<br>' +
                         '<extra></extra>'
        ))

    # Update layout
    method_names = {
        'hp': 'HP Filter',
        'hamilton': 'Hamilton Filter',
        'linear': 'Linear Detrend',
        'poly': 'Polynomial Detrend',
        'ma': 'Moving Average'
    }
    method_display = method_names.get(method, method.upper())

    fig.update_layout(
        title=dict(
            text=title + f"<br><sub>Actual Close Price vs Extracted Trend ({method_display})</sub>",
            font=dict(size=14)
        ),
        xaxis_title="Date",
        yaxis_title="Price",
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
        height=600  # Increased height x2 (300 -> 600)
    )
    
    return fig
