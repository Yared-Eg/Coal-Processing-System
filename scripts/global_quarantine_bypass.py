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

def global_quarantine_bypass():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        production_loc = env.ref('stock.stock_location_production', raise_if_not_found=False)
        if not production_loc:
            production_loc = env['stock.location'].search([('usage', '=', 'production')], limit=1)

        # 1. MO moves to Quarantine MUST be 0.0 globally
        print("Cleaning MO -> Quarantine history...")
        cr.execute("""
            UPDATE stock_move 
            SET quantity = 0, product_uom_qty = 0 
            WHERE location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """)
        cr.execute("""
            UPDATE stock_move_line 
            SET quantity = 0 
            WHERE location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """)

        # 2. FGR / Transfer moves pulling FROM Quarantine MUST pull FROM Production instead
        # This prevents negative stock in Quarantine
        print("Bypassing Quarantine source for all transfers...")
        cr.execute("""
            UPDATE stock_move 
            SET location_id = %s 
            WHERE location_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """, (production_loc.id,))
        cr.execute("""
            UPDATE stock_move_line 
            SET location_id = %s 
            WHERE location_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """, (production_loc.id,))

        cr.commit()
        print("\nGlobal bypass applied. Quarantine locations are now physically bypassed in history.")

if __name__ == "__main__":
    global_quarantine_bypass()
