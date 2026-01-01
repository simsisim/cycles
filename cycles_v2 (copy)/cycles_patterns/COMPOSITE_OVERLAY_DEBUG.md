# Composite Overlay Debug Guide

## Current Status
- ✅ Toggle button appears below cycles table
- ✅ Toggle can be turned on/off
- ❌ Cycles don't appear on charts (need to debug)

## Debug Output Added

When you run the dashboard, you should see debug messages in the **sidebar**:

### Expected Debug Flow:

1. **When you select cycles in the table:**
   - "⚙️ Extracting X cycles..."
   - "✅ Extracted X cycles successfully"

2. **When charts render:**
   - "🔍 Debug: X cycles selected for overlay"
   - "📊 Showing X individual cycles" (or "Composite created from X cycles")
   - "📈 Passing X overlays to price chart"
   - Details about each overlay (length and component size)

### What to Check:

1. **Select 2-3 cycles** using the checkboxes in the table
2. **Look at the sidebar** for debug messages
3. **Take note of:**
   - Are cycles being extracted? (Should see "⚙️ Extracting...")
   - Are they stored in session state? (Should see "🔍 Debug: X cycles selected")
   - Are they being passed to charts? (Should see "📈 Passing X overlays")
   - Do the component sizes match the data length?

4. **Check the charts:**
   - Do you see any overlay lines on the price chart?
   - Do you see any overlay lines on the detrended chart?

5. **Try toggling composite:**
   - Does the debug message change from "individual" to "composite"?
   - Does the overlay count change from X to 1?

## Potential Issues to Look For:

### Issue 1: Cycles not being extracted
**Symptoms:** No "⚙️ Extracting" message appears
**Cause:** Detector not initialized or price data missing
**Fix:** Check that analysis completed successfully

### Issue 2: Component size mismatch
**Symptoms:** Component size doesn't match data length
**Cause:** Data alignment issue between filtered and full dataset
**Fix:** We handle this with padding, but check the sizes

### Issue 3: Overlays not passed to chart
**Symptoms:** No "📈 Passing X overlays" message
**Cause:** Session state not updating correctly
**Fix:** Check that rerun is happening after selection

### Issue 4: Chart not rendering overlays
**Symptoms:** Debug shows overlays passed, but nothing appears on chart
**Cause:** Issue in price_chart.py visualization code
**Fix:** Check that cycle_overlays parameter is handled correctly

## How Composite Works:

```python
# Individual mode (composite OFF):
use_overlays = [
    {'length': 50, 'component': array([...]), 'amplitude': 10.5},
    {'length': 100, 'component': array([...]), 'amplitude': 8.2},
    {'length': 200, 'component': array([...]), 'amplitude': 5.3}
]

# Composite mode (composite ON):
use_overlays = [
    {
        'length': 'Composite (3 cycles)',
        'component': sum of all 3 components,
        'amplitude': 24.0,  # sum of amplitudes
        'is_composite': True
    }
]
```

## Next Steps:

1. Run the dashboard
2. Select cycles
3. Copy all debug messages from sidebar
4. Share them for further diagnosis
5. Take screenshot of charts (with/without overlays)

## Known Working State (Before Composite):

The cycle overlay feature was working correctly before adding composite functionality. This means:
- Cycle extraction works ✓
- Session state storage works ✓
- Chart rendering works ✓

The issue is likely related to:
- New composite logic interfering somehow
- Rerun timing issues
- Data structure changes
