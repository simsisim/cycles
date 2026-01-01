"""
Calculate data requirements for Q-Spectrum Walk Forward Analysis.

For long cycles, you need enough data in BOTH training and validation periods.
"""

def calculate_requirements(max_cycle_length, training_pct=70):
    """
    Calculate minimum data requirements for Q-Spectrum.

    Args:
        max_cycle_length: Maximum cycle length you want to detect (in bars/days)
        training_pct: Training percentage (default 70%)
    """
    print("=" * 80)
    print(f"Q-SPECTRUM DATA REQUIREMENTS FOR {max_cycle_length}-BAR CYCLES")
    print("=" * 80)
    print()

    # For reliable detection, need 2-3 complete cycles
    min_training_bars = max_cycle_length * 2.5

    # For validation, need at least 1-2 complete cycles
    min_validation_bars = max_cycle_length * 1.5

    # Calculate total needed
    validation_pct = 100 - training_pct

    # From: training_bars = total * (training_pct / 100)
    #       validation_bars = total * (validation_pct / 100)
    # We need: training_bars >= min_training_bars
    #          validation_bars >= min_validation_bars

    min_total_from_training = min_training_bars / (training_pct / 100)
    min_total_from_validation = min_validation_bars / (validation_pct / 100)

    min_total_bars = max(min_total_from_training, min_total_from_validation)

    actual_training = int(min_total_bars * training_pct / 100)
    actual_validation = int(min_total_bars * validation_pct / 100)

    print(f"Training/Validation Split: {training_pct}/{validation_pct}")
    print()
    print("MINIMUM REQUIREMENTS:")
    print(f"  Training data: {min_training_bars:.0f} bars ({min_training_bars/max_cycle_length:.1f} cycles)")
    print(f"  Validation data: {min_validation_bars:.0f} bars ({min_validation_bars/max_cycle_length:.1f} cycles)")
    print()
    print("RECOMMENDED TOTAL DATA:")
    print(f"  Total: {min_total_bars:.0f} bars minimum")
    print(f"  → Training: {actual_training} bars ({actual_training/max_cycle_length:.1f} cycles)")
    print(f"  → Validation: {actual_validation} bars ({actual_validation/max_cycle_length:.1f} cycles)")
    print()

    # Convert to years (assuming daily data)
    years = min_total_bars / 365
    print(f"For DAILY data: ~{years:.1f} years")
    print()

    return min_total_bars, actual_training, actual_validation


def analyze_current_data(total_bars, max_cycle_length, training_pct=70):
    """
    Analyze if your current data is sufficient.
    """
    print("=" * 80)
    print(f"YOUR CURRENT DATA ANALYSIS")
    print("=" * 80)
    print()

    training_bars = int(total_bars * training_pct / 100)
    validation_bars = total_bars - training_bars

    training_cycles = training_bars / max_cycle_length
    validation_cycles = validation_bars / max_cycle_length

    print(f"Total data: {total_bars} bars")
    print(f"Max cycle length: {max_cycle_length} bars")
    print(f"Training split: {training_pct}%")
    print()
    print("CURRENT SPLIT:")
    print(f"  Training: {training_bars} bars ({training_cycles:.1f} cycles)")
    print(f"  Validation: {validation_bars} bars ({validation_cycles:.1f} cycles)")
    print()

    # Check if sufficient
    training_ok = training_cycles >= 2.5
    validation_ok = validation_cycles >= 1.5

    print("ASSESSMENT:")
    if training_ok:
        print(f"  ✅ Training: SUFFICIENT ({training_cycles:.1f} ≥ 2.5 cycles)")
    else:
        print(f"  ❌ Training: INSUFFICIENT ({training_cycles:.1f} < 2.5 cycles)")
        needed_training = max_cycle_length * 2.5
        print(f"     Need: {needed_training:.0f} bars for training")

    if validation_ok:
        print(f"  ✅ Validation: SUFFICIENT ({validation_cycles:.1f} ≥ 1.5 cycles)")
    else:
        print(f"  ❌ Validation: INSUFFICIENT ({validation_cycles:.1f} < 1.5 cycles)")
        needed_validation = max_cycle_length * 1.5
        print(f"     Need: {needed_validation:.0f} bars for validation")

    print()

    if training_ok and validation_ok:
        print("✅ YOUR DATA IS SUFFICIENT for Q-Spectrum validation!")
    else:
        print("❌ YOUR DATA IS INSUFFICIENT for Q-Spectrum validation of long cycles!")
        print()
        print("SOLUTIONS:")

        if not validation_ok:
            # Calculate better split
            min_validation = max_cycle_length * 1.5
            required_validation_pct = (min_validation / total_bars) * 100
            suggested_training_pct = 100 - required_validation_pct

            if suggested_training_pct >= 50:
                print(f"  1. Adjust split to {suggested_training_pct:.0f}/{required_validation_pct:.0f}")
                new_training = int(total_bars * suggested_training_pct / 100)
                new_validation = total_bars - new_training
                print(f"     → Training: {new_training} bars ({new_training/max_cycle_length:.1f} cycles)")
                print(f"     → Validation: {new_validation} bars ({new_validation/max_cycle_length:.1f} cycles)")

            # Calculate how much more data needed
            min_total_needed = max_cycle_length * (2.5 + 1.5)
            if total_bars < min_total_needed:
                additional_needed = int(min_total_needed - total_bars)
                print(f"  2. Get {additional_needed} more bars of data (total {min_total_needed:.0f} bars)")

            # Suggest reducing max cycle
            max_detectable = int(validation_bars / 2)
            if max_detectable < max_cycle_length:
                print(f"  3. Reduce max_cycle_length to {max_detectable} bars (what validation can handle)")

    print()
    return training_ok and validation_ok


# ============================================================================
# EXAMPLE SCENARIOS
# ============================================================================

print("\n" + "=" * 80)
print("SCENARIO 1: 352-DAY CYCLES WITH 70/30 SPLIT")
print("=" * 80)
print()

calculate_requirements(max_cycle_length=352, training_pct=70)

print("\n" + "=" * 80)
print("SCENARIO 2: YOUR CURRENT DATA (1150 bars, 352-day cycles)")
print("=" * 80)
print()

analyze_current_data(total_bars=1150, max_cycle_length=352, training_pct=70)

print("\n" + "=" * 80)
print("SCENARIO 3: BETTER SPLIT (1150 bars, 50/50)")
print("=" * 80)
print()

analyze_current_data(total_bars=1150, max_cycle_length=352, training_pct=50)

print("\n" + "=" * 80)
print("SCENARIO 4: MORE DATA (1750 bars, 70/30)")
print("=" * 80)
print()

analyze_current_data(total_bars=1750, max_cycle_length=352, training_pct=70)

print("\n" + "=" * 80)
print("RECOMMENDATIONS")
print("=" * 80)
print()
print("For detecting and validating 352-day cycles:")
print()
print("OPTION A: Get more data (BEST)")
print("  - Extend date range to get ~1750-2000 bars")
print("  - Use 70/30 split")
print("  - Both training and validation will have enough cycles")
print()
print("OPTION B: Adjust split (QUICK FIX)")
print("  - Keep current 1150 bars")
print("  - Change split from 70/30 to 50/50")
print("  - In dashboard: Training Split % slider → 50")
print()
print("OPTION C: Reduce max cycle length (COMPROMISE)")
print("  - Keep 70/30 split")
print("  - Only validate cycles up to ~170 bars")
print("  - In dashboard: Set max_cycle_length = 170")
print("  - Note: Won't be able to validate 352-day cycles with Q-Spectrum")
print()
print("=" * 80)
