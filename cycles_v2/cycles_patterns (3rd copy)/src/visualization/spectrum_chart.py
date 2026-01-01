"""
Enhanced spectrum chart visualization for whitepaper methodology.
Shows tall/narrow peaks with proper Bartels color coding.
"""

import plotly.graph_objects as go
import numpy as np
from typing import List, Dict, Optional


def create_enhanced_spectrum_chart(periods: np.ndarray,
                                   amplitudes: np.ndarray,
                                   cycles: List[Dict],
                                   bartels_threshold: float = 49.0,
                                   show_full_spectrum: bool = True,
                                   smoothed_amplitudes: Optional[np.ndarray] = None,
                                   show_smoothed: bool = False,
                                   use_power: bool = True,
                                   log_scale: bool = False) -> go.Figure:
    """
    Create enhanced cycle spectrum chart with tall/narrow peaks emphasis.

    Args:
        periods: Period array from spectrum scan
        amplitudes: Spectrum values (either power or amplitude depending on use_power)
        cycles: List of detected cycles
        bartels_threshold: Threshold for significance (default 49%)
        show_full_spectrum: Show full spectrum or just peaks
        smoothed_amplitudes: Optional smoothed spectrum array
        show_smoothed: If True and smoothed_amplitudes provided, show smoothed spectrum
        use_power: If True, values are power (amplitude²). If False, amplitude (linear)
        log_scale: If True, use logarithmic Y-axis

    Returns:
        Plotly figure object
    """
    # Determine labels based on scale type
    if use_power:
        y_label = "Power (Real Units)"
        value_name = "Power"
        subtitle = "Higher peaks = more energy in that cycle"
    else:
        y_label = "Amplitude (Real Units)"
        value_name = "Amplitude"
        subtitle = "Higher peaks = stronger cycles (actual amplitude after detrending)"
    
    fig = go.Figure()

    # Show full spectrum if requested
    if show_full_spectrum and len(periods) > 0:
        # Show raw spectrum (dimmed if smoothed is shown)
        if show_smoothed and smoothed_amplitudes is not None:
            fig.add_trace(go.Scatter(
                x=periods,
                y=amplitudes,
                mode='lines',
                name='Raw Spectrum',
                line=dict(color='#42A5F5', width=1, dash='dot'),
                opacity=0.4,
                hovertemplate='<b>Period:</b> %{x:.0f}<br>' +
                             f'<b>Raw {value_name}:</b> %{{y:.4f}}<br>' +
                             '<extra></extra>'
            ))

            # Show smoothed spectrum (prominent)
            fig.add_trace(go.Scatter(
                x=periods,
                y=smoothed_amplitudes,
                mode='lines',
                name='Smoothed Spectrum',
                line=dict(color='#42A5F5', width=2),
                fill='tozeroy',
                fillcolor='rgba(66, 165, 245, 0.15)',
                hovertemplate='<b>Period:</b> %{x:.0f}<br>' +
                             f'<b>Smoothed {value_name}:</b> %{{y:.4f}}<br>' +
                             '<extra></extra>'
            ))
        else:
            # Show only raw spectrum
            fig.add_trace(go.Scatter(
                x=periods,
                y=amplitudes,
                mode='lines',
                name=f'{value_name} Spectrum',
                line=dict(color='#42A5F5', width=2),
                fill='tozeroy',
                fillcolor='rgba(66, 165, 245, 0.15)',
                hovertemplate='<b>Period:</b> %{x:.0f}<br>' +
                             f'<b>{value_name}:</b> %{{y:.4f}}<br>' +
                             '<extra></extra>'
            ))
    
    # Separate cycles by significance for color coding
    if cycles:
        very_strong = [c for c in cycles if c.get('bartels', 0) >= 80]
        strong = [c for c in cycles if 60 <= c.get('bartels', 0) < 80]
        moderate = [c for c in cycles if bartels_threshold <= c.get('bartels', 0) < 60]
        weak = [c for c in cycles if c.get('bartels', 0) < bartels_threshold]
        
        # Very strong cycles (dark green)
        if very_strong:
            fig.add_trace(go.Scatter(
                x=[c['length'] for c in very_strong],
                y=[c['amplitude'] for c in very_strong],
                mode='markers',
                name='Very Strong (≥80%)',
                marker=dict(
                    symbol='triangle-up',
                    size=14,
                    color='#2E7D32',
                    line=dict(color='white', width=2)
                ),
                text=[f"Bartels: {c.get('bartels', 0):.1f}%<br>" +
                      f"Strength: {c.get('strength', 0):.2f}<br>" +
                      f"Phase: {c.get('phase', 0):.0f}°"
                      for c in very_strong],
                hovertemplate='<b>Length:</b> %{x}<br>' +
                             '<b>Amplitude:</b> %{y:.2f}<br>' +
                             '%{text}' +
                             '<extra></extra>'
            ))
        
        # Strong cycles (green)
        if strong:
            fig.add_trace(go.Scatter(
                x=[c['length'] for c in strong],
                y=[c['amplitude'] for c in strong],
                mode='markers',
                name='Strong (60-80%)',
                marker=dict(
                    symbol='triangle-up',
                    size=12,
                    color='#66BB6A',
                    line=dict(color='white', width=1.5)
                ),
                text=[f"Bartels: {c.get('bartels', 0):.1f}%<br>" +
                      f"Strength: {c.get('strength', 0):.2f}<br>" +
                      f"Phase: {c.get('phase', 0):.0f}°"
                      for c in strong],
                hovertemplate='<b>Length:</b> %{x}<br>' +
                             '<b>Amplitude:</b> %{y:.2f}<br>' +
                             '%{text}' +
                             '<extra></extra>'
            ))
        
        # Moderate cycles (yellow)
        if moderate:
            fig.add_trace(go.Scatter(
                x=[c['length'] for c in moderate],
                y=[c['amplitude'] for c in moderate],
                mode='markers',
                name=f'Moderate ({bartels_threshold:.0f}-60%)',
                marker=dict(
                    symbol='triangle-up',
                    size=10,
                    color='#FFA726',
                    line=dict(color='white', width=1)
                ),
                text=[f"Bartels: {c.get('bartels', 0):.1f}%<br>" +
                      f"Strength: {c.get('strength', 0):.2f}<br>" +
                      f"Phase: {c.get('phase', 0):.0f}°"
                      for c in moderate],
                hovertemplate='<b>Length:</b> %{x}<br>' +
                             '<b>Amplitude:</b> %{y:.2f}<br>' +
                             '%{text}' +
                             '<extra></extra>'
            ))
        
        # Weak cycles (red) - typically filtered out but shown for reference
        if weak:
            fig.add_trace(go.Scatter(
                x=[c['length'] for c in weak],
                y=[c['amplitude'] for c in weak],
                mode='markers',
                name=f'Weak (<{bartels_threshold:.0f}%)',
                marker=dict(
                    symbol='circle',
                    size=8,
                    color='#EF5350',
                    opacity=0.5,
                    line=dict(color='white', width=0.5)
                ),
                text=[f"Bartels: {c.get('bartels', 0):.1f}%<br>" +
                      f"Strength: {c.get('strength', 0):.2f}"
                      for c in weak],
                hovertemplate='<b>Length:</b> %{x}<br>' +
                             '<b>Amplitude:</b> %{y:.2f}<br>' +
                             '%{text}' +
                             '<extra></extra>'
            ))
    
    # Update layout emphasizing tall narrow peaks
    fig.update_layout(
        title=dict(
            text=f"Cycle Spectrum Analysis<br><sub>{subtitle}</sub>",
            font=dict(size=16)
        ),
        xaxis_title="Cycle Length (bars)",
        yaxis_title=y_label,
        template="plotly_dark",
        hovermode='closest',
        showlegend=True,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="right",
            x=0.99,
            bgcolor="rgba(0,0,0,0.5)"
        ),
        xaxis=dict(
            type='linear',
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)'
        ),
        yaxis=dict(
            type='log' if log_scale else 'linear',
            showgrid=True,
            gridcolor='rgba(128, 128, 128, 0.2)'
        ),
        plot_bgcolor='rgba(0, 0, 0, 0.1)',
        paper_bgcolor='rgba(0, 0, 0, 0)',
        margin=dict(l=60, r=20, t=70, b=50),
        annotations=[
            dict(
                text="<i>Green triangles: Bartels ≥ 49% (genuine cycles)</i>",
                xref="paper", yref="paper",
                x=0.5, y=-0.15,
                showarrow=False,
                font=dict(size=10, color="gray")
            )
        ]
    )
    
    return fig


