# Stock Integration Fix - Change Log (2026-02-13)

## Summary
Completed the architectural fix to enforce direct stock flow (Production -> Stock) and remove deprecated Quarantine logic.

## Changes

### 1. Stock Picking (`models/stock_picking.py`)
- **Incoming GRN**: Now routes directly to `Raw Coal Stock`. Removed `Quarantine` routing.
- **Finished Goods (FGR)**: Added logic to sync weighbridge quantity back to the linked MO.
- **Lot Auto-Assignment**: Added self-healing to ensure lots are assigned before validation.

### 2. Manufacturing Order (`models/mrp_production.py`)
- **Action Confirm**: 
    - Enforced **Quality Locking**: Raw Coal Lot must be `Passed` or `Override`.
    - Forced `location_src_id` to `Raw Coal Stock`.
    - Forced `location_dest_id` to `Clean Coal Stock`.
- **Logic**: Removed all references to deprecated Quarantine locations.

### 3. Lab Analysis (`models/coal_lab_analysis.py`)
- **Auto Release**: 
    - Updated to create FGR that links to **existing** MO moves.
    - Prevents duplicate stock moves.
    - Uses active `Clean Coal Stock` locations.

### 4. Gate Pass (`models/coal_gate_pass.py`)
- **Incoming Receipt**: Updated logic to route incoming trucks directly to `Raw Coal Stock` instead of searching for Quarantine.

### 5. Stock Lot (`models/stock_lot.py`)
- **Action Release**: Deprecated the "Release to Stock" button as it's no longer needed (automated by FGR).

### 5. Data Repair
- **Executed SQL**: Moved phantom stock from archived Quarantine locations to active Stock locations:
    - `GRADE-A-COARSE`: 10.00 MT moved to `Clean Coal – Grade A (Coarse)`.
    - `GRADE-A-FINE`: 5.78 MT moved to `Clean Coal – Grade A (Fine)`.
