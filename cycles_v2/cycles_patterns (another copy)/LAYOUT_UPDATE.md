# Dashboard Layout Update

## Summary of Changes

### 1. **Layout Reorganization** ✅

**Before**:
- Cycles table on right (35% width)
- Empty spacer on left (65% width)
- Price chart below (full width)

**After**:
- **Price chart on LEFT** (65% width)
- **Cycles table on RIGHT** (35% width)
- Side-by-side layout for better comparison

### 2. **New Cycle Comparison Panel** ✅

**Feature**: When exactly **1 cycle** is selected from the table, a comparison panel appears below showing:

- **Blue Line**: Bandpass filtered component (actual extracted cycle from price data)
- **Red Line**: Theoretical sine wave (fitted perfect sine from Goertzel)

**Purpose**: Validate cycle genuineness by comparing:
- How well the theoretical model matches reality
- Whether amplitude is stable or varies over time
- If phase shifts occur (divergence between lines)

### 3. **Implementation Details**

#### New File Created:
- `src/visualization/cycle_comparison_chart.py` - Plotly chart with 2 subplots:
  - Top: Price data
  - Bottom: Blue (bandpass) vs Red (theoretical) comparison

#### Modified Files:

**`src/ui/dashboard.py`**:

1. **Lines 997-1050**: Reorganized layout
   - Changed `col_spacer` → `col_price`
   - Moved price chart into left column
   - Kept table in right column

2. **Lines 1132-1159**: Cycle extraction logic
   - When 1 cycle selected: Extract BOTH components
     - `use_gdft=False` → Bandpass filtered (actual)
     - `use_gdft=True` → Theoretical sine (fitted)
   - Store in `st.session_state.cycle_comparison_data`
   - Clear when multiple/no cycles selected

3. **Lines 1221-1265**: Cycle comparison panel
   - Only shows when `cycle_comparison_data` exists
   - Displays comparison chart
   - Includes helpful explanation in expander

**`src/analysis/goertzel.py`**:

Critical fixes (already completed):
1. **Lines 33-34**: GDFT arbitrary frequency evaluation
   - Removed FFT bin rounding
   - Now evaluates at exact frequencies

2. **Lines 148-189**: Window normalization
   - Coherent gain for amplitude
   - Energy gain for power
   - Correct normalization for both modes

## User Workflow

1. **Analyze symbol** → Get cycles ranked by strength
2. **Check "Overlay"** on cycles in table → See theoretical sines on price chart
3. **Select exactly 1 cycle** → Comparison panel appears below
4. **View comparison**:
   - Blue line shows actual extracted cycle (bandpass filter)
   - Red line shows fitted theoretical sine (Goertzel)
   - Divergence indicates cycle quality

## Benefits

✅ **Better Layout**: Price and table side-by-side (like test3.py example)
✅ **Cycle Validation**: Visual confirmation of cycle genuineness
✅ **Researcher Workflow**: Matches the comparison methodology from test3.py
✅ **Educational**: Shows difference between theoretical model and reality

## Example Use Case

**Scenario**: 345-bar cycle detected with high Bartels score

1. Select the 345-bar cycle in table
2. Comparison panel shows:
   - If blue and red align well → Cycle is genuine and stable
   - If they diverge significantly → Cycle amplitude varies or phase shifts
   - Helps decide whether to trade based on this cycle

## Technical Notes

- Bandpass filter uses ±20% bandwidth around target cycle
- Theoretical sine uses amplitude/phase from Goertzel GDFT
- Both components are extracted from detrended data
- Comparison only available for single cycle selection (keeps UI clean)
