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

def super_dump_products():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Broad SQL dump of all products where name or code has Grade B
        print("--- SUPER DUMP ---")
        cr.execute("""
            SELECT p.id, p.default_code, p.active, p.product_tmpl_id
            FROM product_product p
        """)
        all_p = cr.fetchall()
        
        target_ids = []
        for pid, code, active, tid in all_p:
            # We can't use ILIKE on template name easily here, so we browse
            p_obj = env['product.product'].with_context(active_test=False).browse(pid)
            if 'Grade B' in p_obj.name or (code and 'GRADE-B' in code):
                print(f"ID: {pid} | Code: {code} | Active: {active} | Name: {p_obj.name}")
                target_ids.append(pid)

        # 2. Check for any record that might be in Category "Coal (Finished Goods)" but has no code
        cat = env['product.category'].search([('name', '=', 'Coal (Finished Goods)')], limit=1)
        if cat:
            print(f"\n--- Products in category '{cat.name}' ---")
            prods = env['product.product'].with_context(active_test=False).search([('categ_id', '=', cat.id)])
            for p in prods:
                print(f"ID: {p.id} | Code: {p.default_code} | Name: {p.name} | Active: {p.active}")

if __name__ == "__main__":
    super_dump_products()
