"""
Cycle comparison chart: Theoretical sine vs Bandpass filtered component.
Shows how well the fitted sine model matches the actual extracted cycle.
"""
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from typing import Dict


def create_cycle_comparison_chart(
    dates: np.ndarray,
    projected_component: np.ndarray,
    theoretical_component: np.ndarray,
    cycle_length: int,
    amplitude: float,
    phase: float,
    A_fit: float = None,
    A_disp: float = None
) -> go.Figure:
    """
    Create comparison chart showing theoretical sine vs bandpass filtered component.

    Args:
        dates: Date array (datetime) for X-axis
        projected_component: Bandpass filtered cycle component (blue line, has trembles)
        theoretical_component: Theoretical sine wave fitted (red line, global smooth)
        cycle_length: Cycle length in bars
        amplitude: Fitted amplitude (A_fit)
        phase: Fitted phase in degrees
        A_fit: Reference amplitude used for normalization
        A_disp: Display amplitude (both signals scaled to this)

    Returns:
        Plotly figure with cycle comparison only
    """
    # Create single panel figure for cycle comparison
    fig = go.Figure()

    # Bandpass filtered component (BLUE - filtered cycle with trembles)
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=projected_component,
            mode='lines',
            name='Bandpass Filtered Component',
            line=dict(color='steelblue', width=2),
            opacity=0.8,
            hovertemplate='<b>Date:</b> %{x}<br><b>Filtered:</b> %{y:.4f}<extra></extra>'
        )
    )

    # Theoretical sine wave (RED - fitted perfect sine)
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=theoretical_component,
            mode='lines',
            name=f'Theoretical {cycle_length}-bar Sine',
            line=dict(color='red', width=2.5),
            hovertemplate='<b>Date:</b> %{x}<br><b>Theoretical:</b> %{y:.4f}<extra></extra>'
        )
    )

    # Zero line for reference
    fig.add_hline(
        y=0,
        line=dict(color='white', width=0.5, dash='dot'),
        opacity=0.5
    )

    # Update layout
    fig.update_layout(
        title=dict(
            text=f'Cycle Component Analysis: {cycle_length}-bar Cycle (Fitted Amplitude={amplitude:.2f}, Phase={phase:.0f}°)',
            font=dict(size=14)
        ),
        xaxis_title="Date",
        yaxis_title="Cycle Amplitude",
        template="plotly_dark",
        height=350,
        showlegend=True,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="right",
            x=0.99,
            bgcolor="rgba(0,0,0,0.5)"
        ),
        hovermode='x unified',
        xaxis=dict(
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)'
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)'
        ),
        plot_bgcolor='rgba(0, 0, 0, 0.1)',
        paper_bgcolor='rgba(0, 0, 0, 0)',
        margin=dict(l=60, r=20, t=60, b=50)
    )

    # Add annotation explaining the comparison
    fig.add_annotation(
        text="<i>Blue: Bandpass filtered component (±50% bandwidth, trembles from noise) | Red: Theoretical sine (global fit, smooth)</i>",
        xref="paper", yref="paper",
        x=0.5, y=-0.12,
        showarrow=False,
        font=dict(size=10, color="gray")
    )

    return fig
