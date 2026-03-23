# 🏭 Coal Washing Factory — Manager's Guide

## What This System Does For Your Factory

> This document explains in plain language what the system gives you as a Factory Manager,
> what validations protect your operations, and what the system prevents.

---

## 📋 TABLE OF CONTENTS

1. [Incoming Raw Coal — What You Get](#1-incoming-raw-coal)
2. [Quality Control — What You Get](#2-quality-control)
3. [Production — What You Get](#3-production)
4. [Finished Goods & Weighbridge — What You Get](#4-finished-goods--weighbridge)
5. [Protection Against Mistakes](#5-protection-against-mistakes)
6. [Protection Against Theft & Fraud](#6-protection-against-theft--fraud)
7. [Validations Before Every Action](#7-validations-before-every-action)
8. [What the System Does Automatically](#8-what-the-system-does-automatically)
9. [Recommended Additions](#9-recommended-additions)

---

# 1. Incoming Raw Coal

## What You Can See

| Your Question | Where to Find the Answer |
|---|---|
| How many trucks arrived today? | Gate Pass list — shows plate number, driver, time in/out |
| How much coal did we receive? | Weighbridge reading on the Receipt — Gross, Tare, Net weight |
| Who is the supplier? | Linked Purchase Order on the Receipt |
| Is the coal good quality? | Lab results on the Lot — GCV, Moisture, Ash with PASS or FAIL |
| Did we receive what we paid for? | Compare weighbridge Net Weight with Purchase Order quantity |

## What Must Be Done Before Each Step

| Step | What Must Be Filled In |
|---|---|
| **Check In at Gate** | Truck Plate Number, Driver Name |
| **Approve Gate Pass** | Purchase Order must be linked and confirmed |
| **Validate Receipt** | Gross Weight and Tare Weight must be entered from the scale |

## What the System Blocks

| Situation | System Response |
|---|---|
| No Purchase Order linked to Gate Pass | ❌ Cannot approve — "Please link a Purchase Order" |
| Purchase Order is still in draft | ❌ Skipped — "Please confirm the PO first" |
| Weighbridge not entered on Receipt | ❌ Cannot validate — quantities are zero |

---

# 2. Quality Control

## What You Can See

| Your Question | Where to Find the Answer |
|---|---|
| Is the raw coal we bought good? | Lab result shows PASS or FAIL against the contract limits |
| Is our finished coal sellable? | Lab result shows PASS or FAIL against grade standards |
| Which lots failed? | Lot displays quality: Passed, Failed, or Override |
| Who approved a failing lot? | Override record shows: Manager name, reason, and date |
| What are the exact numbers? | GCV, Moisture, Ash, Volatile Matter, Sulphur — all stored on the lot |

## What Must Be Done Before Each Step

| Step | What Must Be Filled In |
|---|---|
| **Submit Lab Analysis** | Moisture and GCV results must be entered (cannot be zero) |
| **Approve Lab Analysis** | Must be submitted first; only QA Officer or QA Manager can approve |
| **Override a Failing Analysis** | Only QA Manager can do this; reason is mandatory |

## What the System Blocks

| Situation | System Response |
|---|---|
| Lab submits without entering Moisture or GCV | ❌ Cannot submit — "Moisture and GCV must be complete" |
| Unauthorized person tries to approve | ❌ Cannot approve — "Only QA Officers or Managers can approve" |
| Manager overrides without writing a reason | ❌ Cannot override — "Reason required" |
| Unauthorized person tries to override | ❌ Cannot override — "Manager only" |

## What the System Records

| Event | What Is Permanently Logged |
|---|---|
| Lab Analysis Approved | Who approved, when, PASS or FAIL result |
| Lab Analysis Overridden | Who overrode, when, the mandatory reason |
| Lab Analysis Rejected | Who rejected, when, lot marked as Failed |
| Quality values synced | GCV, Moisture, Ash — written to the Lot and the Manufacturing Order |

---

# 3. Production

## What You Can See

| Your Question | Where to Find the Answer |
|---|---|
| How many Manufacturing Orders ran today? | MO list filtered by date |
| Which raw coal lot was used? | Raw Coal Lot field on the MO |
| How much Coarse/Fine/Reject did we get? | Output tab on the MO |
| What is our Yield? | Yield % = (Coarse + Fine) ÷ Input × 100 |
| How long did production take? | Duration = End Time − Start Time (in hours) |
| Was the plant efficient? | Efficiency % = Planned Duration ÷ Actual Duration × 100 |

## What Must Be Filled In Before Each Step

### Before Confirming a Manufacturing Order

| Field on Screen | What It Is | Rule |
|---|---|---|
| **Product** | What we are producing (e.g., Grade A Coarse) | Must be selected |
| **Bill of Materials** | The recipe for this product | Must be selected |
| **Quantity (MT)** | How much we plan to produce | Must be greater than zero |
| **Production Trigger** | Standard Wash, Reprocess, or Urgent | Must be selected |
| **Raw Coal Lot** *(standard wash)* | Which batch of raw coal to use | Must be selected AND lab-approved |
| **Reject Lot** *(reprocess only)* | Which reject batch to reprocess | Must be selected |

### Before Starting Production

| Requirement | Rule |
|---|---|
| Manufacturing Order must be Confirmed | Start button only appears after confirmation |

### Before Ending Production

| Requirement | Rule |
|---|---|
| Production must be Started | End button only appears after starting |

### Before Marking as Done

| Field on Screen | Rule |
|---|---|
| **Coarse Coal Quality** | Must be **Passed** by the lab (if coarse was produced) |
| **Fine Coal Quality** | Must be **Passed** by the lab (if fine was produced) |
| **Coarse Output (MT)** | Must be entered |
| **Fine Output (MT)** | Must be entered |

> ✅ **Shortcut:** If the QA Manager has set the overall Quality to **Override**, the individual Coarse and Fine checks are skipped.

## What the System Blocks

| Situation | System Response |
|---|---|
| No Raw Coal Lot selected | ❌ Cannot confirm — "Please select a Raw Coal Lot" |
| Raw Coal Lot not approved by lab | ❌ Cannot confirm — "Raw coal lot is not approved by lab" |
| Not enough stock on the selected lot | ❌ Cannot confirm — "Insufficient stock on selected lot" |
| Reprocess trigger but no Reject Lot | ❌ Cannot confirm — "Please select a Reject Lot" |
| Coarse quality not Passed yet | ❌ Cannot mark done — "Coarse Coal QC Check Required" |
| Fine quality not Passed yet | ❌ Cannot mark done — "Fine Coal QC Check Required" |
| Output exceeds input (impossible) | ❌ Blocked — "Mass balance error: cannot produce more than consumed" |

---

# 4. Finished Goods & Weighbridge

## What You Can See

| Your Question | Where to Find the Answer |
|---|---|
| How much coal is in quarantine? | Stock in FG Quarantine location per grade |
| How much is ready to sell? | Stock in Clean Coal Stock per grade |
| What is the actual weighed quantity? | Net Weight on the Finished Goods Receipt (Gross − Tare) |
| How much reject do we have? | Stock in Reject Stock + auto-calculated on MO |

## What Must Be Filled In Before Each Step

### Before Confirming the Finished Goods Receipt (FGR)

| Field on Screen | Rule |
|---|---|
| **Manufacturing Order** | Must be linked (lines auto-populate from the MO) |

### Before Validating Weighbridge

| Field on Screen | Rule |
|---|---|
| **Gross Weight (MT)** on every line | Must be greater than zero |
| **Tare Weight (MT)** on every line | Must be entered |
| **Quality** on the receipt | Must be **Passed** or **Override** for automatic release |

> **Net Weight** is auto-calculated: Gross − Tare. You do not type it.

### Before Releasing to Stock

| Field on Screen | Rule |
|---|---|
| **Weighbridge Validated** | Must be checked (validated) |
| **Quality** | Must be **Passed** or **Override** |
| **Quarantine Location** on every line | Must be set (where stock is now) |
| **Final Location** on every line | Must be set (where stock is going) |
| **Lot** on every line | Must be assigned |
| **Net Weight** on every line | Must be greater than zero |

## What the System Blocks

| Situation | System Response |
|---|---|
| Any line missing Gross Weight | ❌ Cannot validate — "Missing Gross Weight for [product name]" |
| Weighbridge not validated before release | ❌ Cannot release — "Weighbridge must be validated" |
| Quality not Passed before release | ❌ Cannot release — "Quality must be Passed or Override" |
| Location not configured | ❌ Cannot release — "Location not configured" |
| Lot quality not approved on the picking | ❌ Cannot validate — "Quality Check Required — Lab must be Approved" |

---

# 5. Protection Against Mistakes

| Mistake | How The System Prevents It |
|---|---|
| **Wrong quantities entered** | The weighbridge scale decides the quantity — not the user. Net = Gross − Tare, auto-calculated |
| **Wrong raw coal lot used** | Only lab-approved lots can be selected. Unapproved lots are blocked |
| **Skipping lab tests** | Production cannot be completed without lab approval on both Coarse and Fine |
| **Reject not accounted for** | Reject is always auto-calculated: Input − (Coarse + Fine). Nobody can type it manually |
| **Using more coal than available** | System checks stock availability before confirming the Manufacturing Order |
| **Producing more than consumed** | Mass balance rule: if output exceeds input, the system blocks immediately |
| **Forgetting to weigh** | Finished goods cannot leave quarantine without weighbridge validation |

---

# 6. Protection Against Theft & Fraud

## Theft Prevention

| Risk | How The System Catches It |
|---|---|
| **Driver claims more than delivered** | Weighbridge records actual scale weight — not the driver's word |
| **Coal disappears from the yard** | System stock must match physical count. Any gap = investigation |
| **Finished goods loaded without dispatch** | Coal cannot move from Quarantine without going through the weighbridge |
| **Weighbridge operator records false weight** | Mass balance will show abnormal yield — if 100 MT input only gives 35 MT output, something is wrong |

## Fraud Prevention

| Risk | How The System Catches It |
|---|---|
| **Fake production numbers** | FGR weighbridge is the proof — the scale weight is the final stock quantity |
| **Hiding reject losses** | Reject = Input − Output, auto-calculated. Nobody can change this number |
| **Fake Manufacturing Order** | Raw coal lot must be lab-approved AND have enough stock. You cannot create production from nothing |
| **Using same coal twice** | Once a lot is reserved for a Manufacturing Order, it is locked. Another MO using the same lot sees "insufficient stock" |
| **QC override without authority** | Only QA Manager can override. Reason is mandatory. Everything is permanently logged |
| **Editing results after approval** | All changes are logged in the message history — nothing can be hidden |

## What Is Permanently Recorded

Every action leaves a permanent record that cannot be deleted:

- Who created, approved, or completed each document
- When each action happened
- All weighbridge readings (Gross, Tare, Net)
- All lab results and who approved them
- All quality overrides with the mandatory reason
- All stock movements — from which location, to which location, how much

---

# 7. Validations Before Every Action

## Quick Reference Card

```
APPROVE GATE PASS:
  ✅ Purchase Order linked and confirmed

VALIDATE RECEIPT (INCOMING):
  ✅ Gross Weight entered from scale
  ✅ Tare Weight entered from scale

SUBMIT LAB ANALYSIS:
  ✅ Moisture entered
  ✅ GCV entered

APPROVE LAB ANALYSIS:
  ✅ Must be submitted first
  ✅ Only QA Officer or QA Manager

OVERRIDE LAB ANALYSIS:
  ✅ Only QA Manager
  ✅ Reason is mandatory

CONFIRM MANUFACTURING ORDER:
  ✅ Product selected
  ✅ Bill of Materials selected
  ✅ Quantity > 0
  ✅ Production Trigger selected
  ✅ Raw Coal Lot selected and lab-approved (standard wash)
  ✅ Reject Lot selected (reprocess)
  ✅ Enough stock on the lot

START PRODUCTION:
  ✅ Manufacturing Order confirmed

END PRODUCTION:
  ✅ Production started

MARK AS DONE:
  ✅ Coarse quality = Passed (if coarse produced)
  ✅ Fine quality = Passed (if fine produced)
  ✅ Output quantities entered

CONFIRM FINISHED GOODS RECEIPT:
  ✅ Manufacturing Order linked

VALIDATE WEIGHBRIDGE (FGR):
  ✅ Gross Weight > 0 on every line
  ✅ Tare Weight entered on every line
  ✅ Quality = Passed or Override

RELEASE TO STOCK:
  ✅ Weighbridge validated
  ✅ Quality = Passed or Override
  ✅ Quarantine and Final locations set
  ✅ Lots assigned
  ✅ Net Weight > 0 on every line
```

---

# 8. What the System Does Automatically

You do not need to do these things — the system handles them:

| What | When It Happens |
|---|---|
| Creates Inventory Receipt | When Gate Pass is approved |
| Calculates Net Weight | When both Gross and Tare are entered |
| Moves raw coal from Under QC to Stock | When lab analysis is approved |
| Creates Finished Product Lots | When Manufacturing Order is confirmed |
| Creates Lab Samples for finished products | When Manufacturing Order is confirmed |
| Calculates Reject quantity | Every time output quantities change |
| Calculates Yield percentage | Every time output quantities change |
| Calculates Plant Efficiency | When production is ended |
| Moves finished goods to saleable stock | When FGR weighbridge is validated |
| Releases reject to reject stock | After both Coarse and Fine are weighed |
| Records who did what and when | Every button click |

---

# 9. Recommended Additions

These are features not yet in the system but recommended for stronger protection:

### High Priority

| # | Feature | Why |
|---|---|---|
| 1 | Gross Weight must be greater than Tare Weight | Prevents impossible negative quantities |
| 2 | Tare Weight must be greater than zero | Every truck weighs something — zero tare is an error |
| 3 | Lock weighbridge fields after validation | Prevents changing weights after the fact |
| 4 | Only Production Manager can Mark as Done | Prevents unauthorized production completion |
| 5 | Only Stock Manager can validate weighbridge | Prevents unauthorized weight entry |
| 6 | Cannot delete approved lab analyses | Prevents destroying evidence |
| 7 | Yield deviation warning | Alerts if yield is abnormally low (below 50%) or high (above 95%) |

### Medium Priority

| # | Feature | Why |
|---|---|---|
| 8 | Planned vs Actual output comparison | See how much variance between expected and actual production |
| 9 | Shift and Operator tracking | Know which team produced which batch |
| 10 | Start and End times mandatory | Cannot complete production without recording work hours |
| 11 | Physical lab value limits | Moisture cannot be more than 100%, GCV cannot be negative |
| 12 | Lock lab fields after approval | Prevents editing results after QA approved |

### Future Enhancements

| # | Feature | Why |
|---|---|---|
| 13 | Connect scale digitally | Weights go from scale to system automatically — no manual entry |
| 14 | Camera at weighbridge | Photo evidence linked to each receipt |
| 15 | Monthly physical count enforcement | Compare system stock vs actual stockpile |
| 16 | Dispatch QC Certificate | Auto-generate customer-facing lab report |
| 17 | Cost per MT calculation | Track production cost for profitability analysis |

---

*This guide is for Coal Washing Factory Managers and operational staff.*
*Last updated: February 2026*
