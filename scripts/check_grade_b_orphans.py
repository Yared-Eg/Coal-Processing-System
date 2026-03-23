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

def check_orphaned_products():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        target_ids = [175, 176] # The ones I thought were primary
        
        print("--- Checking External IDs for 175, 176 ---")
        for tid in target_ids:
            # Check for template
            data = env['ir.model.data'].search([('model', '=', 'product.template'), ('res_id', '=', tid)])
            if data:
                print(f"Template {tid} has XML ID: {data.module}.{data.name}")
            else:
                print(f"Template {tid} HAS NO XML ID")
                
            # Check for variant
            data_v = env['ir.model.data'].search([('model', '=', 'product.product'), ('res_id', '=', tid)])
            if data_v:
                print(f"Variant {tid} has XML ID: {data_v.module}.{data_v.name}")
            else:
                print(f"Variant {tid} HAS NO XML ID")

if __name__ == "__main__":
    check_orphaned_products()
