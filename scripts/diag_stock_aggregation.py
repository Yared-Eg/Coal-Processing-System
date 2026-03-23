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

def check_stock_aggregation():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Product IDs
        p_coarse = env['product.product'].browse(175)
        p_fine = env['product.product'].browse(176)
        
        print("--- Stock Aggregation Analysis ---")
        
        for p in [p_coarse, p_fine]:
            print(f"\nProduct: {p.display_name} (ID: {p.id})")
            
            # Check for any stock moves (including 0 qty) 
            # In Odoo, stock.quant usually is deleted if qty=0. 
            # But the report might show locations that HAD moves.
            
            cr.execute("""
                SELECT DISTINCT location_id 
                FROM stock_move_line 
                WHERE product_id = %s
                UNION
                SELECT DISTINCT location_dest_id 
                FROM stock_move_line 
                WHERE product_id = %s
            """, (p.id, p.id))
            loc_ids = [r[0] for r in cr.fetchall()]
            
            print(f"  Moves touched {len(loc_ids)} locations:")
            for lid in loc_ids:
                loc = env['stock.location'].browse(lid)
                print(f"    - {loc.complete_name}")

if __name__ == "__main__":
    check_stock_aggregation()
