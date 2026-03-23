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

def check_stock_ghosts():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Search for all products with these codes, including archived
        codes = ['GRADE-B-COARSE', 'GRADE-B-FINE']
        products = env['product.product'].with_context(active_test=False).search([('default_code', 'in', codes)])
        
        print(f"--- Ghost Product Search (Total {len(products)}) ---")
        for p in products:
            print(f"ID: {p.id} | Name: {p.name} | Active: {p.active} | Template: {p.product_tmpl_id.id}")
            
            # Check for Quants (Stock on Hand)
            quants = env['stock.quant'].with_context(active_test=False).search([('product_id', '=', p.id)])
            if quants:
                print(f"  -> Quants found: {len(quants)}")
                for q in quants:
                    print(f"     Location: {q.location_id.complete_name} | Qty: {q.quantity}")
            
            # Check for Moves
            moves = env['stock.move'].with_context(active_test=False).search([('product_id', '=', p.id)], limit=5)
            if moves:
                print(f"  -> Stock Moves found: {len(moves)} (showing first 5)")

if __name__ == "__main__":
    check_stock_ghosts()
