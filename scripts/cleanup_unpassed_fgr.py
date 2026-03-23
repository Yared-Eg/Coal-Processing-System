import os
import sys

# Add Odoo to path - absolute search for odoo-bin
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID

def cleanup():
    # 1. Setup Environment
    db_name = "Coal_pro" # Based on previous context
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        print("\n--- Cleaning up Unpassed Finished Goods Receipts ---")
        
        # 1. Target custom model: coal.finished.receipt
        fgr_model = env['coal.finished.receipt']
        unpassed_fgrs = fgr_model.search([
            ('qc_state', 'not in', ['passed', 'override']),
            ('state', '!=', 'done')
        ])
        
        print(f"Found {len(unpassed_fgrs)} records in coal.finished.receipt to delete.")
        for fgr in unpassed_fgrs:
            print(f"Deleting FGR: {fgr.name} (QC Status: {fgr.qc_state})")
            fgr.unlink()
            
        # 2. Target stock.picking (WH/FGR/XXXXX)
        picking_model = env['stock.picking']
        unpassed_pickings = picking_model.search([
            ('x_is_production_release', '=', True),
            ('state', 'not in', ['done', 'cancel'])
        ])
        
        # Filter pickings by checking associated lot status
        to_delete = []
        for p in unpassed_pickings:
            # Check associated lots
            lots = p.move_line_ids.mapped('lot_id')
            if not lots or all(lot.quality_state not in ['passed', 'override'] for lot in lots):
                to_delete.append(p)
        
        print(f"Found {len(to_delete)} FGR Pickings to cancel/delete.")
        for p in to_delete:
            print(f"Processing Picking: {p.name} (Internal state: {p.state})")
            try:
                p.action_cancel()
                p.unlink()
                print(f"Successfully deleted {p.name}")
            except Exception as e:
                print(f"Could not delete {p.name}: {e}. (Likely has dependencies, keeping canceled)")

        cr.commit()
        print("\n--- Cleanup Finished ---")

if __name__ == "__main__":
    cleanup()
