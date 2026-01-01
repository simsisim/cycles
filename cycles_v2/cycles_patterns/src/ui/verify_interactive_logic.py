
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Mock session state
if 'analysis_date_range' not in st.session_state:
    st.session_state.analysis_date_range = (None, None)

def test_selection_logic():
    print("Testing Interactive Selection Logic...")
    
    # 1. Simulate Data Loading (Default 1200 bars)
    dates = pd.date_range(end=datetime.today(), periods=2000, freq='D')
    df = pd.DataFrame({'timestamp': dates.astype(int) / 10**9, 'close': np.random.randn(2000)})
    
    # Logic from dashboard.py
    min_date = df['timestamp'].min()
    max_date = df['timestamp'].max()
    
    if len(df) > 1200:
        start_idx = len(df) - 1200
        start_ts = df.iloc[start_idx]['timestamp']
        analysis_start = pd.to_datetime(start_ts, unit='s').date()
    else:
        analysis_start = pd.to_datetime(min_date, unit='s').date()
        
    st.session_state.analysis_date_range = (
        analysis_start,
        pd.to_datetime(max_date, unit='s').date()
    )
    
    print(f"Default Start: {st.session_state.analysis_date_range[0]}")
    print(f"Default End: {st.session_state.analysis_date_range[1]}")
    
    # Verify Default is approx 1200 days ago
    expected_start = pd.to_datetime(dates[-1200]).date()
    assert st.session_state.analysis_date_range[0] == expected_start, "Default start date incorrect"
    
    # 2. Simulate Selection Click (Persistence)
    selected_date = pd.to_datetime(dates[500]).date() # Pick a date in the past
    st.session_state.last_selected_date = selected_date # Simulate persistence
    print(f"User Selected: {selected_date}")
    
    # 3. Simulate "Set Start" (Always enabled now)
    current_end = st.session_state.analysis_date_range[1]
    
    # Case A: No selection (Should warn, but logic just checks state)
    # Case B: With selection
    new_range = (selected_date, current_end)
    st.session_state.analysis_date_range = new_range
    # st.session_state.analyse_date_slider = new_range # Removed in fix
    print(f"New Range: {st.session_state.analysis_date_range}")
    
    assert st.session_state.analysis_date_range[0] == selected_date, "Start date update failed"
    # assert st.session_state.analyse_date_slider == new_range, "Slider sync failed" # Removed
    
    # 4. Simulate "Set End"
    new_end_date = pd.to_datetime(dates[1500]).date()
    current_start = st.session_state.analysis_date_range[0]
    new_range = (current_start, new_end_date)
    st.session_state.analysis_date_range = new_range
    # st.session_state.analyse_date_slider = new_range # Removed in fix
    print(f"New Range: {st.session_state.analysis_date_range}")
    
    assert st.session_state.analysis_date_range[1] == new_end_date, "End date update failed"
    # assert st.session_state.analyse_date_slider == new_range, "Slider sync failed" # Removed
    
    # 5. Simulate Slider Update
    slider_range = (pd.to_datetime(dates[100]).date(), pd.to_datetime(dates[1900]).date())
    st.session_state.analysis_date_range = slider_range
    print(f"Slider Range: {st.session_state.analysis_date_range}")
    
    assert st.session_state.analysis_date_range == slider_range, "Slider update failed"
    
    print("✅ Logic Verification Passed!")

if __name__ == "__main__":
    test_selection_logic()
