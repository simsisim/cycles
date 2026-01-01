"""
Enhanced table component with cycle strength ranking.
"""

import pandas as pd
import streamlit as st
from typing import List, Dict


def render_enhanced_cycle_table(cycles: List[Dict],
                               bartels_threshold: float = 49.0,
                               editable: bool = True,
                               qspectrum_mode: bool = False) -> pd.DataFrame:
    """
    Render enhanced cycle table with ranking and optional overlay checkboxes.

    Args:
        cycles: List of cycle dictionaries from detector
        bartels_threshold: Threshold for status determination
        editable: If True, adds 'Overlay' checkbox column for chart plotting
        qspectrum_mode: If True, adds Q-Spectrum columns (WFA, harmonics, FSM)

    Returns:
        DataFrame formatted for display
    """
    if not cycles:
        return pd.DataFrame()

    # Convert to DataFrame
    df = pd.DataFrame(cycles)

    # Add rank column
    df.insert(0, 'rank', range(1, len(df) + 1))

    # Add overlay selection column (if editable)
    if editable:
        df.insert(1, 'overlay', False)  # Checkbox column, default unchecked

    # Select and order columns
    if qspectrum_mode:
        # Q-Spectrum columns: add WFA score, harmonics count, and FSM
        display_cols = ['rank', 'length', 'amplitude', 'strength', 'strn', 'stab', 'wfa_score',
                       'harmonics_count', 'fsm', 'bartels', 'status', 'phase']
    else:
        # Standard columns
        display_cols = ['rank', 'length', 'amplitude', 'strength', 'strn', 'stab', 'bartels', 'status', 'phase']

    if editable:
        display_cols.insert(1, 'overlay')

    # Handle optional columns
    available_cols = [col for col in display_cols if col in df.columns]
    df = df[available_cols]
    
    # Round numeric columns
    if 'amplitude' in df.columns:
        df['amplitude'] = df['amplitude'].round(2)
    if 'strength' in df.columns:
        df['strength'] = df['strength'].round(3)
    if 'strn' in df.columns:
        df['strn'] = df['strn'].astype(int)  # Category 1-5
    if 'stab' in df.columns:
        df['stab'] = df['stab'].round(3)  # Correlation 0-1
    if 'bartels' in df.columns:
        df['bartels'] = df['bartels'].round(1)
    if 'phase' in df.columns:
        df['phase'] = df['phase'].round(0)

    # Q-Spectrum columns
    if 'wfa_score' in df.columns:
        df['wfa_score'] = df['wfa_score'].round(1)
    if 'fsm' in df.columns:
        df['fsm'] = df['fsm'].astype(int)

    # Rename for display
    rename_map = {
        'rank': '#',
        'length': 'Length',
        'amplitude': 'Amplitude',
        'strength': 'Strength',
        'strn': 'Strn',
        'stab': 'Stab',
        'bartels': 'Bartels (%)',
        'status': 'Status',
        'phase': 'Phase (°)',
        'wfa_score': 'WFA Score',
        'harmonics_count': 'Harmonics',
        'fsm': 'FSM'
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
    
    return df


def create_enhanced_dataframe_config(editable: bool = True, qspectrum_mode: bool = False):
    """
    Create column configuration for enhanced cycle table.

    Args:
        editable: If True, includes checkbox column configuration
        qspectrum_mode: If True, includes Q-Spectrum column configurations
    """
    config = {
        "#": st.column_config.NumberColumn(
            "#",
            help="Rank by Cycle Strength (Amplitude/Length)",
            format="%d",
            width="small"
        ),
    }

    # Add checkbox column for overlay selection
    if editable:
        config["overlay"] = st.column_config.CheckboxColumn(
            "Plot",
            help="Check to overlay this cycle on the price chart",
            default=False,
            width="small"
        )

    config.update({
        "Length": st.column_config.NumberColumn(
            "Length",
            help="Cycle length in bars",
            format="%d",
            width="medium"
        ),
        "Amplitude": st.column_config.NumberColumn(
            "Amplitude",
            help="Cycle amplitude (magnitude)",
            format="%.2f",
            width="small"
        ),
        "Strength": st.column_config.NumberColumn(
            "Strength",
            help="Cycle Strength = Amplitude/Length (influence per bar) ⭐",
            format="%.3f",
            width="small"
        ),
        "Strn": st.column_config.NumberColumn(
            "Strn",
            help="Strength Category (1-5, percentile-based): 5=strongest 20%, 4=next 20%, etc.",
            format="%d",
            width="small"
        ),
        "Stab": st.column_config.NumberColumn(
            "Stab",
            help="Stability: Correlation between theoretical sine and filtered component (0-1, higher = more stable)",
            format="%.3f",
            width="small"
        )
    })

    # Q-Spectrum specific columns
    if qspectrum_mode:
        config.update({
            "WFA Score": st.column_config.ProgressColumn(
                "WFA Score",
                help="Walk Forward Analysis forecast score (0-100). Higher = better out-of-sample forecast",
                min_value=0,
                max_value=100,
                format="%.1f"
            ),
            "Harmonics": st.column_config.NumberColumn(
                "Harmonics",
                help="Number of harmonics (2x, 3x, 4x periods) confirmed",
                format="%d",
                width="small"
            ),
            "FSM": st.column_config.NumberColumn(
                "FSM",
                help="Forecast Stock Memory: how many recent cycles the pattern has been active",
                format="%d",
                width="small"
            )
        })

    config.update({
        "Bartels (%)": st.column_config.ProgressColumn(
            "Bartels (%)",
            help="Statistical genuineness: (1-Bartels_score)×100",
            min_value=0,
            max_value=100,
            format="%.1f%%"
        ),
        "Status": st.column_config.TextColumn(
            "Status",
            help="Cycle quality assessment"
        ),
        "Phase (°)": st.column_config.NumberColumn(
            "Phase (°)",
            help="Current phase at data end (0-360°)",
            format="%.0f°"
        )
    })

    return config


def format_diagnostics(diagnostics: Dict) -> str:
    """
    Format diagnostic information for display.
    
    Args:
        diagnostics: Diagnostics dictionary from enhanced detector
        
    Returns:
        Formatted string
    """
    if not diagnostics:
        return ""
    
    lines = []
    
    # Detrending info
    if 'detrending' in diagnostics:
        dt = diagnostics['detrending']
        lines.append("**Detrending:**")
        lines.append(f"- Variance reduction: {dt.get('variance_reduction_pct', 0):.1f}%")
        lines.append(f"- Valid: {'✓' if dt.get('is_valid', False) else '✗'}")
    
    # Cycle detection info
    if 'raw_cycles_detected' in diagnostics:
        lines.append("\n**Cycle Detection:**")
        lines.append(f"- Raw cycles found: {diagnostics['raw_cycles_detected']}")
        lines.append(f"- Genuine cycles: {diagnostics.get('genuine_cycles_count', 0)}")
        lines.append(f"- Filtered out: {diagnostics.get('filtered_count', 0)}")
        lines.append(f"- Final output: {diagnostics.get('final_cycles_count', 0)}")
    
    return "\n".join(lines)
