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

def check_move_history():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        codes = ['GRADE-B-COARSE', 'GRADE-B-FINE']
        products = env['product.product'].search([('default_code', 'in', codes)])
        
        print("--- Move History (Locations Visited) ---")
        for p in products:
            print(f"\nProduct: {p.display_name}")
            moves = env['stock.move'].search([('product_id', '=', p.id)])
            locations = set()
            for m in moves:
                locations.add(m.location_id.complete_name)
                locations.add(m.location_dest_id.complete_name)
            
            print(f"  Touched {len(locations)} Locations:")
            for loc in sorted(list(locations)):
                print(f"    - {loc}")
                
if __name__ == "__main__":
    check_move_history()