def create_strength_comparison_chart(cycles: List[Dict]) -> go.Figure:
    """
    Create chart comparing amplitude vs cycle strength.
    Shows why strength ranking matters per whitepaper.
    
    Args:
        cycles: List of detected cycles
        
    Returns:
        Plotly figure object
    """
    if not cycles:
        fig = go.Figure()
        fig.add_annotation(
            text="No cycles to display",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16, color="gray")
        )
        return fig
    
    lengths = [c['length'] for c in cycles]
    amplitudes = [c['amplitude'] for c in cycles]
    strengths = [c.get('strength', 0) for c in cycles]
    bartels = [c.get('bartels', 0) for c in cycles]
    
    # Color by Bartels
    colors = ['#66BB6A' if b >= 80 else
              '#FFA726' if b >= 49 else
              '#EF5350' for b in bartels]
    
    fig = go.Figure()
    
    # Amplitude bars
    fig.add_trace(go.Bar(
        x=lengths,
        y=amplitudes,
        name='Amplitude',
        marker=dict(color='rgba(66, 165, 245, 0.6)'),
        yaxis='y',
        hovertemplate='<b>Length:</b> %{x}<br>' +
                     '<b>Amplitude:</b> %{y:.2f}<br>' +
                     '<extra></extra>'
    ))
    
    # Strength line
    fig.add_trace(go.Scatter(
        x=lengths,
        y=strengths,
        name='Strength (Amp/Length)',
        mode='lines+markers',
        line=dict(color='#FF6B6B', width=3),
        marker=dict(size=10, color=colors, line=dict(color='white', width=2)),
        yaxis='y2',
        hovertemplate='<b>Length:</b> %{x}<br>' +
                     '<b>Strength:</b> %{y:.3f}<br>' +
                     '<extra></extra>'
    ))
    
    fig.update_layout(
        title="Amplitude vs Cycle Strength<br><sub>Strength = Amplitude / Length (influence per bar)</sub>",
        xaxis=dict(title="Cycle Length"),
        yaxis=dict(
            title="Amplitude",
            titlefont=dict(color="#42A5F5"),
            tickfont=dict(color="#42A5F5")
        ),
        yaxis2=dict(
            title="Cycle Strength",
            titlefont=dict(color="#FF6B6B"),
            tickfont=dict(color="#FF6B6B"),
            anchor="x",
            overlaying="y",
            side="right"
        ),
        template="plotly_dark",
        hovermode='x unified',
        showlegend=True,
        plot_bgcolor='rgba(0, 0, 0, 0.1)',
        paper_bgcolor='rgba(0, 0, 0, 0)'
    )
    
    return fig
