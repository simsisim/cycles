# Q-Spectrum Technical Implementation Guide

## Architecture Overview

Q-Spectrum is implemented as a **wrapper layer** around `EnhancedCycleDetector`, adding validation stages without modifying existing code.

```
┌─────────────────────────────────────────────────────┐
│                   Dashboard UI                       │
│  ┌────────────────┐         ┌─────────────────┐    │
│  │   Enhanced     │   OR    │   Q-Spectrum    │    │
│  │   Detector     │         │   Analyzer      │    │
│  └────────┬───────┘         └────────┬────────┘    │
│           │                           │              │
│           └───────────┬───────────────┘              │
│                       ▼                              │
│           ┌──────────────────────┐                  │
│           │ EnhancedCycleDetector│                  │
│           └──────────────────────┘                  │
└─────────────────────────────────────────────────────┘
```

### Non-Breaking Design

✅ **Existing code unchanged**
✅ **Both methods available**
✅ **User chooses at runtime**
✅ **No impact on Enhanced Detector**

---

## File Structure

```
src/
├── analysis/
│   ├── enhanced_cycle_detector.py  # Existing - unchanged
│   ├── qspectrum.py                # NEW - Q-Spectrum implementation
│   ├── goertzel.py                 # Existing - unchanged
│   └── bartels_test.py            # Existing - unchanged
│
├── ui/
│   └── dashboard.py                # Modified - added Q-Spectrum toggle
│
└── visualization/
    └── table_component.py          # Modified - added Q-Spectrum columns

tests/
└── test_qspectrum.py               # NEW - Q-Spectrum tests
```

---

## Core Components

### 1. QSpectrumAnalyzer Class

**Location**: `src/analysis/qspectrum.py`

**Purpose**: Wraps EnhancedCycleDetector to add WFA, harmonic validation, and FSM

**Key Methods**:

```python
class QSpectrumAnalyzer:
    def __init__(self, base_detector: EnhancedCycleDetector):
        """Initialize with existing detector"""
        self.detector = base_detector

    def analyze(self, prices, training_pct, enable_wfa,
                enable_harmonic, enable_fsm, ...):
        """Main analysis pipeline"""
        # 1. Split data if WFA enabled
        # 2. Detect cycles on training data
        # 3. Validate on validation data
        # 4. Apply harmonic validation
        # 5. Calculate FSM
        return cycles, diagnostics

    def _walk_forward_validate(self, cycles, train_data,
                               valid_data, error_threshold):
        """WFA implementation"""
        # For each cycle:
        # 1. Fit sine to training data
        # 2. Forecast on validation data
        # 3. Calculate forecast error
        # 4. Filter by threshold
        return validated_cycles

    def _harmonic_validate(self, cycles, tolerance, min_harmonics):
        """Check for 2x, 3x, 4x period harmonics"""
        # For each cycle:
        # 1. Look for harmonics in cycle list
        # 2. Count confirmed harmonics
        # 3. Filter by minimum required
        return validated_cycles

    def _calculate_fsm(self, cycles, prices, min_correlation):
        """Calculate Forecast Stock Memory"""
        # For each cycle:
        # 1. Look back up to 10 complete cycles
        # 2. Check correlation for each recent cycle
        # 3. Count consecutive active cycles
        return cycles_with_fsm
```

### 2. Data Flow

#### Enhanced Detector Path (Unchanged):

```
User selects date range → 1150 bars
    ↓
EnhancedCycleDetector.detect_cycles(all_1150_bars)
    ↓
Detrend all 1150 bars
    ↓
GDFT scan on all 1150 bars
    ↓
Bartels test on all 1150 bars
    ↓
Return cycles
```

#### Q-Spectrum Path (New):

```
User selects date range → 1150 bars
    ↓
QSpectrumAnalyzer.analyze(all_1150_bars, training_pct=70)
    ↓
Split: 805 train, 345 validation
    ↓
EnhancedCycleDetector.detect_cycles(805_train_bars)
    ↓
WFA: Test each cycle's forecast on 345_validation_bars
    ↓
Harmonic Validation: Check for overtones
    ↓
FSM: Calculate life expectancy on all_1150_bars
    ↓
Return validated cycles
```

---

## Algorithm Details

### Walk Forward Analysis (WFA)

**Purpose**: Prevent curve-fitting by testing on unseen data

**Implementation**:

