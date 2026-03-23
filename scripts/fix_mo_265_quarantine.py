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

def fix_mo_265_quarantine():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        mo = env['mrp.production'].search([('name', '=', 'WH/MO/00265')], limit=1)
        if not mo:
            print("MO not found.")
            return
            
        print(f"Fixing MO {mo.name}...")
        
        # We need to set 'quantity' (Done) to match 'product_uom_qty' (Planned) for Quarantine moves
        for move in mo.move_finished_ids | mo.move_byproduct_ids:
            if 'Quarantine' in (move.location_dest_id.display_name or ''):
                planned = move.product_uom_qty
                if planned > 0:
                    print(f"  Setting {move.product_id.display_name} to {planned} MT in Quarantine")
                    cr.execute("UPDATE stock_move SET quantity = %s, picked = true WHERE id = %s", (planned, move.id))
                    cr.execute("UPDATE stock_move_line SET quantity = %s, picked = true WHERE move_id = %s", (planned, move.id))
        
        cr.commit()
        print("Syncing stock quants...")
        # Recalculate quants to reflect these weights in Quarantine
        env['stock.quant']._resync_quants()
        print("Done.")

if __name__ == "__main__":
    fix_mo_265_quarantine()
