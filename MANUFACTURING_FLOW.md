# Manufacturing to Stock Flow Documentation

This document outlines the complete workflow from Manufacturing Order creation through Quality Control to final Stock release.

## 1. Manufacturing Order (MO) Creation
1.  **Select Coal Grade:** Choose 'Grade A' or 'Grade B'. This sets the `x_coal_grade` field.
2.  **Select Raw Material Lot:**
    *   **Grade A:** Select a `QC-Approved` Raw Coal Lot (`x_raw_coal_lot_id`).
    *   **Grade B (Reprocessing):** Select a Primary Reject Lot (`x_reject_lot_id`).
3.  **Validation:** The system checks if the selected lot has passed QC (`quality_state` = 'passed' or 'override') and has sufficient quantity.
4.  **Confirm MO:**
    *   Missing Work Centers in BoM are auto-fixed.
    *   Raw material moves are updated with the selected lot.
    *   A new Finished Product Lot is auto-generated in `pending` state.

## 2. Production & Quality Control (QC)
1.  **Request QC:** Click "Request QC" to set status to `requested`. This opens the Sample creation form.
2.  **Create Sample:** A `coal.sample` record is created, linked to the MO.
3.  **Lab Analysis:** Lab technicians enter results in `coal.lab.analysis`.
4.  **Approve/Override:**
    *   **Approval:** Updates the specific product QC state (`x_qc_state_coarse` or `x_qc_state_fine`) to `passed`.
    *   **Override:** Force-updates all states to `passed`.
    *   **Effect:** This action **unlocks the weighbridge fields** for the specific product (Coarse or Fine).

## 3. Weighbridge & Output Entry
1.  **Enter Weights:** Operator enters Gross and Tare weights for unlocked products (Coarse/Fine).
2.  **Net Calculation:** System auto-calculates Net Weight (`x_output_coarse_qty`, etc.).
3.  **Reject Calculation:** Operator enters Gross/Tare for Rejects (if applicable/enabled).

## 4. Completion & Stock Update
1.  **Finalize:** Click "Finalize Weights & Update Stock".
2.  **Sync Outputs:** The system updates the underlying Stock Moves (`stock.move`) with the actual net weights from the weighbridge.
    *   *Note:* Any by-products not manually weighed will default to their planned BoM quantity.
3.  **Lot Traceability:**
    *   Finished Product Lots are finalized and assigned to the stock moves.
    *   Traceability links are created: `Finished Lot -> Manufacturing Order -> Source Raw Coal Lot`.
4.  **Stock Move:** Odoo processes the stock moves, transferring material from "Production" to "Clean Coal Stock".

---

# Identified Issues & Recommendations

The following issues were identified during the review of the implementation:

### 1. Database Compatibility Warning
*   **Issue:** The system is running PostgreSQL 12, but Odoo 17+ recommends/requires PostgreSQL 13 or higher.
*   **Impact:** Performance warnings in logs; potential future compatibility issues with Odoo updates.
*   **Recommendation:** Upgrade the PostgreSQL database server to version 13 or 14.

### 2. Hardcoded Product & Location Logic
*   **Issue:** The code (`mrp_production.py`) relies on specific Product Codes (e.g., `'RAW-COAL'`, `'GRADE-A'`, `'FINE'`) and Location Names.
*   **Impact:** If a user renames these products or locations in the Odoo UI, the automation (QC unlocking, stock movement) will break.
*   **Recommendation:** Use proper **XML IDs** (External IDs) for all references instead of name/code strings. Alternatively, add configuration settings to select these products/locations dynamically.

### 3. Dead Code (Reject Calculation)
*   **Issue:** The method `_update_reject_quantity` exists in `mrp_production.py` but is **never called**.
*   **Impact:** The "Reject" quantity is currently manual-entry only. It does not auto-calculate based on `Input - Output`.
*   **Recommendation:** Either remove the code or add a button/compute trigger to enable this auto-calculation feature.

### 4. Duplicate Module Installs
*   **Issue:** A duplicate, older version of the module existed in `AppData/.../addons/19.0/`.
*   **Impact:** This caused the "Field does not exist" errors and deletion of fields during upgrades.
*   **Resolution:** The duplicate folder has been renamed to `_DISABLED`, resolving the conflict. Ensure deployment scripts only target the `Documents/CoalCommunity` path.

### 5. Concurrent QC Updates
*   **Issue:** There is no locking mechanism when multiple users attempt to approve/reject QC for the same MO simultaneously.
*   **Impact:** Minimal risk, but race conditions could theoretically occur.
*   **Recommendation:** Standard Odoo locking is usually sufficient, but explicit checks could be added if team size scales up.
