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

def check_b_products():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        products = env['product.product'].search([('default_code', 'ilike', 'GRADE-B')])
        print(f"--- Grade B Products ({len(products)}) ---")
        for p in products:
            print(f"ID: {p.id} | Code: {p.default_code} | Name: {p.name} | Active: {p.active}")
            
if __name__ == "__main__":
    check_b_products()
