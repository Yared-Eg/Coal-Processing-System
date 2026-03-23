# Stock Integration Fix Plan
## Architectural Audit Results

### ROOT CAUSE: Dual-Move Duplication
When MO is already "done", its `move_finished_ids` are in state='done'.
The FGR creation in `_action_auto_release_stock()` searches for moves `not in ['done', 'cancel']`.
Since MO is already done → no match → creates a NEW move → **DUPLICATE stock movement**.

### Problems Found:

1. **MO moves go to wrong destination** (old Quarantine locations or generic Stock)
   - MO 88: moves → "Quarantine – Clean Coarse/Fine Coal" (archived!)
   - MO 93: moves → "Quarantine – Clean Coarse/Fine Coal" (archived!)
   - MO 94: moves → "Stock" (generic, not specific Clean Coal location)

2. **FGR moves are disconnected from MO**
   - FGR moves 569, 570, 581 have NO production_id → not linked to MO
   - Only move 582 was manually linked

3. **Phantom stock in archived Quarantine locations**
   - GRADE-A-COARSE: 10.00 in archived "Quarantine – Clean Coarse Coal"
   - GRADE-A-FINE: 5.78 in archived "Quarantine – Clean Fine Coal"

4. **Incoming Raw Coal still routes to Quarantine** (create/write methods)
   - `_get_common_quarantine_location()` is still called for incoming GRNs
   - But we archived Quarantine → it creates NEW ones or fails

### Fix Strategy:

**Phase 1: Code Architecture Fix**
- Remove `_get_common_quarantine_location()` for incoming
- Route incoming Raw Coal directly to "Raw Coal Stock"
- Fix `_action_auto_release_stock()` to ALWAYS link moves to MO
- Fix MO default destination to correct Clean Coal locations

**Phase 2: Data Cleanup**
- Move phantom stock from archived locations to correct active locations
- Ensure all FGR moves are linked to their MOs
- Consolidate duplicate quants

**Phase 3: Validation**
- Verify all stock balances are correct
- Test new MO → Lab → FGR → Weighbridge flow
