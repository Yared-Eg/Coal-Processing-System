import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def bulk_fix_missing():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Approved production lab analyses that passed quality
        labs = env['coal.lab.analysis'].search([
            ('state', '=', 'approved'),
            ('analysis_category', '=', 'production'),
            ('result', '=', 'PASS')
        ])
        
        print(f"Checking {len(labs)} approved production PASS analyses...")
        
        count = 0
        for lab in labs:
            if not lab.sample_id or not lab.sample_id.mo_id:
                continue
            
            mo = lab.sample_id.mo_id
            existing = env['stock.picking'].search([
                ('origin', 'like', mo.name),
                ('x_is_production_release', '=', True),
                ('move_ids.product_id', '=', lab.product_id.id),
            ])
            
            if not existing:
                print(f"FIXING MISSING FGR: {lab.name} for MO {mo.name} / Product {lab.product_id.name}")
                try:
                    if hasattr(lab, '_action_create_fgr_picking'):
                        lab._action_create_fgr_picking()
                        count += 1
                    else:
                        print("  ERROR: Model method not found.")
                except Exception as e:
                    print(f"  ERROR creating FGR for {lab.name}: {e}")
            
        cr.commit()
        print(f"\nSuccessfully created {count} missing FGR pickings.")

if __name__ == "__main__":
    bulk_fix_missing()
