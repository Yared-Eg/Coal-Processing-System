# MRP Workflow Documentation
## Coal Operations Community — Manufacturing Resource Planning

> **Last Updated:** 2026-02-20
> **Module:** `coal_operations_community`
> **File References:** `models/mrp_production.py` · `models/coal_finished_receipt.py` · `models/stock_picking.py`

---

## 📋 TABLE OF CONTENTS

1. [Workflow Overview (End-to-End)](#1-workflow-overview)
2. [Stage-by-Stage Breakdown](#2-stage-by-stage-breakdown)
3. [Triggers & What They Do](#3-triggers--what-they-do)
4. [Validations That Block Progress (Hard Stops)](#4-validations-that-block-progress-hard-stops)
5. [What We Expect From the MRP](#5-what-we-expect-from-the-mrp)
6. [Finished Goods Receipt (FGR) — Weighbridge Flow](#6-finished-goods-receipt-fgr--weighbridge-flow)
7. [Stock Location Routing](#7-stock-location-routing)
8. [Mass Balance Logic](#8-mass-balance-logic)
9. [Quality Control Gates](#9-quality-control-gates)
10. [Field Reference](#10-field-reference)

---

## 1. Workflow Overview

```
╔══════════════════════════════════════════════════════════╗
║              MRP PRODUCTION WORKFLOW                     ║
╚══════════════════════════════════════════════════════════╝

[1] DRAFT — User Creates MO
       │  Select product, BoM, Raw Coal Lot, Planned Qty
       ▼
[2] CONFIRM (action_confirm)
       │  ✅ Validates Lot QC Status
       │  ✅ Validates Stock Availability
       │  ✅ Auto-Generates Finished Lots
       │  ✅ Auto-Creates Coal Samples for Lab
       │  ✅ Routes all output moves to FG Quarantine
       ▼
[3] IN PROGRESS — Production Runs
       │  Record Start Time
       │  Production is physically running
       ▼
[4] QUALITY CONTROL — Lab Analysis
       │  Samples sent to Lab
       │  Lab Technician enters results
       │  QA Manager APPROVES Lab Analysis
       │  → x_qc_state_coarse = 'passed'
       │  → x_qc_state_fine   = 'passed'
       ▼
[5] MARK AS DONE (button_mark_done)
       │  ✅ QC Gate: Coarse & Fine must be 'passed'
       │  ✅ Syncs stock moves to MO declared quantities
       │  ✅ Posts inventory (MO state = 'done')
       │  ✅ Updates traceability on all Finished Lots
       ▼
[6] WEIGHBRIDGE DATA ENTERED (coal.weighbridge)
       │  Confirmed (linked to MO)
       │  Auto-populates lines from MO finished moves
       │
[7] WEIGHBRIDGE RECORDED (action_confirm)
       │  Per product line:
       │    → Gross Weight (MT)
       │    → Tare Weight (MT)
       │    → Net Weight = Gross − Tare  (auto-computed)
       │  ✅ Syncs weights to MO: x_output_coarse_qty / x_output_fine_qty
       │  ✅ Sets x_weighbridge_validated = True on MO
       │
[8] PRODUCTION FINALIZED (action_finalize_production)
       │  ✅ AUTOMATICALLY triggered after Weighbridge confirmation
       │  ✅ Calls button_mark_done() on MO
       │  ✅ Posts inventory (MO state = 'done')
       │  ✅ Updates traceability on all Finished Lots
       │
[9] STOCK IS LIVE IN CLEAN COAL LOCATIONS ✅
```

---

## 2. Stage-by-Stage Breakdown

### STAGE 1 — Draft (New MO Created)

**User Actions Required:**

| Field | What to Enter |
|---|---|
| `product_id` | Clean Coal Product (e.g., Grade A Coarse) |
| `bom_id` | Bill of Materials (auto-suggested) |
| `product_qty` | Planned quantity in MT |
| `x_raw_coal_lot_id` | QC-Approved Raw Coal Lot |
| `x_production_trigger` | `standard_wash` / `reprocess` / `urgent` |

**System Auto-Actions on Product Selection:**

| Trigger | Effect |
|---|---|
| `product_id` changed | `_compute_coal_grade` → detects Grade A or B |
| `product_id` changed | `_onchange_product_id_locations` → sets source & destination locations |
| `product_qty` changed | `_onchange_production_quantities` → syncs by-product planned quantities |
| `x_raw_coal_lot_id` changed | `_onchange_raw_coal_lot` → warns if lot not approved or stock low |

---

### STAGE 2 — Confirmed (`action_confirm`)

**Trigger:** User clicks **"Confirm"** button.

**Validation Sequence (in order):**

```
Step 1: BoM Work Centers
   → Auto-fix: assigns 'Coal Washing Plant' work center if any operation is missing one.

Step 2: Destination Location
   → Auto-set: MO destination = correct FG Quarantine sub-location for the product.

Step 3A: Reprocessing trigger?
   → HARD STOP if x_reject_lot_id is not set.
   → Switches raw material moves to use REJECT-WIP from Primary Reject Stock.

Step 3B: Standard production?
   → HARD STOP if x_raw_coal_lot_id is not set.
   → HARD STOP if lot.quality_state ∉ ['passed', 'override'].
   → HARD STOP if available stock on lot < required quantity.
```

**After Confirm (Post-Processing):**

| Step | Action | Location |
|---|---|---|
| 1 | Patch all finished move destinations via SQL (prevents duplicates) | `stock_move` table |
| 2 | Assign Raw Coal Lot to the RAW-COAL move line | `stock.move.line` |
| 3 | Auto-generate Finished Lots for Coarse, Fine, and Reject | `stock.lot` |
| 4 | Auto-create Coal Samples for all Coarse and Fine products | `coal.sample` |

---

### STAGE 3 — In Progress (Production Running)

- User clicks **"Start Production"** → `x_actual_start` is recorded.
- Production physically runs. No system action is required until QC.
- System computes:
  - `x_planned_duration` from BoM operations + Work Center capacity
  - `x_actual_duration` from start → end timestamps
  - `x_time_efficiency` (Planned / Actual × 100)

---

### STAGE 4 — Quality Control (Lab Analysis)

> **This stage is the gate keeper before Mark as Done.**

**Flow:**
1. Samples auto-created at Confirmation appear in the Lab queue.
2. Lab Technician opens `coal.sample` → sends to `coal.lab.analysis`.
3. Lab enters results: `GCV`, `Ash %`, `Moisture %`, `VM`, `Sulphur`.
4. **QA Manager** clicks **Approve** on the Lab Analysis.
5. Upon approval, the lot's `quality_state` is set to `passed`.
6. The MO fields update:
   - `x_qc_state_coarse = 'passed'`
   - `x_qc_state_fine = 'passed'`

**QA Manager Override (bypass path):**
- Click **"Override QC"** on the MO → sets `x_qc_state = 'override'`.
- This bypasses the individual Coarse/Fine checks in `button_mark_done`.

---

### STAGE 5 — Mark as Done (`button_mark_done`)

**Trigger:** User clicks **"Mark as Done"** on the MO.

**Validation Sequence:**

```
QC Gate:
  IF x_qc_state ≠ 'override':
    HARD STOP if x_output_coarse_qty > 0 AND x_qc_state_coarse ≠ 'passed'
    HARD STOP if x_output_fine_qty   > 0 AND x_qc_state_fine   ≠ 'passed'
```

**Processing Sequence:**

| Step | Action |
|---|---|
| 1 | Sync declared output quantities → stock moves (calls `action_sync_outputs`) |
| 2 | Sync raw material consumption → all raw move lines |
| 3 | Final mass balance → recalculates `x_output_reject_qty` |
| 4 | Calls standard Odoo `button_mark_done()` → posts inventory, MO = `done` |
| 5 | Updates traceability on all Finished Lots (`_update_finished_lot_traceability`) |
| 6 | Creates final verification samples if needed (`_auto_create_production_sample`) |

---

### STAGE 6 — Weighbridge Finalization (`coal.weighbridge`)

> **The Weighbridge is the final step: Quality FIRST → Weighbridge SECOND → MO Finalization AUTOMATIC**

**Flow:**
1. User creates a `coal.weighbridge` record and links it to the MO.
2. `action_auto_fill_products` populates lines from MO finished moves.
3. Weighbridge operator enters **Gross** and **Tare** weights per line.
4. User clicks **"Confirm"** on the Weighbridge.

**System Actions on Confirm:**
*   Ensures all lines have `net_weight > 0`.
*   Updates MO actual quantities (`x_output_coarse_qty`, `x_output_fine_qty`).
*   Checks if both Coarse and Fine are weighed (if applicable).
*   Sets **`x_weighbridge_validated = True`** on the MO.
*   **AUTOMATICALLY** triggers `action_finalize_production` on the MO.

### STAGE 7 — MO Finalized (`button_mark_done`)

**Trigger:** Automatically called when Weighbridge is confirmed.

**Actions:**
*   Syncs raw material consumption based on actual output.
*   Recalculates Reject quantity via mass balance.
*   Posts Odoo inventory (moves stock from Quarantine to Final Stock).
*   Updates traceability chain items.
*   Moves MO state to **'Done'**.

---

## 3. Triggers & What They Do

| Trigger | Method | When It Fires | Effect |
|---|---|---|---|
| Product selected | `_onchange_product_id_coal` | onchange `product_id` | Auto-detects Coal Grade (A/B) |
| Coal Grade changed | `_onchange_coal_grade` | onchange `x_coal_grade` | Updates BoM selection, sets reprocess flags |
| Raw Coal Lot selected | `_onchange_raw_coal_lot` | onchange `x_raw_coal_lot_id` | Sets consumed qty, warns if lot unapproved or stock low |
| Product changed | `_onchange_product_id_locations` | onchange `product_id` | Auto-sets source & destination locations |
| Quantity changed | `_onchange_production_quantities` | onchange qty fields | Syncs by-product planned quantities |
| **"Confirm"** clicked | `action_confirm` | Button | Full validation + lot assignment + sample creation |
| **"Start"** clicked | `action_start_production` | Button | Records `x_actual_start` |
| **"End"** clicked | `action_end_production` | Button | Records `x_actual_end`, computes efficiency |
| **"Mark as Done"** clicked | `button_mark_done` | Button | QC gate + stock sync + Odoo close |
| Lab Analysis approved | (in `coal_lab_analysis.py`) | QA Manager action | Sets `x_qc_state_coarse/fine = 'passed'` on MO |
| **FGR MO selected** | `_onchange_production_id` | onchange on FGR | Populates receipt lines from MO moves |
| **FGR Confirmed** | `action_confirm` | Button on FGR | Ensures lots exist, state → confirmed |
| **FGR Weighbridge Validated** | `action_validate_weighbridge` | Button on FGR | Validates weights, auto-triggers stock release |
| **FGR Release to Stock** | `action_release_to_stock` | Auto or Button | Creates internal picking → moves Quarantine → Final |
| Internal picking validated | `button_validate` → `_prepare_fgr_for_validation` | Odoo validation | QC gate + sets quantities from net_weight + syncs MO |

---

## 4. Validations That Block Progress (Hard Stops)

### At MO Confirmation (`action_confirm`)

```
🚫 STOP: Reprocess trigger AND no Reject Lot selected
🚫 STOP: Standard production AND no Raw Coal Lot selected
🚫 STOP: Raw Coal Lot quality_state ≠ 'passed' or 'override'
🚫 STOP: Available stock on Lot < Required production quantity
```

### At MO Mark as Done (`button_mark_done`)

```
🚫 STOP: Coarse Coal QC ≠ 'passed'  (when coarse qty > 0)
🚫 STOP: Fine Coal QC ≠ 'passed'    (when fine qty > 0)
      ↳ BYPASS: x_qc_state = 'override' skips both checks
```

### At FGR Weighbridge Validation (`action_validate_weighbridge`)

```
🚫 STOP: Any receipt line has gross_weight ≤ 0
    (FGR qc_state must also be 'passed'/'override' for auto-release)
```

### At FGR Release to Stock (`action_release_to_stock`)

```
🚫 STOP: weighbridge_validated = False
🚫 STOP: FGR qc_state ∉ ('passed', 'override')
🚫 STOP: Any line missing quarantine or final location
```

### At Stock Picking Validate (Production Release) (`button_validate`)

```
🚫 STOP: net_weight ≤ 0  (weighbridge not entered)
🚫 STOP: lot.quality_state ∉ ('passed', 'override')
```

### Mass Balance Guard (always active)

```
🚫 STOP: (Coarse Net + Fine Net) > Total Input Weight
         → 🚨 Mass balance error: Cannot produce more than consumed
```

### Onchange Warnings (non-blocking, shown as warnings)

```
⚠️ WARNING: Selected Lot quality_state ≠ 'passed' / 'override'
⚠️ WARNING: Lot has stock in non-WH/Stock locations (still in Quarantine)
⚠️ WARNING: Available lot qty < Planned production qty
```

---

## 5. What We Expect From the MRP

### 5.1 Inputs Expected

| Input | Field | Mandatory? | Source |
|---|---|---|---|
| Product (Coal Grade) | `product_id` | ✅ Yes | User selects |
| Bill of Materials | `bom_id` | ✅ Yes | Auto-linked or user selects |
| Planned Quantity (MT) | `product_qty` | ✅ Yes | User enters |
| Raw Coal Lot | `x_raw_coal_lot_id` | ✅ Yes (Standard) | Must be `quality_state = passed` |
| Reject Lot | `x_reject_lot_id` | ✅ Yes (Reprocess) | From Primary Reject Stock |
| Production Trigger | `x_production_trigger` | ✅ Yes | `standard_wash` / `reprocess` / `urgent` |

### 5.2 Outputs Expected

| Output | What It Is | Created By |
|---|---|---|
| **Finished Lots** | Auto-named `GRADE-A-COARSE-MO/00001-01` | MO Confirm + Sync |
| **Coal Samples** | Auto-queued for Coarse & Fine | MO Confirm |
| **Stock in FG Quarantine** | Finished goods sit here until weighed | MO Post Inventory |
| **FGR** | Weighbridge record for the batch | Created after QC pass |
| **Internal Transfer Pick** | Quarantine → Final Stock | FGR Release to Stock |
| **Mass Balance** | Reject = `Input − (Coarse + Fine)` | Auto-computed always |
| **Yield %** | `(Coarse + Fine) / Input × 100` | Auto-computed always |
| **Traceability Chain** | Raw Lot → MO → Finished Lots → Lab → FGR → Stock | All stages |

### 5.3 Documents Auto-Created

| Document | When | Purpose |
|---|---|---|
| `stock.lot` (Finished) | MO Confirm | Lot for each output product |
| `coal.sample` | MO Confirm + MO Done | Queue for Lab |
| `coal.finished.receipt` | After QC Approval | Weighbridge record |
| `stock.picking` (internal) | FGR Release to Stock | Quarantine → Final transfer |
| Chatter Messages | Every key action | Full audit trail |

---

## 6. Finished Goods Receipt (FGR) — Weighbridge Flow

> **The correct sequence is: Quality FIRST → Weighbridge SECOND → Stock Release AUTOMATIC**

```
╔══════════════════════════════════════════════════════╗
║         FINISHED GOODS RECEIPT (FGR) FLOW           ║
╚══════════════════════════════════════════════════════╝

[QC Approved on MO]
    ↓
[Create FGR]
    ↓ Select MO
    ↓ Lines auto-populated (Product | Lot | Planned Qty | Locations)
    ↓
[Confirm FGR]   → state: 'confirmed'
    ↓ Ensures lots exist on MO
    ↓
[Enter Weighbridge Data per Line]
    │  Gross Weight (MT)  ← entered from scale
    │  Tare Weight (MT)   ← entered from scale
    │  Net Weight (MT)    ← AUTO: Gross − Tare
    │
    │  Quality specs auto-show from Lab:
    │    GCV, Total Moisture, Ash %
    ↓
[Validate Weighbridge]  → state: 'weighed'
    ↓ Checks: gross_weight > 0 for each line
    ↓ Sets: weighbridge_validated = True
    ↓
    IF qc_state IN ('passed', 'override'):
    ↓ AUTO-TRIGGERS: action_release_to_stock()
    ↓
[Release to Stock]      → state: 'done'
    ↓ Per line → Creates stock.picking (internal transfer)
    ↓   FROM: FG Quarantine sub-location
    ↓   TO:   Final stock location
    ↓   QTY:  net_weight
    ↓   LOT:  line.lot_id
    ↓
    ↓ Picking auto-confirmed + validated immediately
    ↓ MO flags updated: x_coarse_weighed / x_fine_weighed
    ↓ Reject auto-migrated if both Coarse & Fine are done
    ↓
[Stock is LIVE in Clean Coal Locations] ✅
```

### FGR Key Rules

| Rule | Description |
|---|---|
| **Quality Before Weight** | FGR release blocked if `qc_state ≠ passed/override` |
| **Weight is Source of Truth** | `net_weight` on FGR line = final stock quantity |
| **Auto-Release** | When weighbridge is validated and QC is passed, release is automatic |
| **Per-Product Lines** | Each product (Coarse, Fine) gets its own line with its own Gross/Tare |
| **Lot is Mandatory** | Release blocked if lot is missing from the line |
| **Reject Auto-Release** | After both Coarse and Fine are released, reject triggers automatically |

---

## 7. Stock Location Routing

### Grade A (Standard Wash — Raw Coal Input)

```
COMPONENT SOURCE:
  WH/Stock (Raw Coal Stock)   → consumes x_raw_coal_lot_id

MO OUTPUT (after Mark as Done):
  Grade A Coarse  → FG Quarantine / Grade A Coarse
  Grade A Fine    → FG Quarantine / Grade A Fine
  Reject WIP      → FG Quarantine / Reject  (then auto-released to Primary Reject Stock)

AFTER FGR WEIGHBRIDGE:
  Grade A Coarse  → FG / Grade A Coarse  (Final saleable stock)
  Grade A Fine    → FG / Grade A Fine    (Final saleable stock)
```

### Grade B (Reprocessing — Reject Input)

```
COMPONENT SOURCE:
  Primary Reject Stock         → consumes x_reject_lot_id (REJECT-WIP)

MO OUTPUT (after Mark as Done):
  Grade B Coarse  → FG Quarantine / Grade B Coarse
  Grade B Fine    → FG Quarantine / Grade B Fine
  Dispose Stock   → Disposal Area (auto-routed, no FGR needed)

AFTER FGR WEIGHBRIDGE:
  Grade B Coarse  → FG / Grade B Coarse
  Grade B Fine    → FG / Grade B Fine
```

---

## 8. Mass Balance Logic

The system enforces a **strict mass balance at all times:**

```
FORMULA:
  INPUT  = x_input_weight  (actual raw consumed quantity)
  OUTPUT = x_output_coarse_qty + x_output_fine_qty
  REJECT = x_output_reject_qty = INPUT − OUTPUT   (always ≥ 0)
  YIELD  = OUTPUT / INPUT × 100

GUARDS:
  ✅ REJECT is always the REMAINDER — never manually entered
  ✅ YIELD is always recomputed from weighbridge actuals
  🚫 OUTPUT > INPUT → ValidationError raised immediately
```

**When does balance get updated?**

| Event | Recalculation |
|---|---|
| Weighbridge data changed on MO | `_compute_net_outputs()` |
| Power Sync executed | `_compute_net_outputs()` + `_compute_total_output()` |
| FGR stock picking validated | `mo._update_reject_quantity()` called |
| Mark as Done | `_update_reject_quantity()` called |

---

## 9. Quality Control Gates

| Gate | Where | Who Approves | Effect on MRP |
|---|---|---|---|
| **Incoming Raw Coal** | `coal.lab.analysis` on GRN Lot | QA Manager | Lot `quality_state = 'passed'` → unlocks for production |
| **Coarse Coal Output** | `coal.lab.analysis` on Finished Lot | QA Manager | `x_qc_state_coarse = 'passed'` on MO |
| **Fine Coal Output** | `coal.lab.analysis` on Finished Lot | QA Manager | `x_qc_state_fine = 'passed'` on MO |
| **FGR Quality Gate** | `coal.finished.receipt.qc_state` | QA Manager | `qc_state = 'passed'` unlocks weighbridge release |
| **Stock Release Gate** | `stock.picking._prepare_fgr_for_validation` | System check | `lot.quality_state` verified before picking validates |
| **Manager Override** | MO `action_qc_override` | QA Manager only | `x_qc_state = 'override'` bypasses all product QC checks |

---

## 10. Field Reference

### `mrp.production` — Key Custom Fields

| Field | Type | Description |
|---|---|---|
| `x_coal_grade` | Selection | `grade_a` / `grade_b` — auto-detected from product code |
| `x_production_trigger` | Selection | `standard_wash` / `reprocess` / `urgent` |
| `x_raw_coal_lot_id` | Many2one `stock.lot` | QC-approved raw coal lot to consume |
| `x_raw_coal_qty_consumed` | Float | MT to consume from raw lot |
| `x_reject_lot_id` | Many2one `stock.lot` | Reject lot (reprocessing only) |
| `x_reject_qty_consumed` | Float | MT of reject to reprocess |
| `x_input_weight` | Float (computed) | Total consumed input (MT) |
| `x_output_coarse_qty` | Float | Coarse net output (MT) |
| `x_output_fine_qty` | Float | Fine net output (MT) |
| `x_output_reject_qty` | Float (computed) | Reject = Input − (Coarse + Fine) |
| `x_total_output_weight` | Float (computed) | Coarse + Fine |
| `x_yield_percent` | Float (computed) | Plant yield % |
| `x_qc_state` | Selection | Overall QC state of production |
| `x_qc_state_coarse` | Selection | QC state for Coarse product |
| `x_qc_state_fine` | Selection | QC state for Fine product |
| `x_weighbridge_validated` | Boolean | True when MO internal weights are locked |
| `x_coarse_weighed` | Boolean | True after FGR releases Coarse to stock |
| `x_fine_weighed` | Boolean | True after FGR releases Fine to stock |
| `x_actual_start` | Datetime | When production actually started |
| `x_actual_end` | Datetime | When production actually finished |
| `x_actual_duration` | Float (computed) | Hours: End − Start |
| `x_planned_duration` | Float (computed) | Hours from BoM + Work Center capacity |
| `x_time_efficiency` | Float (computed) | Planned / Actual × 100 |
| `x_finished_lot_ids` | One2many `stock.lot` | All finished lots from this MO |

### `coal.finished.receipt` — FGR Fields

| Field | Type | Description |
|---|---|---|
| `name` | Char | Auto-sequence: `FGR/00001` |
| `state` | Selection | `draft` / `confirmed` / `weighed` / `qc_pass` / `done` / `cancel` |
| `production_id` | Many2one `mrp.production` | Linked MO |
| `weighbridge_ticket` | Char | Physical scale ticket number |
| `weighbridge_validated` | Boolean | Locked after weights confirmed |
| `total_gross` | Float (computed) | Sum of all line gross weights |
| `total_tare` | Float (computed) | Sum of all line tare weights |
| `total_net` | Float (computed) | Sum of all line net weights |
| `qc_state` | Selection | `pending` / `passed` / `failed` / `override` |
| `line_ids` | One2many | Receipt lines (one per output product) |

### `coal.finished.receipt.line` — Per-Product Weighbridge Line

| Field | Type | Description |
|---|---|---|
| `product_id` | Many2one `product.product` | Output product (Coarse / Fine) |
| `lot_id` | Many2one `stock.lot` | Finished product lot |
| `planned_qty` | Float | From MO move planned quantity |
| `gross_weight` | Float | Truck gross weight (MT) — entered manually |
| `tare_weight` | Float | Truck tare weight (MT) — entered manually |
| `net_weight` | Float (computed) | Gross − Tare |
| `quarantine_location_id` | Many2one `stock.location` | Where stock is now (FG Quarantine) |
| `final_location_id` | Many2one `stock.location` | Where stock will go (Final FG) |
| `picking_id` | Many2one `stock.picking` | The transfer created after release |
| `gcv_ar` | Float (computed) | From approved Lab Analysis on lot |
| `total_moisture` | Float (computed) | From approved Lab Analysis on lot |
| `ash_percent` | Float (computed) | From approved Lab Analysis on lot |

---

## 🚦 Quick Decision Reference

```
                  ┌─────────────────────────────────────────────┐
                  │          CAN I PROCEED?                     │
                  └─────────────────────────────────────────────┘

  CONFIRM MO?
    ✅ Raw Coal Lot selected AND quality_state = 'passed'
    ✅ Enough stock on the lot
    ✅ BoM is active

  MARK AS DONE?
    ✅ Coarse QC = 'passed'  (or x_qc_state = 'override')
    ✅ Fine QC   = 'passed'  (or x_qc_state = 'override')

  VALIDATE FGR WEIGHBRIDGE?
    ✅ All lines have Gross Weight > 0
    ✅ FGR qc_state = 'passed' or 'override'

  RELEASE TO STOCK?
    ✅ weighbridge_validated = True
    ✅ qc_state = 'passed' or 'override'
    ✅ Quarantine & Final locations set on all lines
    ✅ net_weight > 0 per line
    ✅ lot.quality_state = 'passed' or 'override' (checked at stock picking level)
```

---

*This document is generated from the live implementation:*
- `coal_operations_community/models/mrp_production.py`
- `coal_operations_community/models/coal_finished_receipt.py`
- `coal_operations_community/models/stock_picking.py`
