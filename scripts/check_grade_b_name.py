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

def check_grade_b_by_name():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search by name purely, including archived
        products = env['product.product'].with_context(active_test=False).search([
            ('name', 'ilike', 'Grade B')
        ])
        
        print(f"--- All Products containing 'Grade B' ({len(products)}) ---")
        for p in products:
            print(f"ID: {p.id} | Name: {p.name} | Code: {p.default_code} | Active: {p.active} | Tmpl: {p.product_tmpl_id.id}")
            
if __name__ == "__main__":
    check_grade_b_by_name()
