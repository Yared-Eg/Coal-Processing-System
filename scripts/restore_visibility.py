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

def restore_planned_visibility():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        mo = env['mrp.production'].search([('name', '=', 'WH/MO/00265')], limit=1)
        if not mo:
            print("MO not found.")
            return
            
        print(f"Restoring visibility for {mo.name}...")
        
        # 1. Restore Coarse Planned Qty (taken from MO's product_qty)
        cr.execute("""
            UPDATE stock_move 
            SET product_uom_qty = %s 
            WHERE production_id = %s 
              AND product_id = %s
        """, (mo.product_qty, mo.id, mo.product_id.id))
        print(f"  Coarse planned qty restored to {mo.product_qty}")

        # 2. Restore Fine Planned Qty (default 1.0 or similar if it's a by-product)
        # For now let's use 1.0 if it was 0.
        fine_product = env['product.product'].search([('default_code', '=', 'GRADE-A-FINE')], limit=1)
        if fine_product:
            cr.execute("""
                UPDATE stock_move 
                SET product_uom_qty = 1.0 
                WHERE (production_id = %s OR raw_material_production_id = %s)
                  AND product_id = %s
            """, (mo.id, mo.id, fine_product.id))
            print(f"  Fine planned qty restored to 1.0")

        cr.commit()
        print("Done.")

if __name__ == "__main__":
    restore_planned_visibility()
