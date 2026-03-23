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

def check_product_details():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        p = env['product.product'].browse(173) # Grade A Coarse
        if p.exists():
            print(f"Product: {p.name}")
            print(f"Code: {p.default_code}")
            print(f"Category: {p.categ_id.complete_name}")
            print(f"Routes: {[r.name for r in p.route_ids]}")
            print(f"Tracking: {p.tracking}")
            print(f"Type: {p.detailed_type}")
            
if __name__ == "__main__":
    check_product_details()
