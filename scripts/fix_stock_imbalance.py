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

def fix_stock_imbalance():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Broadly find all negative quants in internal locations
        neg_quants = env['stock.quant'].search([
            ('quantity', '<', 0),
            ('location_id.usage', '=', 'internal')
        ])
        
        print(f"--- Fixing {len(neg_quants)} Negative Quants ---")
        for q in neg_quants:
            print(f"  Fixing negative qty {q.quantity} for {q.product_id.display_name} at {q.location_id.complete_name}")
            # The safest way to fix a negative quant caused by orphan moves is to delete the quant or set it to 0
            # Since these are internal negative quants from wiped data mismatch, we set to 0.
            q.unlink() # Or q.write({'quantity': 0})
            print(f"    -> Deleted.")

        # 2. Specifically check Grade A Coarse
        product = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
        if product:
             quants = env['stock.quant'].search([('product_id', '=', product.id)])
             print(f"\nRemaining Quants for {product.name}:")
             for q in quants:
                 print(f"  {q.location_id.complete_name}: {q.quantity}")

        cr.commit()
        print("\n--- Stock Synchronization Complete ---")

if __name__ == "__main__":
    fix_stock_imbalance()