```python
def _walk_forward_validate(self, cycles, train_data, valid_data, threshold):
    validated = []

    for cycle in cycles:
        period = cycle['length']
        phase = cycle['phase']
        amplitude = cycle['amplitude']

        # Fit sine wave to training data
        t_train = np.arange(len(train_data))
        fitted = amplitude * np.sin(2 * np.pi * t_train / period + phase)

        # Forecast on validation data
        t_valid = np.arange(len(train_data), len(train_data) + len(valid_data))
        forecast = amplitude * np.sin(2 * np.pi * t_valid / period + phase)

        # Calculate forecast error
        rmse = np.sqrt(np.mean((valid_data - forecast) ** 2))
        valid_range = np.ptp(valid_data)
        error_pct = (rmse / valid_range) * 100

        # Calculate correlation
        correlation = np.corrcoef(valid_data, forecast)[0, 1]

        # Validate: low error AND positive correlation
        if error_pct < threshold and correlation > 0:
            cycle['wfa_validated'] = True
            cycle['wfa_error'] = error_pct
            cycle['wfa_correlation'] = correlation
            cycle['wfa_score'] = max(0, 100 - error_pct)
            validated.append(cycle)

    return validated
```

**Key Metrics**:
- **RMSE**: Root Mean Square Error between forecast and actual
- **Error %**: RMSE as percentage of validation data range
- **Correlation**: Pearson correlation between forecast and actual
- **WFA Score**: 100 - error_pct (higher is better)

**Filtering Criteria**:
- Error < threshold (default 25%)
- Correlation > 0 (must be positive)

### Harmonic Validation

**Purpose**: Confirm cycles by checking for overtones

**Theory**: Real cycles should show harmonics at 2x, 3x, 4x the base period

**Implementation**:

```python
def _harmonic_validate(self, cycles, tolerance, min_harmonics):
    validated = []

    for cycle in cycles:
        period = cycle['length']
        harmonics_found = []

        # Check for 2x, 3x, 4x harmonics
        for multiplier in [2, 3, 4]:
            harmonic_period = period * multiplier

            # Look for this harmonic in cycle list
            for other_cycle in cycles:
                other_period = other_cycle['length']

                # Check if within tolerance
                if abs(other_period - harmonic_period) / harmonic_period < tolerance:
                    harmonics_found.append({
                        'multiplier': multiplier,
                        'expected': harmonic_period,
                        'actual': other_period,
                        'amplitude': other_cycle['amplitude']
                    })
                    break

        cycle['harmonics'] = harmonics_found
        cycle['harmonics_count'] = len(harmonics_found)
        cycle['harmonic_validated'] = len(harmonics_found) >= min_harmonics

        if cycle['harmonic_validated']:
            validated.append(cycle)

    return validated
```

**Example**:
```
Base cycle: 50 bars
Looking for harmonics at:
- 100 bars (2x): Found at 98 bars ✓ (within 15% tolerance)
- 150 bars (3x): Found at 155 bars ✓
- 200 bars (4x): Not found ✗

Harmonics count: 2
Validated: Yes (≥ min_harmonics=1)
```

### FSM (Forecast Stock Memory)

**Purpose**: Measure how long a cycle has been predictive

**Theory**: Longer active history = more reliable cycle

**Implementation**:

```python
def _calculate_fsm(self, cycles, prices, min_correlation):
    for cycle in cycles:
        period = cycle['length']
        phase = cycle['phase']
        amplitude = cycle['amplitude']

        # Look back up to 10 complete cycles
        max_lookback = min(10, len(prices) // period)

        fsm_count = 0
        fsm_details = []

        # Check each recent cycle (reverse chronological)
        for i in range(max_lookback):
            end_idx = len(prices) - (i * period)
            start_idx = end_idx - period

            if start_idx < 0:
                break

            # Extract segment
            segment = prices[start_idx:end_idx]

            # Generate expected sine
            t = np.arange(period)
            expected = amplitude * np.sin(2 * np.pi * t / period + phase)

            # Calculate correlation
            correlation = np.corrcoef(segment, expected)[0, 1]

            fsm_details.append({
                'cycle_number': i + 1,
                'start_bar': start_idx,
                'end_bar': end_idx,
                'correlation': correlation,
                'active': correlation > min_correlation
            })

            # Count consecutive active cycles
            if correlation > min_correlation:
                fsm_count += 1
            else:
                break  # Stop at first inactive

        cycle['fsm'] = fsm_count
        cycle['fsm_details'] = fsm_details

    return cycles
```

