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

def fix_quarantine_blindspot():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Zero out ANY 'done' move that ends in Quarantine
        print("Zeroing out all moves destined for Quarantine...")
        cr.execute("""
            UPDATE stock_move 
            SET quantity = 0, product_uom_qty = 0 
            WHERE location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%' OR complete_name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """)
        print(f"  Moves updated: {cr.rowcount}")

        cr.execute("""
            UPDATE stock_move_line 
            SET quantity = 0 
            WHERE location_dest_id IN (SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%' OR complete_name ILIKE '%%Quarantine%%')
              AND state = 'done'
        """)
        print(f"  Move Lines updated: {cr.rowcount}")

        cr.commit()
        print("\nCleanup complete.")

if __name__ == "__main__":
    fix_quarantine_blindspot()
