import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def fix_history_refined():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Target MO Output Moves (Production -> Quarantine)
        # We set these to ZERO MT.
        cr.execute("""
            UPDATE stock_move 
            SET quantity = 0, product_uom_qty = 0 
            WHERE production_id IS NOT NULL 
              AND location_id IN (SELECT id FROM stock_location WHERE usage = 'production')
              AND location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%Quarantine%')
              AND state = 'done'
        """)
        
        cr.execute("""
            UPDATE stock_move_line 
            SET quantity = 0 
            WHERE production_id IS NOT NULL 
              AND location_id IN (SELECT id FROM stock_location WHERE usage = 'production')
              AND location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%Quarantine%')
              AND state = 'done'
        """)

        # 2. REVERT FGR REROUTING
        # FGRs should stay as Quarantine -> Stock.
        # I previously moved them to Production -> Stock. I must move them back.
        
        # We find the FGRs (Production Release pickings)
        fgr_pickings = env['stock.picking'].search([('x_is_production_release', '=', True), ('state', '=', 'done')])
        
        for pick in fgr_pickings:
            for move in pick.move_ids:
                # Find the correct quarantine location for this product
                mo = pick.production_id
                if not mo:
                    continue
                
                # Use the logic from the model to find the intended quarantine source
                target_q = mo._get_coal_output_location(move.product_id)
                if target_q:
                    print(f"Restoring FGR Move: {pick.name} | {move.product_id.name} Source -> {target_q.display_name}")
                    cr.execute("UPDATE stock_move SET location_id = %s WHERE id = %s", (target_q.id, move.id))
                    cr.execute("UPDATE stock_move_line SET location_id = %s WHERE move_id = %s", (target_q.id, move.id))

        cr.commit()
        print("\nSUCCESS: Redefined history. MOs are 0 MT. FGRs are back to Quarantine -> Stock.")

if __name__ == "__main__":
    fix_history_refined()
