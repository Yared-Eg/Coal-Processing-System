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

def finalize_clean_stock():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        production_loc = env.ref('stock.stock_location_production', raise_if_not_found=False)
        if not production_loc:
            production_loc = env['stock.location'].search([('usage', '=', 'production')], limit=1)

        # 1. MO moves to Quarantine MUST be 0.0
        print("Forcing all MO -> Quarantine moves to 0.0 MT...")
        cr.execute("""
            UPDATE stock_move 
            SET quantity = 0, product_uom_qty = 0 
            WHERE location_id = %s 
              AND location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """, (production_loc.id,))
        
        cr.execute("""
            UPDATE stock_move_line 
            SET quantity = 0 
            WHERE location_id = %s 
              AND location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """, (production_loc.id,))

        # 2. FGR moves MUST pull from Production directly to avoid negative Quarantine
        print("Rerouting FGR moves to pull from Production (to keep Quarantine at 0.0)...")
        fgrs = env['stock.picking'].search([('x_is_production_release', '=', True), ('state', '=', 'done')])
        for pick in fgrs:
            for move in pick.move_ids:
                if move.location_id.usage != 'production':
                    print(f"  Updating FGR {pick.name} source to Production")
                    cr.execute("UPDATE stock_move SET location_id = %s WHERE id = %s", (production_loc.id, move.id))
                    cr.execute("UPDATE stock_move_line SET location_id = %s WHERE move_id = %s", (production_loc.id, move.id))

        cr.commit()
        print("\nHistory adjusted. Now resyncing quants...")

if __name__ == "__main__":
    finalize_clean_stock()
