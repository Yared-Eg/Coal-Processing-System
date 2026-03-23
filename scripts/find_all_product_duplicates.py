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

def find_all_duplicates():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # SQL to find duplicate default codes
        cr.execute("""
            SELECT default_code, count(*) 
            FROM product_product 
            WHERE active=true AND default_code IS NOT NULL AND default_code != ''
            GROUP BY default_code 
            HAVING count(*) > 1
        """)
        dupes = cr.fetchall()
        
        if not dupes:
            print("No more duplicate internal references (active) found.")
            return

        print(f"--- Found {len(dupes)} Internal References with Duplicates ---")
        for code, count in dupes:
            print(f"\nReference: {code} (Count: {count})")
            products = env['product.product'].search([('default_code', '=', code)])
            for p in products:
                print(f"  ID: {p.id} | Name: {p.name} | Template ID: {p.product_tmpl_id.id}")
                # Check for BoMs
                boms = env['mrp.bom'].search([('product_tmpl_id', '=', p.product_tmpl_id.id)])
                if boms:
                    print(f"    -> Linked to BoMs: {boms.ids}")
                
if __name__ == "__main__":
    find_all_duplicates()