**Example**:
```
50-bar cycle, checking last 10 cycles:

Cycle 1 (most recent): correlation 0.75 ✓ Active
Cycle 2: correlation 0.68 ✓ Active
Cycle 3: correlation 0.72 ✓ Active
Cycle 4: correlation 0.45 ✗ Inactive → STOP

FSM = 3 (3 consecutive active cycles)
```

---

## Dashboard Integration

### UI Components Added

**Location**: `src/ui/dashboard.py` lines 586-662

**Structure**:

```python
# Q-Spectrum section (collapsed by default)
st.markdown("**Q-Spectrum Validation** (Advanced)")

enable_qspectrum = st.checkbox("Enable Q-Spectrum (WFA)", value=False)

if enable_qspectrum:
    # Training split slider
    wfa_training_pct = st.slider("Training Split %", 50, 80, 70)

    # Error threshold slider
    wfa_error_threshold = st.slider("Max Forecast Error %", 10, 50, 25)

    # Harmonic validation toggle
    enable_harmonic_validation = st.checkbox("Harmonic Validation", True)

    # FSM toggle
    enable_fsm = st.checkbox("Calculate FSM", True)

    # Advanced harmonic parameters (if enabled)
    if enable_harmonic_validation:
        harmonic_tolerance = st.slider("Harmonic Tolerance %", 5, 30, 15) / 100
        harmonic_min_count = st.selectbox("Min Harmonics Required", [0, 1, 2], 1)
```

### Detection Logic

**Location**: `src/ui/dashboard.py` lines 719-755

```python
if enable_qspectrum:
    # Q-SPECTRUM PATH
    from src.analysis.qspectrum import QSpectrumAnalyzer

    qanalyzer = QSpectrumAnalyzer(detector)
    cycles, qspectrum_diagnostics = qanalyzer.analyze(
        close_prices,
        training_pct=wfa_training_pct,
        enable_wfa=True,
        enable_harmonic=enable_harmonic_validation,
        enable_fsm=enable_fsm,
        wfa_error_threshold=wfa_error_threshold,
        harmonic_tolerance=harmonic_tolerance,
        harmonic_min_count=harmonic_min_count
    )

    # Create compatible diagnostics
    diagnostics = {
        'method': 'Q-Spectrum (Walk Forward Analysis)',
        'training_bars': qspectrum_diagnostics['training_bars'],
        'validation_bars': qspectrum_diagnostics['validation_bars'],
        'raw_cycles_detected': qspectrum_diagnostics['cycles_detected'],
        'wfa_validated': qspectrum_diagnostics['wfa_validated'],
        'harmonic_validated': qspectrum_diagnostics['harmonic_validated'],
        'genuine_cycles_count': qspectrum_diagnostics['final_cycles'],
        'filtered_count': ...
    }
else:
    # ENHANCED DETECTOR PATH (unchanged)
    cycles, diagnostics = detector.detect_cycles(close_prices, ...)
    diagnostics['method'] = 'Enhanced Detector (Classical Spectrum)'
```

### Table Display

**Location**: `src/visualization/table_component.py`

**Modified Functions**:

```python
def render_enhanced_cycle_table(cycles, bartels_threshold,
                               editable, qspectrum_mode):
    # Add Q-Spectrum columns if enabled
    if qspectrum_mode:
        display_cols = ['rank', 'length', 'amplitude', 'strength',
                       'wfa_score', 'harmonics_count', 'fsm',
                       'bartels', 'status', 'phase']
    else:
        display_cols = ['rank', 'length', 'amplitude', 'strength',
                       'bartels', 'status', 'phase']
    ...

def create_enhanced_dataframe_config(editable, qspectrum_mode):
    # Add Q-Spectrum column configs if enabled
    if qspectrum_mode:
        config.update({
            "WFA Score": st.column_config.ProgressColumn(...),
            "Harmonics": st.column_config.NumberColumn(...),
            "FSM": st.column_config.NumberColumn(...)
        })
    ...
```

---

## Testing

### Unit Tests

**Location**: `tests/test_qspectrum.py`

**Test Coverage**:

