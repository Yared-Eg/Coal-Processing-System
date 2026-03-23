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

def delete_zero_quants():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Clear all quants for Grade B
        codes = ['GRADE-B-COARSE', 'GRADE-B-FINE']
        products = env['product.product'].search([('default_code', 'in', codes)])
        
        print(f"--- Cleaning Quants for Grade B ---")
        for p in products:
            quants = env['stock.quant'].with_context(active_test=False).search([('product_id', '=', p.id)])
            if quants:
                print(f"  Deleting {len(quants)} quants for {p.default_code}")
                quants.unlink()

        # 2. SQL check for any other product in "Coal (Finished Goods)" category with same name
        # Force rename the legacy product to be sure it's not the culprit
        legacy = env['product.template'].search([('name', '=', 'Legacy - Clean Coal Grade B (Recovered)')], limit=1)
        if legacy:
             legacy.write({'name': 'ARCHIVED GRADE B - DO NOT USE'})
             print("  Renamed Legacy B to avoid confusion.")

        cr.commit()
        print("\n--- Cleanup Complete ---")

if __name__ == "__main__":
    delete_zero_quants()
