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

def final_ghost_diagnosis():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Category search
        cat = env['product.category'].search([('name', '=', 'Coal (Finished Goods)')], limit=1)
        print(f"--- Investigating Category: {cat.name} (ID: {cat.id}) ---")
        
        prods = env['product.product'].with_context(active_test=False).search([('categ_id', '=', cat.id)])
        print(f"Found {len(prods)} products in this category (including archived):")
        for p in prods:
            print(f"  ID: {p.id} | Code: '{p.default_code}' | Name: '{p.name}' | Active: {p.active}")

        # 2. Check for any product that has the same name but NO internal reference
        # (This is a common cause for 'invisible' duplicates)
        prods_no_code = env['product.product'].with_context(active_test=False).search([
            ('name', 'ilike', 'Grade B'),
            ('default_code', '=', False)
        ])
        if prods_no_code:
            print(f"\nFound {len(prods_no_code)} Grade B products with NO code:")
            for p in prods_no_code:
                print(f"  ID: {p.id} | Name: '{p.name}' | Active: {p.active} | Category: {p.categ_id.name}")

if __name__ == "__main__":
    final_ghost_diagnosis()