```python
class TestQSpectrumAnalyzer:
    # Initialization
    test_initialization()

    # WFA tests
    test_analyze_with_wfa_enabled()
    test_analyze_without_wfa()
    test_walk_forward_validate()
    test_wfa_filters_poor_forecasters()

    # Harmonic tests
    test_harmonic_validation()

    # FSM tests
    test_fsm_calculation()

    # Integration tests
    test_full_qspectrum_pipeline()
    test_different_training_splits()

class TestCompareMethods:
    # Comparison function tests
    test_compare_methods()
    test_qspectrum_filters_more_than_enhanced()

class TestEdgeCases:
    # Edge cases
    test_short_data()
    test_no_cycles_detected()
    test_extreme_training_splits()
```

**Run Tests**:

```bash
# Run all Q-Spectrum tests
pytest tests/test_qspectrum.py -v

# Run specific test class
pytest tests/test_qspectrum.py::TestQSpectrumAnalyzer -v

# Run with coverage
pytest tests/test_qspectrum.py --cov=src.analysis.qspectrum
```

---

## Performance Considerations

### Computational Complexity

**Enhanced Detector**:
```
O(N × M)
where N = data length (1150 bars)
      M = period range (max_period - min_period)
```

**Q-Spectrum**:
```
O(N_train × M + C × N_valid + C × H + C × F)
where N_train = training data length (805 bars)
      N_valid = validation data length (345 bars)
      M = period range
      C = number of cycles detected
      H = harmonic validation complexity
      F = FSM lookback (up to 10 cycles)
```

**Runtime Impact**:
- Enhanced Detector: ~0.5-2 seconds
- Q-Spectrum: ~1-4 seconds (2-3x slower)

**Why slower**:
1. WFA requires forecasting for each cycle
2. Harmonic validation checks all cycle pairs
3. FSM calculates correlation for up to 10 cycles per cycle

**Optimization opportunities** (not implemented):
- Parallel WFA validation
- Cache harmonic lookups
- Vectorize FSM calculations

---

## Cycle Data Structure

### Enhanced Detector Output:

```python
{
    'length': 50,
    'amplitude': 12.5,
    'phase': 1.57,
    'strength': 0.25,
    'bartels': 65.2,
    'status': 'genuine',
    # ... other fields
}
```

### Q-Spectrum Output (Additional Fields):

```python
{
    'length': 50,
    'amplitude': 12.5,
    'phase': 1.57,
    'strength': 0.25,
    'bartels': 65.2,
    'status': 'genuine',

    # WFA fields
    'wfa_validated': True,
    'wfa_error': 18.5,
    'wfa_correlation': 0.78,
    'wfa_score': 81.5,

    # Harmonic fields
    'harmonics': [
        {'multiplier': 2, 'expected': 100, 'actual': 98, 'amplitude': 6.2},
        {'multiplier': 3, 'expected': 150, 'actual': 155, 'amplitude': 4.1}
    ],
    'harmonics_count': 2,
    'harmonic_validated': True,

    # FSM fields
    'fsm': 4,
    'fsm_details': [
        {'cycle_number': 1, 'start_bar': 1100, 'end_bar': 1150,
         'correlation': 0.75, 'active': True},
        {'cycle_number': 2, 'start_bar': 1050, 'end_bar': 1100,
         'correlation': 0.68, 'active': True},
        # ...
    ]
}
```

---

## API Reference

### QSpectrumAnalyzer

```python
class QSpectrumAnalyzer:
    def __init__(self, base_detector: EnhancedCycleDetector)

    def analyze(
        self,
        prices: np.ndarray,
        training_pct: float = 70.0,
        enable_wfa: bool = True,
        enable_harmonic: bool = True,
        enable_fsm: bool = True,
        wfa_error_threshold: float = 25.0,
        harmonic_tolerance: float = 0.15,
        harmonic_min_count: int = 1,
        fsm_min_correlation: float = 0.5
    ) -> Tuple[List[Dict], Dict]
```

**Parameters**:
- `prices`: Full price array
- `training_pct`: Training data percentage (50-80)
- `enable_wfa`: Enable Walk Forward Analysis
- `enable_harmonic`: Enable harmonic validation
- `enable_fsm`: Enable FSM calculation
- `wfa_error_threshold`: Max forecast error % (10-50)
- `harmonic_tolerance`: Period matching tolerance (0.05-0.30)
- `harmonic_min_count`: Min harmonics required (0-2)
- `fsm_min_correlation`: Min correlation for active cycle (0.3-0.7)

**Returns**:
- `cycles`: List of validated cycle dictionaries
- `diagnostics`: Dictionary with analysis statistics

### Helper Functions

```python
def compare_methods(
    prices: np.ndarray,
    detector: EnhancedCycleDetector,
    training_pct: float = 70.0
) -> Dict
```

