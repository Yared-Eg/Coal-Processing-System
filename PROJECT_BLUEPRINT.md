# Coal Operations Management System - Project Blueprint

## 1. Project Overview
This project implementation creates a specialized **Coal Operations Management System** on top of Odoo Community Edition. It is designed to handle the end-to-end lifecycle of coal processing, from raw material receipt, through washing/processing, to final dispatch.

The core philosophy of this design is **"Quality-First Stock Management"**, where inventory movements are strictly controlled by laboratory analysis results and weighbridge data.

---

## 2. Core Architecture

### 2.1. Module Structure
*   **Module Name:** `coal_operations_community`
*   **Dependencies:** `mrp`, `stock`, `purchase`, `sale_management`, `mail`
*   **Key Models:**
    *   `coal.gate.pass`: Manages vehicle entry/exit.
    *   `coal.sample`: Handles sampling workflows.
    *   `coal.lab.analysis`: Records chemical analysis (GCV, Ash, Moisture, etc.).
    *   `mrp.production`: Extended for Mass Balance and Yield calculation.
    *   `stock.picking`: Integrated with Weighbridge and Quality Gates.

### 2.2. Data Flow
1.  **External Input:** Trucks arrive with Raw Coal.
2.  **Gate/Weighbridge:** Gross/Tare weights recorded.
3.  **Quality Control:** Samples taken -> Lab Analysis -> Status Update.
4.  **Inventory:** Stock moves only upon QC approval.
5.  **Production:** Raw Coal processed -> Clean Coal + Rejects (Mass Balance).
6.  **Dispatch:** Clean Coal shipped -> COA issued.

---

## 3. Approval Workflows & Validation

### 3.1. Incoming Raw Coal (GRN Flow)
**Objective:** Ensure only high-quality raw coal enters the "Raw Coal Stock".

1.  **Gate Pass (Check-In):** Security checks into the yard.
2.  **Weighbridge (1st Weight):**
    *   System records **Gross Weight**.
    *   *Auto-Action:* A `coal.sample` is automatically created.
    *   *Stock Status:* Validated GRN moves stock to **"Raw Coal (Under QC)"**.
3.  **Sampling & Analysis:**
    *   Lab Technician processes the sample in `coal.lab.analysis`.
    *   **Validation:** Moisture, Ash, GCV must be entered.
    *   *Approval:* QA Manager approves the result (`PASS`/`FAIL`).
4.  **Stock Release:**
    *   **Rule:** If Analysis = `PASS`, system triggers internal transfer: **"Raw Coal (Under QC)"** → **"Raw Coal Stock"**.
    *   **Rule:** If Analysis = `FAIL`, stock moves to **"Reject Yard"** or alerts for override.

### 3.2. Manufacturing & Production (Washing)
**Objective:** Track yield and prevent unverified finished goods from entering saleable stock.

1.  **Manufacturing Order (MO):**
    *   User selects **Raw Coal Lot**.
    *   **Validation:** Selected Lot must have `quality_state = 'passed'`. System forbids using unapproved coal.
2.  **Production Output:**
    *   MO produces "Finished Goods" (e.g., Grade A Coarse) into **"Production Quarantine"**.
    *   *Status:* Lot Status is `Pending`.
3.  **Weighbridge Finalization:**
    *   Once output quality is approved, the **Coal Weighbridge** record is confirmed.
    *   User enters **Gross/Tare** weights for Coarse and Fine coal.
    *   **Validation:** Confirming the weighbridge record updates the MO's actual output quantities and sets `x_weighbridge_validated = True`.
    *   *Completion:* Setting `x_weighbridge_validated` automatically triggers the MO finalization (`button_mark_done`), moving stock from **"Production Quarantine"** to **"Clean Coal Stock"**.
    *   *Mass Balance:* The Weighbridge Net Weight determines the MO Produced Quantity to ensure 100% accuracy.

### 3.3. Outgoing Dispatch (Sales)
**Objective:** Ensure customer specifications are met before shipping.

1.  **Delivery Order:** Created from Sales Order.
2.  **QA Check:**
    *   System checks if the selected Stock Lot has a valid Certificate of Analysis (COA).
    *   **Validation:** Delivery cannot be validated without a linked COA or waiver.
3.  **Weighbridge:**
    *   Truck weighs out.
    *   Net Weight determines the final invoiced quantity.

---

## 4. Stock & Quality Validation Rules

The following hard constraints are implemented to prevent data corruption and process bypass:

### 4.1. Quality Gates
*   **Lock:** Stock Lots have a field `quality_state`.
*   **Constraint:** You cannot consume a Lot in Manufacturing if `quality_state != 'passed'`.
*   **Constraint:** You cannot sell/dispatch a Lot if `quality_state == 'failed'`.
*   **Override:** Only a **QA Manager** can force-override a failed lot to `passed` (with a mandatory reason log).

### 4.2. Weighbridge Integrity
*   **Source of Truth:** The `net_weight` field on `stock.picking` is the master value.
*   **Sync Logic:** When `net_weight` is updated, it automatically updates the `quantity_done` on all underlying Stock Moves.
*   **Lock:** Once validated, weighbridge fields are Read-Only.

### 4.3. Traceability
*   **Mandatory Lots:** All Coal products (Raw, Clean, Reject) require Lot Tracking.
*   **Linkage:**
    *   `Raw Lot` → `Manufacturing Order` → `Finished Lot`
    *   `Lab Analysis` → `Lot`
    *   `Weighbridge Ticket` → `Stock Picking`

