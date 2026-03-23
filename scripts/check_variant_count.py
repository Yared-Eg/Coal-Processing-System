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

def check_variant_count():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        target_tmpls = [173, 174, 175, 176]
        print("--- Variant Count Check ---")
        for tid in target_tmpls:
            cr.execute("SELECT id, default_code, active FROM product_product WHERE product_tmpl_id = %s", (tid,))
            variants = cr.fetchall()
            print(f"Template {tid} has {len(variants)} Variants:")
            for v in variants:
                print(f"  - ID: {v[0]} | Code: {v[1]} | Active: {v[2]}")

if __name__ == "__main__":
    check_variant_count()