**Purpose**: Compare Enhanced Detector vs Q-Spectrum side-by-side

**Returns**:
```python
{
    'enhanced': {
        'method': 'Enhanced Detector (Classical Spectrum)',
        'data_used': 1150,
        'cycles_detected': 15,
        'final_cycles': 8,
        'cycles': [...]
    },
    'qspectrum': {
        'method': 'Q-Spectrum (Walk Forward Analysis)',
        'training_bars': 805,
        'validation_bars': 345,
        'cycles_detected': 15,
        'wfa_validated': 10,
        'harmonic_validated': 5,
        'final_cycles': 5,
        'cycles': [...]
    },
    'summary': {
        'enhanced_final': 8,
        'qspectrum_final': 5,
        'difference': 3,
        'filtering_rate': 37.5
    }
}
```

---

## Configuration Recommendations

### Conservative (High Quality, Few Cycles):

```python
qanalyzer.analyze(
    prices,
    training_pct=60,          # More validation data
    wfa_error_threshold=15,    # Strict forecast requirement
    enable_harmonic=True,
    harmonic_tolerance=0.10,   # Tight harmonic matching
    harmonic_min_count=2,      # Require 2+ harmonics
    fsm_min_correlation=0.6    # High FSM threshold
)
```

### Balanced (Default):

```python
qanalyzer.analyze(
    prices,
    training_pct=70,
    wfa_error_threshold=25,
    enable_harmonic=True,
    harmonic_tolerance=0.15,
    harmonic_min_count=1,
    fsm_min_correlation=0.5
)
```

### Permissive (More Cycles, Lower Quality):

```python
qanalyzer.analyze(
    prices,
    training_pct=80,          # More training data
    wfa_error_threshold=40,    # Lenient forecast requirement
    enable_harmonic=False,     # Skip harmonic validation
    fsm_min_correlation=0.4    # Low FSM threshold
)
```

---

## Future Enhancements

### Potential Improvements:

1. **Adaptive Training Split**
   - Automatically determine optimal split based on data
   - Use cross-validation

2. **Rolling Walk Forward**
   - Multiple train/test splits
   - More robust validation

3. **Weighted Harmonic Scoring**
   - Weight by harmonic amplitude
   - Prefer 2x over 4x harmonics

4. **FSM Decay Function**
   - Weight recent cycles more
   - Exponential decay for older cycles

5. **Performance Optimization**
   - Parallel WFA validation
   - Cython/Numba acceleration
   - GPU support for large datasets

6. **Machine Learning Integration**
   - Learn optimal thresholds from data
   - Predict cycle reliability

---

## Debugging

### Enable Verbose Logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Add to qspectrum.py:
logger = logging.getLogger(__name__)
logger.debug(f"WFA: Cycle {period} bars, error {error:.2f}%, score {score:.1f}")
```

### Inspect Intermediate Results:

```python
# After analyze():
print(f"Cycles detected: {diagnostics['cycles_detected']}")
print(f"WFA validated: {diagnostics['wfa_validated']}")
print(f"Harmonic validated: {diagnostics['harmonic_validated']}")

# Check individual cycles:
for cycle in cycles:
    print(f"Cycle {cycle['length']}: WFA={cycle['wfa_score']:.1f}, "
          f"Harmonics={cycle['harmonics_count']}, FSM={cycle['fsm']}")
```

### Compare with Enhanced Detector:

```python
from src.analysis.qspectrum import compare_methods

comparison = compare_methods(prices, detector, training_pct=70)

print("Enhanced:", comparison['enhanced']['final_cycles'])
print("Q-Spectrum:", comparison['qspectrum']['final_cycles'])
print("Difference:", comparison['summary']['difference'])
```

---

## Summary

**Q-Spectrum Implementation**:
- ✅ Non-breaking addition to existing code
- ✅ Fully tested with pytest
- ✅ Integrated into dashboard UI
- ✅ Comprehensive documentation

**Key Features**:
- Walk Forward Analysis (out-of-sample validation)
- Harmonic Validation (overtone confirmation)
- FSM Calculation (cycle life expectancy)
- Flexible parameter configuration

**Usage**:
- Optional feature (default OFF)
- User toggles in dashboard
- Both methods available
- Results clearly differentiated

**Performance**:
- 2-3x slower than Enhanced Detector
- Acceptable for interactive use
- Optimization opportunities available
