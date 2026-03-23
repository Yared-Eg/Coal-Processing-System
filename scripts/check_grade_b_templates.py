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

def check_grade_b_templates():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search templates by name roughly, including archived
        templates = env['product.template'].with_context(active_test=False).search([
            ('name', 'ilike', 'Grade B')
        ])
        
        print(f"--- All Templates containing 'Grade B' ({len(templates)}) ---")
        for t in templates:
            print(f"ID: {t.id} | Name: {t.name} | Code: {t.default_code} | Active: {t.active}")
            for v in t.product_variant_ids:
                print(f"  -> Variant ID: {v.id} | Code: {v.default_code} | Active: {v.active}")

if __name__ == "__main__":
    check_grade_b_templates()
