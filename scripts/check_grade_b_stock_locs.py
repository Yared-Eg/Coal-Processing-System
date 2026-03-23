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

def check_stock_locations_grade_b():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        codes = ['GRADE-B-COARSE', 'GRADE-B-FINE']
        products = env['product.product'].search([('default_code', 'in', codes)])
        
        print("--- Checking Stock Locations for Grade B ---")
        for p in products:
            print(f"\nProduct: {p.display_name} (ID: {p.id})")
            
            # Find all quants, even 0
            quants = env['stock.quant'].search([('product_id', '=', p.id)])
            print(f"  Quants Count: {len(quants)}")
            for q in quants:
                print(f"    - Location: {q.location_id.complete_name} | Qty: {q.quantity}")

            # Check if there are "Ghost" quants (only visible in SQL)
            # Sometimes Odoo keeps records with 0.0 qty in stock.quant
            
if __name__ == "__main__":
    check_stock_locations_grade_b()
