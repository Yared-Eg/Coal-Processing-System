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

def check_attributes():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        target_ids = [173, 174, 175, 176]
        print("--- Attribute Check ---")
        for tid in target_ids:
            p = env['product.product'].browse(tid)
            if p.exists():
                print(f"Product {p.display_name} (ID {p.id}):")
                print(f"  Attribute Values: {p.product_template_variant_value_ids.mapped('display_name')}")
                
                # Check for other variants of the same template
                others = env['product.product'].search([
                    ('product_tmpl_id', '=', p.product_tmpl_id.id),
                    ('id', '!=', p.id)
                ])
                print(f"  Other Variants of same Template: {others.ids}")

if __name__ == "__main__":
    check_attributes()
