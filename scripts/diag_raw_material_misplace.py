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

def check_raw_material_desc():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        codes = ['MAGNETITE', 'POLYMER-FLOC']
        products = env['product.product'].search([('default_code', 'in', codes)])
        
        print("--- Description/Mapping Check for Raw Materials ---")
        for p in products:
            print(f"Product: {p.name} ({p.default_code})")
            print(f"  Description for Receipts: '{p.description_pickingin}'")
            print(f"  Template Description: '{p.product_tmpl_id.description_pickingin}'")
            
            # Check why they are in Finished Goods
            quants = env['stock.quant'].search([
                ('product_id', '=', p.id),
                ('location_id.complete_name', 'ilike', 'Finished Goods')
            ])
            print(f"  Quants in Finished Goods: {len(quants)}")
            for q in quants:
                print(f"    - Location: {q.location_id.complete_name} | Qty: {q.quantity}")

if __name__ == "__main__":
    check_raw_material_desc()