---

## 5. Security & Roles

| Role | Access Rights |
| :--- | :--- |
| **Coal / User** | View Only access to coal operations. |
| **Coal / Gate Pass User** | Create/Edit Gate Passes. No access to Lab/Stock. |
| **Coal / Lab Technician** | Create/Edit Samples and Analysis. Cannot Approve. |
| **Coal / QA Manager** | **Approve/Reject** Lab Analysis. **Override** Quality Grades. Manage Specifications. |
| **Coal / Stock Manager** | Validate GRN/FGR. Manage Weighbridge data. |
| **Administrator** | Full Access. Configuration settings. |

---

## 6. Implementation Checklist (Remaining Tasks)

- [x] **Core Models:** Gate Pass, Sample, Analysis, Picking extensions.
- [x] **Stock Flow:** GRN -> QC -> Stock logic.
- [x] **Production:** MO -> FGR -> Stock logic.
- [ ] **Reporting:** Production Yield Report (Input vs. Output).
- [ ] **Alerts:** Email alerts for Failed Lab Analysis.
- [ ] **Dashboard:** Executive view of "Tons Processed Today".

---

## 7. System Efficiency & Validation Benchmarks

### 7.1. Quality Control & Laboratory Validation
| Checkpoint | Validation Rule | Impact |
| :--- | :--- | :--- |
| **Sample Creation** | `Gate Pass` or `Production Output` trigger | Manual sample creation is restricted to Supervisors to ensure authenticity. |
| **Analysis Entry** | `Moisture`, `Ash`, `GCV`, `VM`, `Sulphur` > 0 | Cannot submit partial results for "Complete Analysis" test type. |
| **Analysis Modification** | State = `Approved` | **Record Locked.** No edits allowed. Requires Manager override to fix errors. |
| **Rejection Handling** | State = `Rejected` | Mandatory `Reason for Rejection` log is enforced. |
| **Lab Turnaround** | Time Alert > 4 Hours | System flags "Delayed Analysis" on the dashboard for expedite. |

### 7.2. Manufacturing & Production Validation
| Checkpoint | Validation Rule | Impact |
| :--- | :--- | :--- |
| **Raw Material Issue** | Lot `quality_state` = `Passed` | **HARD STOP:** Production cannot consume unverified, pending, or failed coal. |
| **BoM Integrity** | Active Bill of Material | Cannot create MO without a valid BoM version. |
| **Output Declaration** | `Net Weight` > 0 | Only positive quantities can be finalized from the Weighbridge. |
| **Mass Balance** | `Input Qty` ≈ `Output Clean` + `Rejects` | Variances > 2% trigger a "Mass Balance Warning" for the Production Planner. |
| **Production Finalization** | Lab Analysis = `Approved` | MO cannot be finalized until QC signs off the batch via confirmed weighbridge weights. |

### 7.3. Dispatch & Sales Validation
| Checkpoint | Validation Rule | Impact |
| :--- | :--- | :--- |
| **Sales Order Confirmation** | Customer Credit Check | Blocks order confirmation if credit limit exceeded. |
| **Delivery Validation** | `COA` Linked | Cannot validate `Delivery Note` without an attached Certificate of Analysis. |
| **Stock Availability** | Location = `Clean Coal Stock` | Cannot ship from `Quarantine`, `Production` belts, or `Raw Coal` piles. |
| **Weighbridge Check** | `Tare Weight` < `Gross Weight` | Prevents illogical weight entries where Tare exceeds Gross. |
| **Final Invoice** | Matches `Weighbridge Net Weight` | Invoice quantity is strictly tied to physical dispatch weight; no manual overrides. |

### 7.4. Efficiency & Performance Expectations
We measure the success of the system against these operational metrics:

*   **Inventory Accuracy (99%+):** The physical stock must match the system stock `net_weight` at all times. All variances are visible in the "Loss/Gain" reports.
*   **Traceability Speed (< 1 min):** Any finished batch must be traceable back to its original Raw Coal supplier and test results within seconds.
*   **Lab Turnaround:** System alerts if samples remain in `Pending` state for > 4 hours.
*   **Weighbridge Automation:** Reduce manual data entry errors by 100% (target) via direct integration or strict read-only locks after validation.
*   **Yield Visibility:** Real-time dashboard showing "Raw Coal Input" vs "Washed Coal Output" to monitor plant efficiency instantly.

### 7.5. Critical Deviation & Consistency Checks
Based on live operational data, the following specific checks are enforced to prevent inventory fragmentation:

| Scenario | Validation Rule | Corrective Action |
| :--- | :--- | :--- |
| **Quarantine Bypass** | Production Output Location MUST contain "Quarantine" or "QC" | **Auto-Correction:** If an MO attempts to move stock directly to `WH/Stock`, the system redirects it to `FG Quarantine`. |
| **Duplicate Moves** | Max **1** active Finished Move per Product per MO | **Cleanup:** If multiple moves (e.g., duplicate Coarse moves) are detected, the system consolidates them into a single line. |
| **Location Mismatch** | `Move Destination` == `Product Defined Location` | **Consistency Check:** Prevents "Grade A" coal from entering "Grade B" silos specific locations. |
| **Double Production** | `Input` vs `Output` Timestamp Check | Alert if an MO outputs quantity *after* it has already been marked confirmed/done without a new input event. |

---

*This blueprint serves as the definitive reference for the Coal Operations system logic and validation rules.*
