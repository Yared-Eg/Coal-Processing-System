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

def diag_mo_265_full():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        mo = env['mrp.production'].search([('name', '=', 'WH/MO/00265')], limit=1)
        if not mo:
            return
            
        print(f"MO: {mo.name} | State: {mo.state}")
        for move in mo.move_finished_ids | mo.move_byproduct_ids:
            print(f"Product: {move.product_id.display_name}")
            print(f"  Planned (product_uom_qty): {move.product_uom_qty}")
            print(f"  Done (quantity): {move.quantity}")
            print(f"  Dest: {move.location_dest_id.display_name}")

if __name__ == "__main__":
    diag_mo_265_full()
