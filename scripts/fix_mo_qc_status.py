"""
COMPREHENSIVE FIX: Quality + Manufacturing + Stock Integration
Fixes:
  1. Missing database columns (x_qc_state_coarse, x_qc_state_fine)
  2. Backfills QC status for existing MOs that already passed lab
  3. Ensures module views can load without "Field does not exist" errors
"""
import sys
sys.path.append(r"c:\Program Files\Odoo 19.0.20260201\server")

import odoo
import odoo.tools.config
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def run_fix():
    conf_path = r"c:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    db_name = "Coal_pro"
    
    odoo.tools.config.parse_config(['-c', conf_path])
    registry = Registry.new(db_name)
    
    with registry.cursor() as cr:
        # =============================================
        # STEP 1: Add missing columns via raw SQL
        # =============================================
        print("=" * 60)
        print("STEP 1: Ensuring database columns exist...")
        print("=" * 60)
        
        # Check if columns exist first
        cr.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'mrp_production' 
            AND column_name IN ('x_qc_state_coarse', 'x_qc_state_fine')
        """)
        existing_cols = [r[0] for r in cr.fetchall()]
        print(f"  Existing columns: {existing_cols}")
        
        if 'x_qc_state_coarse' not in existing_cols:
            cr.execute("ALTER TABLE mrp_production ADD COLUMN x_qc_state_coarse VARCHAR DEFAULT 'pending'")
            print("  + Added column: x_qc_state_coarse")
        else:
            print("  = Column x_qc_state_coarse already exists")
            
        if 'x_qc_state_fine' not in existing_cols:
            cr.execute("ALTER TABLE mrp_production ADD COLUMN x_qc_state_fine VARCHAR DEFAULT 'pending'")
            print("  + Added column: x_qc_state_fine")
        else:
            print("  = Column x_qc_state_fine already exists")
        
        cr.commit()
        
        # =============================================
        # STEP 2: Backfill QC status for existing MOs
        # =============================================
        print("\n" + "=" * 60)
        print("STEP 2: Backfilling QC status for existing Manufacturing Orders...")
        print("=" * 60)
        
        # Any MO with x_qc_state = 'passed' should have both coarse/fine set
        cr.execute("""
            UPDATE mrp_production 
            SET x_qc_state_coarse = 'passed', x_qc_state_fine = 'passed'
            WHERE x_qc_state = 'passed' 
            AND (x_qc_state_coarse IS NULL OR x_qc_state_coarse = 'pending')
        """)
        updated_count = cr.rowcount
        print(f"  Updated {updated_count} MOs (global passed -> coarse+fine passed)")
        
        # Set pending for all others that have NULL
        cr.execute("""
            UPDATE mrp_production 
            SET x_qc_state_coarse = 'pending'
            WHERE x_qc_state_coarse IS NULL
        """)
        print(f"  Set {cr.rowcount} NULL coarse states to 'pending'")
        
        cr.execute("""
            UPDATE mrp_production 
            SET x_qc_state_fine = 'pending'
            WHERE x_qc_state_fine IS NULL
        """)
        print(f"  Set {cr.rowcount} NULL fine states to 'pending'")
        
        cr.commit()
        
        # =============================================
        # STEP 3: Verify specific MO (WH/MO/00125)
        # =============================================
        print("\n" + "=" * 60)
        print("STEP 3: Verifying specific MOs...")
        print("=" * 60)
        
        cr.execute("""
            SELECT name, state, x_qc_state, x_qc_state_coarse, x_qc_state_fine 
            FROM mrp_production 
            WHERE state IN ('confirmed', 'progress', 'to_close')
            ORDER BY id DESC
            LIMIT 10
        """)
        rows = cr.fetchall()
        for row in rows:
            print(f"  {row[0]}: State={row[1]}, QC={row[2]}, Coarse={row[3]}, Fine={row[4]}")
        
        if not rows:
            print("  No active MOs found in confirmed/progress/to_close state")
            # Check ALL MOs
            cr.execute("""
                SELECT name, state, x_qc_state, x_qc_state_coarse, x_qc_state_fine 
                FROM mrp_production 
                ORDER BY id DESC
                LIMIT 10
            """)
            rows = cr.fetchall()
            print("  All recent MOs:")
            for row in rows:
                print(f"    {row[0]}: State={row[1]}, QC={row[2]}, Coarse={row[3]}, Fine={row[4]}")
        
        # =============================================
        # STEP 4: Register fields in ir.model.fields
        # =============================================
        print("\n" + "=" * 60)
        print("STEP 4: Registering fields in ir.model.fields...")
        print("=" * 60)
        
        # Get model ID
        cr.execute("SELECT id FROM ir_model WHERE model = 'mrp.production' LIMIT 1")
        model_row = cr.fetchone()
        if model_row:
            model_id = model_row[0]
            
            for field_name, field_label in [('x_qc_state_coarse', 'Coarse QC Status'), ('x_qc_state_fine', 'Fine QC Status')]:
                cr.execute("SELECT id FROM ir_model_fields WHERE model_id = %s AND name = %s", (model_id, field_name))
                if not cr.fetchone():
                    cr.execute("""
                        INSERT INTO ir_model_fields (model_id, name, field_description, ttype, state, store, readonly, copied)
                        VALUES (%s, %s, %s, 'selection', 'base', true, false, false)
                    """, (model_id, field_name, field_label))
                    print(f"  + Registered field: {field_name}")
                else:
                    print(f"  = Field {field_name} already registered")
        
        cr.commit()
        
        # =============================================
        # STEP 5: Verify sample-to-MO linkage
        # =============================================
        print("\n" + "=" * 60)
        print("STEP 5: Checking Sample -> Lab Analysis -> MO linkage...")
        print("=" * 60)
        
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Find approved lab analyses linked to production samples
        analyses = env['coal.lab.analysis'].search([
            ('state', '=', 'approved'),
            ('sample_id.sample_category', '=', 'production'),
            ('sample_id.mo_id', '!=', False)
        ], limit=20)
        
        print(f"  Found {len(analyses)} approved production analyses")
        
        for analysis in analyses:
            mo = analysis.sample_id.mo_id
            sample_type = analysis.sample_id.sample_type or 'unknown'
            result = analysis.agreement_result or analysis.result or 'PENDING'
            print(f"  {analysis.name}: Sample={analysis.sample_id.name} Type={sample_type} Result={result} -> MO={mo.name} (State={mo.state})")
            
            # Fix: If analysis passed but MO coarse/fine not updated
            if result == 'PASS':
                if sample_type == 'clean_coarse' and mo.x_qc_state_coarse != 'passed':
                    mo.write({'x_qc_state_coarse': 'passed', 'x_qc_state': 'passed'})
                    print(f"    -> FIXED: Set coarse=passed for {mo.name}")
                elif sample_type == 'clean_fine' and mo.x_qc_state_fine != 'passed':
                    mo.write({'x_qc_state_fine': 'passed', 'x_qc_state': 'passed'})
                    print(f"    -> FIXED: Set fine=passed for {mo.name}")
        
        cr.commit()
        
        print("\n" + "=" * 60)
        print("ALL FIXES APPLIED SUCCESSFULLY")
        print("=" * 60)
        print("\nNow restart the Odoo service or upgrade the module from the UI.")
        print("The 'Field does not exist' error should be resolved.")

if __name__ == '__main__':
    run_fix()
