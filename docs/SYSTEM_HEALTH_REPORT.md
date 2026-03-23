# System Health Report & Outstanding Issues

This document outlines the current state of the Coal Operations module and identifies remaining risks or areas for improvement.

## 🔴 Critical Risks (Must Address Soon)

### 1. PostgreSQL Version Mismatch
*   **Description:** The system is running on **PostgreSQL 12**.
*   **Requirement:** Odoo 17+ (and by extension 19.0) is designed for **PostgreSQL 13 or higher**.
*   **Impact:** 
    *   Performance warnings are actively logged.
    *   Potential for database index incompatibility in future updates.
    *   Slower complex queries (like Mass Balance reports).
*   **Recommendation:** Upgrade the PostgreSQL server to version 14.

### 2. Hardcoded Product Codes
*   **Description:** The automation logic (`mrp.production`) relies on exact strings:
    *   `RAW-COAL`
    *   `REJECT-WIP`
    *   `GRADE-A-COARSE` / `GRADE-A-FINE`
*   **Impact:** If a user renames these products or changes their `Internal Reference` in the Inventory app, the **Manufacturing Flow will break immediately** (e.g., QC won't unlock, Stock won't move).
*   **Recommendation:** 
    *   Add a "System Configuration" setting where these products can be selected dynamically.
    *   OR strictly train admins **NEVER** to change Internal References.

## 🟡 Moderate Risks (Operational)

### 3. Concurrency & Locking
*   **Description:** The "Sync Outputs" and "QC Approval" actions do not explicitly lock the record.
*   **Impact:** High-traffic usage (multiple operators acting on the same MO simultaneously) could lead to race conditions where stock moves are duplicated or QC state is inconsistent.
*   **Recommendation:** Add `with self.env.cr.savepoint():` and explicit row locking (`SELECT FOR UPDATE`) in critical path methods.

### 4. Timezone Consistency
*   **Description:** 
    *   Production Dates use `fields.Date.context_today` (User Timezone).
    *   System Logs use `fields.Datetime.now` (UTC).
*   **Impact:** Reports generated near midnight (e.g., "Daily Clean Coal Production") might split confusingly across two days depending on who generated them.
*   **Recommendation:** Standardize all reporting on a single "Production Date" field that is explicitly managed.

## 🟢 Low Risks (Cleanup)

### 5. Deprecated logic
*   **Description:** `action_release_to_stock` in `stock_lot.py` is marked as deprecated but still exists.
*   **Impact:** Confusing for developers; harmless for users.
*   **Recommendation:** Remove in next code cleanup cycle.

### 6. "Reject / Tails" UI Fields
*   **Description:** The fields were removed from the XML view (Visuals) but still exist in the database table (`mrp_production`).
*   **Impact:** Takes up a tiny amount of database space; effectively harmless.
