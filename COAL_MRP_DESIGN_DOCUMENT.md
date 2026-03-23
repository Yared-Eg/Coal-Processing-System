# 🏭 Coal Production MRP — Professional Design Document

## Coal Operations Community Module (`coal_operations_community`)

> **Purpose:** Complete validation architecture, stock movement mapping, quality control gates,
> exception handling, and database model design for the Coal Washing MRP system in Odoo 19.
>
> **Source of Truth:** This document is generated from the live codebase, not from theory.

---

## 📋 TABLE OF CONTENTS

1. [Before Each Trigger — Required Validations](#1-before-each-trigger--required-validations)
2. [What Happens in Stock (Minus & Plus)](#2-what-happens-in-stock-minus--plus)
3. [Quality Control System](#3-quality-control-system)
4. [What Happens If Validation Fails (Exceptions)](#4-what-happens-if-validation-fails-exceptions)
5. [Stock Location Architecture](#5-stock-location-architecture)
6. [Database Model Design](#6-database-model-design)
7. [Full Workflow — Step by Step](#7-full-workflow--step-by-step)

---

# 1️⃣ Before Each Trigger — Required Validations

Every trigger in the system has a strict set of validations. If any fails, the action **stops immediately** — no stock moves, no state change.

---

## 🔵 A. Gate Pass Check-In (`coal.gate.pass → action_check_in`)

📌 **When:** Security guard clicks **"Check In"**

### ✅ Validate:

| # | Check | Code |
|---|---|---|
| 1 | Gate Pass exists | Implicit (button on form) |

### ✨ What Happens:

```
state → 'checked_in'
time_in → now()
Chatter: "Gate Pass Checked In"
```

### 🚫 If Not Valid:

No custom validations — trivial state change.

---

## 🔵 B. Gate Pass Approve (`coal.gate.pass → action_approve`)

📌 **When:** Operations Manager clicks **"Approve"**

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | `state == 'checked_in'` | Silently skipped |
| 2 | If inbound: `purchase_order_id` is linked | `ValidationError: "Please link a Purchase Order..."` |
| 3 | PO state ∈ `['purchase', 'done', 'sent']` | Chatter warning, skipped |

### ✨ What Happens (if valid):

```python
# For Inbound:
1. _auto_process_receipt() →
   a. Search existing draft picking linked to same PO
   b. If found → link gate_pass_id to it
   c. If not found → CREATE new stock.picking:
      - type: 'incoming'
      - source: Supplier Location (partner property)
      - destination: Raw Coal Stock (or fallback WH/Stock)
      - moves: one per PO line (remaining qty)
   d. action_confirm() + action_assign() on the picking

2. state → 'approved'
```

### 📦 Stock Effect:

```
NO stock movement yet. Only a stock.picking is CREATED and ASSIGNED (reserved).
Actual movement happens when the picking is validated (after weighbridge + QC).
```

---

## 🟢 C. GRN Weighbridge Entry (`stock.picking → write`)

📌 **When:** Stock Manager enters `first_weight` and `second_weight` on the Receipt

### ✅ Validate (in `write()`):

| # | Check | Effect |
|---|---|---|
| 1 | `first_weight` or `second_weight` changed | Triggers sync |
| 2 | Both weights > 0 | Triggers auto-validate attempt |

### ✨ What Happens:

```python
1. _sync_weighbridge_to_moves():
   → For each move: move.quantity = net_weight (or gross_weight if net=0)
   → For each move_line: line.quantity = same

2. _attempt_auto_validate_grn():
   → If incoming + both weights > 0 + samples exist & passed:
     → Calls button_validate() automatically
```

### 📦 Stock Effect:

```
NO stock movement yet — just quantities set on move lines.
Movement happens at validation (button_validate).
```

---

## 🔴 D. GRN Validation (`stock.picking → button_validate` for Incoming)

📌 **When:** System auto-validates or user clicks **"Validate"**

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | `net_weight > 0` | `UserError: "Weighbridge not entered"` |
| 2 | Lots assigned to all move lines | Auto-created if missing |
| 3 | Quantities set from weighbridge | Auto-synced |

### ✨ What Happens:

```python
1. _prepare_grn_for_validation():
   → Sets move.quantity = net_weight
   → Assigns or creates lot for each move line
   → Redirects destination → "Raw Coal (Under QC)" location

2. Standard Odoo validation → posts inventory
```

### 📦 Stock Effect:

```
MINUS: Supplier Location (Virtual)     → Qty deducted
PLUS:  Raw Coal (Under QC) (Internal)  → Qty added

Lot is created with quality_state = 'pending'
```

---

## 🟡 E. Lab Analysis Submit (`coal.lab.analysis → action_submit`)

📌 **When:** Lab Technician clicks **"Submit"**

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | `total_moisture_percent > 0` | `ValidationError: "Moisture and GCV Analysis must be complete"` |
| 2 | `gcv_ar > 0` | Same error |

### ✨ What Happens:

```
state → 'submitted'
No stock movement. Analysis is now ready for QA review.
```

---

## 🟡 F. Lab Analysis Approve (`coal.lab.analysis → action_approve`)

📌 **When:** QA Manager clicks **"Approve"**

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | `state == 'submitted'` | `UserError: "Analysis must be submitted before approval"` |
| 2 | User has group `group_coal_qa_officer` OR `group_coal_qa_manager` OR `base.group_system` | `ValidationError: "Only QA Officers, Managers, or Administrators can approve"` |

### ✨ What Happens:

```python
# 1. METADATA
state → 'approved'
approved_by, approved_date set

# 2. LOT STATUS UPDATE
lot.quality_state → 'passed' (if agreement_result='PASS' or result='PASS')
                   → 'failed' (otherwise)
lot.gcv_ar, lot.total_moisture_percent, lot.ash_percent → synced from analysis

# Granular per product type:
if COARSE product → lot.x_qc_state_coarse = 'passed'/'failed'
if FINE product   → lot.x_qc_state_fine = 'passed'/'failed'

# 3. MO STATUS SYNC (if analysis is for production)
mo.x_qc_state → 'passed'/'failed'
mo.x_qc_state_coarse / x_qc_state_fine → synced per product type

# 4. FGR PICKING AUTO-CREATION (if production analysis PASSED)
_action_create_fgr_picking() → creates stock.picking for FGR

# 5. RAW COAL STOCK RELEASE (if raw_coal analysis PASSED)
_action_auto_release_stock() → moves stock from Under QC → Raw Coal Stock
```

### 📦 Stock Effect (for Raw Coal approval):

```
MINUS: Raw Coal (Under QC)    → Qty removed
PLUS:  WH/Stock (Raw Coal Stock) → Qty added
       (Internal Transfer auto-created and validated)
```

### 📦 Stock Effect (for Production coal approval):

```
NO stock movement yet. Only an FGR stock.picking is CREATED.
Actual finished goods movement happens at FGR weighbridge validation.
```

---

## 🟡 G. Lab Analysis Override (`coal.lab.analysis → action_override`)

📌 **When:** QA Manager clicks **"Override"** (force-pass a failing analysis)

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | User has group `group_coal_qa_manager` | `ValidationError: "Manager only"` |
| 2 | `override_reason` is filled | `ValidationError: "Reason required"` |

### ✨ What Happens:

```
Same as Approve, but:
  lot.quality_state → 'override'
  is_override = True
  override_by, override_date → recorded
  Chatter: "Quality Override Applied" with reason
```

---

## 🟢 H. Confirm MO (`mrp.production → action_confirm`)

📌 **When:** Production Planner clicks **"Confirm"**

### ✅ Validate (in order):

| # | Check | Error If Fails |
|---|---|---|
| 1 | BoM operations have Work Centers | Auto-fixed: assigns 'Coal Washing Plant' |
| 2 | If `reprocess` trigger: `x_reject_lot_id` set | `UserError: "Please select a Reject Lot"` |
| 3 | If standard trigger: `x_raw_coal_lot_id` set | `UserError: "Please select a Raw Coal Lot"` |
| 4 | Raw Coal Lot `quality_state ∈ ['passed', 'override']` | `UserError: "Raw coal lot is not approved by lab"` |
| 5 | Available stock on lot ≥ required qty | `UserError: "Insufficient stock on selected lot"` |

### ✨ What Happens:

```python
# 1. Super call → standard Odoo confirm (creates stock moves)

# 2. Location Routing
→ Destination for ALL finished moves → FG Quarantine (via direct SQL UPDATE)
→ SQL bypasses Odoo routing engine to prevent duplicate stock entries

# 3. Raw Material Assignment
→ Assigns x_raw_coal_lot_id to the raw coal move line

# 4. Finished Lot Generation
→ _create_finished_product_lots()
→ Creates stock.lot for Coarse, Fine, Reject (named: GRADE-A-COARSE-MO/00001-01)
→ Each lot gets x_source_lot_id = raw coal lot (traceability chain)

# 5. Sample Auto-Creation
→ _auto_create_production_sample()
→ Creates coal.sample for each finished product (Coarse, Fine)
→ Samples queued for Lab
```

### 📦 Stock Effect:

```
NO stock movement yet. Odoo RESERVES raw materials.
  Raw Coal Stock → Reserved (soft lock, still in location)
  Finished moves → Created but 0 qty (destinations set to FG Quarantine)
```

---

## 🟢 I. Start Production (`mrp.production → action_start_production`)

📌 **When:** Production Supervisor clicks **"Start"**

### ✅ Validate:

| # | Check | Effect |
|---|---|---|
| 1 | MO is confirmed | Implicit (button only shown if confirmed) |

### ✨ What Happens:

```
x_actual_start → now()
Chatter: "Production Started"
No stock movement.
```

---

## 🟢 J. End Production (`mrp.production → action_end_production`)

📌 **When:** Production Supervisor clicks **"End"**

### ✅ Validate:

| # | Check | Effect |
|---|---|---|
| 1 | `x_actual_start` is set | Implied |

### ✨ What Happens:

```
x_actual_end → now()
x_actual_duration = (end - start) in hours
x_time_efficiency = (planned / actual) × 100
Chatter: "Production Ended"
No stock movement.
```

---

## 🔴 K. Mark as Done (`mrp.production → button_mark_done`)

📌 **When:** Production Manager clicks **"Mark as Done"**

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | If `x_qc_state ≠ 'override'` AND `x_output_coarse_qty > 0`: `x_qc_state_coarse == 'passed'` | `UserError: "Coarse Coal QC Check Required"` |
| 2 | If `x_qc_state ≠ 'override'` AND `x_output_fine_qty > 0`: `x_qc_state_fine == 'passed'` | `UserError: "Fine Coal QC Check Required"` |

### ✨ Processing Sequence:

```python
# 1. SYNC OUTPUTS → stock moves
action_sync_outputs() →
  For each finished product with declared qty:
    → Find or create stock.move with correct product, lot, location
    → Set move.product_uom_qty = declared qty
    → Set move.quantity = declared qty
    → Assign finished lot to move line

# 2. SYNC RAW MATERIAL CONSUMPTION
For each raw material move:
  → move.product_uom_qty = total consumption
  → Assign lot to move line

# 3. MASS BALANCE CHECK
_update_reject_quantity():
  → x_output_reject_qty = Input - (Coarse + Fine)
  → If (Coarse + Fine) > Input → WARNING logged

# 4. STANDARD ODOO button_mark_done()
→ Calls _post_inventory() → posts all stock moves
→ MO state → 'done'

# 5. POST-COMPLETION
→ _update_finished_lot_traceability() → links all finished lots to raw lot & MO
→ _auto_create_production_sample() → creates any missing samples
```

### 📦 Stock Effect:

```
MINUS: Raw Coal Stock (or Reject Stock for reprocess)
       → Virtual / Production                    -100 MT (consumed)

PLUS:  Virtual / Production
       → FG Quarantine / Grade A Coarse          +60 MT
       → FG Quarantine / Grade A Fine            +30 MT
       → FG Quarantine / Reject (or Disposal)    +10 MT

RESULT (Physical Inventory Changes):
  Raw Coal Stock:                  -100 MT
  FG Quarantine / Grade A Coarse:  +60 MT
  FG Quarantine / Grade A Fine:    +30 MT
  FG Quarantine / Reject:          +10 MT
```

---

## 🔴 L. FGR Confirm (`coal.finished.receipt → action_confirm`)

📌 **When:** After MO done, user creates FGR and links to MO, then clicks **"Confirm"**

### ✅ Validate:

| # | Check | Effect |
|---|---|---|
| 1 | `production_id` is linked | Required for line population |
| 2 | Finished Product Lots exist on MO | Auto-created if missing |

### ✨ What Happens:

```
Lines auto-populated from MO finished moves (via _onchange_production_id)
Each line gets: Product, Lot, Planned Qty, Quarantine Location, Final Location
state → 'confirmed'
No stock movement.
```

---

## 🔴 M. FGR Validate Weighbridge (`coal.finished.receipt → action_validate_weighbridge`)

📌 **When:** Stock Manager enters all weights and clicks **"Validate Weights"**

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | Every line `gross_weight > 0` | `ValidationError: "Missing Gross Weight for [product]"` |

### ✨ What Happens:

```python
weighbridge_validated → True
state → 'weighed'
Chatter: "Weighbridge Validated: Total Net = XX MT"

# AUTO-TRIGGER: If qc_state ∈ ('passed', 'override'):
→ action_release_to_stock()  # Immediate automatic stock release
```

---

## 🔴 N. FGR Release to Stock (`coal.finished.receipt → action_release_to_stock`)

📌 **When:** Auto-triggered by weighbridge validation (or manual button)

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | `weighbridge_validated == True` | `ValidationError: "Weighbridge must be validated"` |
| 2 | `qc_state ∈ ('passed', 'override')` | `ValidationError: "Quality must be Passed or Override"` |
| 3 | Every line has quarantine + final locations | `ValidationError: "Location not configured"` |

### ✨ What Happens (per receipt line where net_weight > 0):

```python
# 1. Create stock.picking (Internal Transfer)
→ From: FG Quarantine / [Product Sub-location]
→ To:   FG / [Product Sub-location] (Clean Coal Stock)
→ Qty:  net_weight from FGR line
→ Lot:  line.lot_id

# 2. Confirm + Set Quantities + Validate immediately

# 3. Update MO flags:
if 'COARSE' in product.code → mo.x_coarse_weighed = True
if 'FINE' in product.code   → mo.x_fine_weighed = True

# 4. If BOTH coarse & fine now weighed:
→ mo._action_release_reject_to_stock()  (auto-release reject)

# 5. FGR state → 'done'
```

### 📦 Stock Effect:

```
MINUS: FG Quarantine / Grade A Coarse     -60 MT
PLUS:  FG / Grade A Coarse (Saleable)     +60 MT

MINUS: FG Quarantine / Grade A Fine       -30 MT
PLUS:  FG / Grade A Fine (Saleable)       +30 MT

(After both weighed) Reject also auto-released:
MINUS: FG Quarantine / Reject             -10 MT
PLUS:  Primary Reject Stock               +10 MT
```

---

## 🔴 O. FGR Stock Picking Validation (`stock.picking → button_validate` for Production Release)

📌 **When:** The internal transfer created by FGR Release is validated

### ✅ Validate:

| # | Check | Error If Fails |
|---|---|---|
| 1 | `net_weight > 0` | `UserError: "Weighbridge not entered"` |
| 2 | `lot.quality_state ∈ ('passed', 'override')` | `UserError: "Quality Check Required — Lab Analysis must be Approved"` |

### ✨ What Happens:

```python
_prepare_fgr_for_validation():
  1. Sets move.product_uom_qty = net_weight
  2. Sets move.quantity = net_weight  
  3. Ensures lot assigned to all move lines
  4. Syncs MO output quantities:
     → mo.x_output_coarse_qty or x_output_fine_qty = net_weight
  5. Updates done qty on original MO stock move
  6. Triggers mo._update_reject_quantity()

Then standard Odoo validation → posts inventory
```

---

# 2️⃣ What Happens in Stock (Minus & Plus)

## Complete Stock Movement Table

### Standard Wash (Grade A) — 100 MT Raw Coal → 60 Coarse + 30 Fine + 10 Reject

| Stage | Event | From Location | To Location | Qty | Lot |
|---|---|---|---|---|---|
| **GRN Validate** | Incoming receipt | Suppliers (Virtual) | Raw Coal (Under QC) | +100 | RC-001 |
| **QC Release** | Lab approval (raw) | Raw Coal (Under QC) | WH/Stock (Raw Coal Stock) | +100 | RC-001 |
| **MO Confirm** | Reserve | Raw Coal Stock | *(reserved, not moved)* | 100 | RC-001 |
| **MO Done** | Consume raw | Raw Coal Stock | Virtual/Production | -100 | RC-001 |
| **MO Done** | Produce coarse | Virtual/Production | FG Quarantine/Coarse | +60 | GA-COARSE-MO001 |
| **MO Done** | Produce fine | Virtual/Production | FG Quarantine/Fine | +30 | GA-FINE-MO001 |
| **MO Done** | Produce reject | Virtual/Production | FG Quarantine/Reject | +10 | GA-REJECT-MO001 |
| **FGR Weigh** | Release coarse | FG Quarantine/Coarse | FG/Grade A Coarse | +60 | GA-COARSE-MO001 |
| **FGR Weigh** | Release fine | FG Quarantine/Fine | FG/Grade A Fine | +30 | GA-FINE-MO001 |
| **Auto-Release** | Release reject | FG Quarantine/Reject | Primary Reject Stock | +10 | GA-REJECT-MO001 |

### Reprocessing (Grade B) — 50 MT Reject → 30 Coarse + 15 Fine + 5 Dispose

| Stage | Event | From Location | To Location | Qty | Lot |
|---|---|---|---|---|---|
| **MO Done** | Consume reject | Primary Reject Stock | Virtual/Production | -50 | REJECT-WIP |
| **MO Done** | Produce coarse | Virtual/Production | FG Quarantine/B-Coarse | +30 | GB-COARSE-MO002 |
| **MO Done** | Produce fine | Virtual/Production | FG Quarantine/B-Fine | +15 | GB-FINE-MO002 |
| **MO Done** | Produce dispose | Virtual/Production | Disposal Area | +5 | GB-DISP-MO002 |
| **FGR Weigh** | Release coarse | FG Quarantine/B-Coarse | FG/Grade B Coarse | +30 | GB-COARSE-MO002 |
| **FGR Weigh** | Release fine | FG Quarantine/B-Fine | FG/Grade B Fine | +15 | GB-FINE-MO002 |

---

## ⚖️ Mass Balance Formula

```
INPUT  = x_input_weight              (actual consumed)
OUTPUT = x_output_coarse_qty         (from weighbridge)
       + x_output_fine_qty           (from weighbridge)
REJECT = INPUT - OUTPUT              (always auto-calculated, never manual)
YIELD  = OUTPUT / INPUT × 100        (auto-recomputed)

🚫 GUARD: OUTPUT > INPUT → ValidationError (mass balance violation)
```

### When Is Balance Recalculated?

| Event | Method Called |
|---|---|
| MO weighbridge data changes | `_compute_net_outputs()` |
| Power Sync executed | `_compute_net_outputs()` + `_compute_total_output()` |
| FGR stock picking validated | `mo._update_reject_quantity()` |
| Mark as Done | `_update_reject_quantity()` |

---

# 3️⃣ Quality Control System

## QC Flow Diagram

```
                          ┌────────────────────────────┐
                          │   SAMPLE CREATED            │
                          │   (coal.sample)             │
                          │   state: 'draft'            │
                          └──────────┬─────────────────┘
                                     │ action_collect()
                                     ▼
                          ┌────────────────────────────┐
                          │   COLLECTED                 │
                          │   state: 'collected'        │
                          └──────────┬─────────────────┘
                                     │ action_send_to_lab()
                                     ▼
                          ┌────────────────────────────┐
                          │   SENT TO LAB               │
                          │   state: 'sent_lab'         │
                          └──────────┬─────────────────┘
                                     │ Lab creates coal.lab.analysis
                                     ▼
              ┌──────────────────────────────────────────────────┐
              │   LAB ANALYSIS                                    │
              │   (coal.lab.analysis)                              │
              │   Technician enters: GCV, Moisture, Ash, VM, S    │
              │   System auto-computes: result (PASS/FAIL)        │
              │   System auto-computes: agreement_result          │
              └──────────┬──────────────────────┬────────────────┘
                         │ action_submit()      │
                         ▼                      │
              ┌────────────────────┐            │
              │   SUBMITTED         │            │
              │   state: 'submitted'│            │
              └──────┬─────────────┘            │
                     │                          │
          ┌──────────┼──────────────────┐       │
          ▼                             ▼       │
┌──────────────────┐          ┌──────────────────────┐
│   APPROVE         │          │   REJECT              │
│   action_approve() │          │   action_reject()     │
│                    │          │                        │
│ lot → 'passed'     │          │ lot → 'failed'         │
│ MO  → 'passed'     │          │ 🚫 Blocks Production   │
│ Auto: FGR Picking  │          └────────────────────────┘
│ Auto: Stock Release │
│ (raw coal only)     │          ┌────────────────────────┐
└───────────┬────────┘          │   OVERRIDE              │
            │                   │   action_override()     │
            │                   │                          │
            │                   │ lot → 'override'         │
            │                   │ MO  → 'passed'           │
            │                   │ Reason REQUIRED           │
            │                   │ Manager ONLY              │
            │                   └────────────────────────┘
            ▼
    ┌────────────────────────────────┐
    │  WHAT GETS UPDATED?            │
    │                                │
    │  stock.lot:                    │
    │    quality_state = 'passed'    │
    │    gcv_ar, ash%, moisture%     │
    │    x_qc_state_coarse/fine      │
    │                                │
    │  mrp.production:               │
    │    x_qc_state = 'passed'       │
    │    x_qc_state_coarse/fine      │
    │                                │
    │  Chatter on lot, MO, picking   │
    └────────────────────────────────┘
```

## Quality Spec Lookup Priority

```
Priority 1: coal.quality.spec master data (product-specific)
Priority 2: Hardcoded grade logic (Grade A vs Grade B defaults)
Priority 3: Base defaults (GCV ≥ 2800, Moisture ≤ 14%, Ash ≤ 39%)

For Raw Coal / Dispatch:
Priority 1: Agreement specs from Purchase Order (contract limits)
Priority 2: Above cascade
```

## QC Parameters Evaluated

| Parameter | Test | Comparison | Pass Condition |
|---|---|---|---|
| GCV (As-Received) | `gcv_ar` | `≥ min_gcv` | Higher is better |
| Total Moisture | `total_moisture_percent` | `≤ max_moisture` | Lower is better |
| Ash | `ash_percent` | `≤ max_ash` | Lower is better |
| Volatile Matter | `volatile_matter_percent` | `≤ max_vm` | Lower is better |
| Sulphur | `sulphur_percent` | `≤ max_sulphur` | Lower is better |

### Dual-Gate Result System

```
INTERNAL RESULT  = ALL parameters pass Internal Standards → 'PASS' / 'FAIL'
AGREEMENT RESULT = ALL parameters pass Agreement (Contract) Standards → 'PASS' / 'FAIL'

Lot quality_state = 'passed' if EITHER result is 'PASS'
```

---

# 4️⃣ What Happens If Validation Fails (Exceptions)

## How Odoo Handles Exceptions

```python
raise UserError("Message")        # User-facing popup
raise ValidationError("Message")  # Constraint violation popup
```

**Effect of ANY exception:**

| Item | What Happens |
|---|---|
| **Transaction** | Rolled back completely |
| **Stock moves** | NOT created or posted |
| **State change** | NOT saved |
| **UI** | Red popup dialog shown to user |
| **Database** | Untouched — as if nothing happened |
| **Chatter** | Nothing posted |

This makes the system **safe by default** — a failed validation can never leave partial data.

---

## Complete Exception Map

| Stage | Exception | Type | Message |
|---|---|---|---|
| Gate Pass Approve | No Purchase Order | `ValidationError` | "Please link a Purchase Order before approving an inbound Gate Pass" |
| Lab Submit | No Moisture data | `ValidationError` | "Moisture and GCV Analysis must be complete before submitting" |
| Lab Submit | No GCV data | `ValidationError` | Same |
| Lab Approve | Not submitted | `UserError` | "Analysis must be submitted before it can be approved" |
| Lab Approve | Unauthorized user | `ValidationError` | "Only QA Officers, Managers, or Administrators can approve" |
| Lab Override | Not a Manager | `ValidationError` | "Manager only" |
| Lab Override | No reason given | `ValidationError` | "Reason required" |
| Lab Reject | Unauthorized user | `ValidationError` | "Unauthorized rejection" |
| Lab Analysis | Test prerequisites missing | `ValidationError` | "Residual Moisture is required first" or "Fixed Carbon requires Ash, VM, and RM" |
| FGR Picking | No valid quarantine source | `ValidationError` | "FGR Creation Blocked: Could not identify a valid Quarantine source" |
| MO Confirm | No raw coal lot | `UserError` | "Please select a Raw Coal Lot" |
| MO Confirm | No reject lot (reprocess) | `UserError` | "Please select a Reject Lot" |
| MO Confirm | Lot not approved | `UserError` | "Raw coal lot is not approved by lab" |
| MO Confirm | Insufficient stock | `UserError` | "Insufficient stock on selected lot" |
| MO Mark Done | Coarse QC not passed | `UserError` | "Coarse Coal QC Check Required" |
| MO Mark Done | Fine QC not passed | `UserError` | "Fine Coal QC Check Required" |
| MO Mass Balance | Output > Input | `ValidationError` | "Mass balance error: Cannot produce more than consumed" |
| FGR Weighbridge | Missing gross weight | `ValidationError` | "Missing Gross Weight for [product name]" |
| FGR Release | Not weighed | `ValidationError` | "Weighbridge must be validated before releasing stock" |
| FGR Release | QC not passed | `ValidationError` | "Quality must be Passed or Override before releasing stock" |
| FGR Release | No location configured | `ValidationError` | "Location not configured for [product]" |
| Picking Validate (FGR) | No weighbridge | `UserError` | "Weighbridge not entered" |
| Picking Validate (FGR) | Lot not approved | `UserError` | "Quality Check Required — Lab Analysis must be Approved" |

---

# 5️⃣ Stock Location Architecture

```
📦 Warehouse (WH)
├── 📍 WH/Stock (Raw Coal Stock)          ← Approved raw coal, ready for MO
│
├── 📍 Raw Coal (Under QC)                ← Incoming coal, waiting for lab
│
├── 📍 FG Quarantine                      ← Finished goods after MO, before weighbridge
│   ├── FGQ / Grade A Coarse
│   ├── FGQ / Grade A Fine
│   ├── FGQ / Grade B Coarse
│   ├── FGQ / Grade B Fine
│   └── FGQ / Reject
│
├── 📍 FG (Clean Coal Stock)              ← SALEABLE finished goods, after FGR
│   ├── FG / Grade A Coarse
│   ├── FG / Grade A Fine
│   ├── FG / Grade B Coarse
│   └── FG / Grade B Fine
│
├── 📍 Primary Reject Stock               ← Reject from production (can be reprocessed)
│
├── 📍 Disposal Area                      ← Final waste from reprocessing
│
└── 📍 WIP Storage                        ← (Optional) Work in progress

🌐 Virtual Locations
├── 📍 Virtual / Production               ← Odoo manufacturing (consumed/produced through here)
├── 📍 Virtual / Suppliers                ← Source for incoming coal
└── 📍 Virtual / Customers                ← Destination for dispatched coal
```

### Location Flow Diagram

```
              INCOMING COAL                          OUTBOUND
              ═══════════                           ═════════
Suppliers ──→ Raw Coal (Under QC)                   Customers
                    │                                    ↑
               Lab PASS                            Sale Dispatch
                    │                                    │
                    ▼                                    │
              Raw Coal Stock ──→ MO ──→ FG Quarantine ──→ FGR Weigh ──→ Clean Coal Stock
                                 │                                           │
                                 └── Reject ──→ Primary Reject Stock         │
                                       │                                     │
                                       └── Reprocess MO ──→ FG Quarantine ──┘
                                              │
                                              └── Dispose ──→ Disposal Area
```

---

# 6️⃣ Database Model Design

## Model Relationship Diagram

```mermaid
erDiagram
    GATE_PASS ||--o{ STOCK_PICKING : "creates"
    PURCHASE_ORDER ||--o{ GATE_PASS : "linked"
    STOCK_PICKING ||--o{ COAL_SAMPLE : "generates"
    COAL_SAMPLE ||--o{ LAB_ANALYSIS : "analyzed_by"
    LAB_ANALYSIS ||--|| STOCK_LOT : "updates_quality"
    MRP_PRODUCTION ||--o{ STOCK_LOT : "creates_finished_lots"
    MRP_PRODUCTION ||--o{ COAL_SAMPLE : "auto_creates"
    MRP_PRODUCTION ||--|| FINISHED_RECEIPT : "weighed_by"
    FINISHED_RECEIPT ||--o{ RECEIPT_LINE : "has_lines"
    RECEIPT_LINE ||--o{ STOCK_PICKING : "creates_transfer"
    STOCK_LOT ||--o{ STOCK_LOT : "source_derived"
```

## Key Models Summary

| Model | Records | Purpose | Key Fields |
|---|---|---|---|
| `coal.gate.pass` | GP/00001 | Security check-in/out | truck_plate, pass_type, purchase_order_id |
| `stock.picking` | WH/IN/00001 | GRN & FGR transfers | first_weight, second_weight, net_weight, gate_pass_id |
| `coal.sample` | SAMP/00001 | Lab queue item | lot_id, mo_id, sample_type, state |
| `coal.lab.analysis` | LAB/00001 | Full test results | gcv_ar, ash%, moisture%, result, agreement_result |
| `mrp.production` | MO/00001 | Manufacturing Order | x_raw_coal_lot_id, x_qc_state, x_output_coarse_qty |
| `coal.finished.receipt` | FGR/00001 | Weighbridge record | production_id, weighbridge_validated, qc_state |
| `coal.finished.receipt.line` | (per product) | Per-product weight | gross_weight, tare_weight, net_weight, lot_id |
| `stock.lot` | RC-001 | Inventory lot | quality_state, gcv_ar, x_source_lot_id, x_qc_state_coarse |

---

# 7️⃣ Full Workflow — Step by Step

```
╔══════════════════════════════════════════════════════════════════════════╗
║                     COAL PRODUCTION COMPLETE WORKFLOW                    ║
╚══════════════════════════════════════════════════════════════════════════╝

 ┌─────────────────────────────────────────────────────────────────────┐
 │ PHASE 1: INCOMING RAW COAL                                        │
 │                                                                    │
 │  [1] Gate Pass Check-In          GP/00001 → 'checked_in'          │
 │  [2] Gate Pass Approve           Validates PO, creates Picking     │
 │  [3] GRN: Enter Weighbridge      first_weight, second_weight      │
 │  [4] GRN: Auto/Manual Validate   Stock: Suppliers → Under QC      │
 │  [5] Sample Created              SAMP/00001 linked to lot RC-001  │
 │  [6] Lab Analysis Entered        GCV, Moisture, Ash, VM, Sulphur  │
 │  [7] Lab Analysis Submitted      → 'submitted'                    │
 │  [8] Lab Analysis Approved       Lot → 'passed'                   │
 │       └─ Auto: Stock Released    Under QC → Raw Coal Stock        │
 │                                                                    │
 │  📦 Result: 100 MT in Raw Coal Stock, Lot RC-001, quality=passed  │
 └─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
 ┌─────────────────────────────────────────────────────────────────────┐
 │ PHASE 2: MANUFACTURING                                            │
 │                                                                    │
 │  [9]  Create MO                  Product, BoM, Qty, Raw Coal Lot  │
 │  [10] Confirm MO                 Validates lot QC + stock          │
 │       └─ Auto: Lots Created     GA-COARSE-MO001, GA-FINE-MO001   │
 │       └─ Auto: Samples Created  Queued for Lab                    │
 │  [11] Start Production           Records start time               │
 │  [12] End Production             Records end time, computes yield │
 │                                                                    │
 │  📦 Result: Raw coal reserved, finished lots waiting for QC       │
 └─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
 ┌─────────────────────────────────────────────────────────────────────┐
 │ PHASE 3: QUALITY CONTROL (Finished Products)                      │
 │                                                                    │
 │  [13] Lab Analysis for Coarse    Results entered + submitted       │
 │  [14] Lab Analysis Approved      MO.x_qc_state_coarse → 'passed' │
 │       └─ Auto: FGR Picking      Created for weighbridge           │
 │  [15] Lab Analysis for Fine      Results entered + submitted       │
 │  [16] Lab Analysis Approved      MO.x_qc_state_fine → 'passed'   │
 │       └─ Auto: FGR Picking      Created for weighbridge           │
 │                                                                    │
 │  📦 Result: Both QC states = 'passed', FGR pickings ready         │
 └─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
 ┌─────────────────────────────────────────────────────────────────────┐
 │ PHASE 4: MARK AS DONE                                             │
 │                                                                    │
 │  [17] Mark as Done               QC gate + sync + post inventory  │
 │       └─ Stock: Raw consumed    Raw Coal Stock → Virtual/Prod     │
 │       └─ Stock: Coarse produced Virtual/Prod → FG Quarantine      │
 │       └─ Stock: Fine produced   Virtual/Prod → FG Quarantine      │
 │       └─ Stock: Reject produced Virtual/Prod → FG Quarantine      │
 │       └─ Traceability updated   All lots linked                   │
 │                                                                    │
 │  📦 Result: Stock in FG Quarantine, MO = 'done'                  │
 └─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
 ┌─────────────────────────────────────────────────────────────────────┐
 │ PHASE 5: FINISHED GOODS RECEIPT (WEIGHBRIDGE)                     │
 │                                                                    │
 │  [18] Create FGR                 Link to MO, lines auto-populated │
 │  [19] Confirm FGR                Ensures lots exist               │
 │  [20] Enter Weighbridge          Gross + Tare per line            │
 │  [21] Validate Weighbridge       Checks weights > 0              │
 │       └─ Auto: Release to Stock FG Quarantine → Clean Coal Stock  │
 │       └─ Auto: Reject Release   After both Coarse + Fine done    │
 │                                                                    │
 │  📦 Result: Stock LIVE in Clean Coal Locations, ready for sale    │
 └─────────────────────────────────────────────────────────────────────┘
```

---

*Generated from live codebase on 2026-02-20.*
*Source files: `mrp_production.py` · `coal_finished_receipt.py` · `stock_picking.py` · `coal_lab_analysis.py` · `coal_gate_pass.py` · `coal_sample.py` · `stock_lot.py`*
