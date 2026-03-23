import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID
import logging

def fix_lab_fgr():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Target specific lab analysis
        lab_name = 'LAB/00084'
        lab = env['coal.lab.analysis'].search([('name', '=', lab_name)], limit=1)
        
        if not lab:
            print(f"Error: {lab_name} not found.")
            return

        print(f"Checking {lab.name}...")
        if lab.state != 'approved':
            print(f"  Skipping: State is {lab.state}, expected 'approved'")
            return
            
        if not (lab.agreement_result == 'PASS' or lab.result == 'PASS'):
             print(f"  Skipping: Result is {lab.result}/{lab.agreement_result}, expected PASS")
             return

        # Check if FGR exists
        mo = lab.sample_id.mo_id
        if not mo:
            print("  Skipping: No MO linked")
            return
            
        existing = env['stock.picking'].search([
            ('origin', 'like', mo.name),
            ('x_is_production_release', '=', True),
            ('move_ids.product_id', '=', lab.product_id.id),
        ])
        
        if existing:
            print(f"  FGR already exists: {existing[0].name}")
        else:
            print(f"  Creating FGR for {lab.name} (MO: {mo.name})...")
            try:
                # Call the method I recently added
                if hasattr(lab, '_action_create_fgr_picking'):
                    lab._action_create_fgr_picking()
                    print("  SUCCESS: FGR creation triggered.")
                    
                    # Verify
                    created = env['stock.picking'].search([
                        ('origin', 'like', mo.name),
                        ('x_is_production_release', '=', True),
                        ('move_ids.product_id', '=', lab.product_id.id),
                    ], limit=1)
                    if created:
                        print(f"  Verified: Created {created.name}")
                    else:
                        print("  WARNING: Method called but no FGR found?")
                else:
                    print("  ERROR: Method _action_create_fgr_picking not found on model. Did you restart Odoo?")
            except Exception as e:
                print(f"  ERROR during creation: {e}")
        
        cr.commit()

if __name__ == "__main__":
    fix_lab_fgr()
