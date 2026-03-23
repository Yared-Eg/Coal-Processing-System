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

def diagnose_duplicates():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        target_ids = [175, 218, 176, 219]
        
        print("--- Detailed Diagnosis of Grade B Product Duplicates ---")
        for pid in target_ids:
            p = env['product.product'].browse(pid)
            if not p.exists():
                print(f"ID {pid} does not exist.")
                continue
                
            t = p.product_tmpl_id
            print(f"Product Variant ID: {p.id}")
            print(f"  Internal Reference: {p.default_code}")
            print(f"  Template ID: {t.id}")
            print(f"  Template Name: {t.name}")
            
            # Check BoMs linked to this template
            boms = env['mrp.bom'].search([('product_tmpl_id', '=', t.id)])
            print(f"  BoMs linked to Template ({t.id}): {len(boms)}")
            for b in boms:
                print(f"    - BoM ID {b.id}: {b.display_name} (Code: {b.code})")

            # Check if Template has other variants
            variants = env['product.product'].search([('product_tmpl_id', '=', t.id)])
            print(f"  Total Variants for this Template: {len(variants)} (IDs: {variants.ids})")
            
            print("-" * 60)

if __name__ == "__main__":
    diagnose_duplicates()
