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

def inspect_null_code_prods():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # SQL to find all products with 'Grade B' in name but NO code
        cr.execute("""
            SELECT p.id, t.name, p.active 
            FROM product_product p 
            JOIN product_template t ON p.product_tmpl_id = t.id 
            WHERE t.name ILIKE '%Grade B%' AND (p.default_code IS NULL OR p.default_code = '')
        """)
        rows = cr.fetchall()
        print(f"--- Grade B Products without Code ({len(rows)}) ---")
        for r in rows:
            print(f"ID: {r[0]} | Name: {r[1]} | Active: {r[2]}")

if __name__ == "__main__":
    inspect_null_code_prods()
