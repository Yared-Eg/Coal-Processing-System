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

def diagnose_all_grade_b():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Broad Product Search
        products = env['product.product'].search([
            '|', 
            ('default_code', 'ilike', 'GRADE-B'),
            ('name', 'ilike', 'Grade B')
        ])
        
        print(f"--- All Grade B Products ({len(products)}) ---")
        for p in products:
            print(f"Product ID: {p.id} | Code: {p.default_code} | Name: {p.name} | Template ID: {p.product_tmpl_id.id} | Active: {p.active}")
        
        # 2. Broad BoM Search
        boms = env['mrp.bom'].search([('display_name', 'ilike', 'Grade B')])
        print(f"\n--- All Grade B BoMs ({len(boms)}) ---")
        for b in boms:
            print(f"BoM ID: {b.id} | Name: {b.display_name} | Product: {b.product_id.display_name if b.product_id else 'All Variants'} | Template: {b.product_tmpl_id.name} (ID: {b.product_tmpl_id.id})")
            
        # 3. Check for specific variants 218, 219 references in code if any
        # (Usually not applicable for data cleanup)
        
        print("\n--- Recommendation ---")
        # Identify the oldest ones as primary if they have BoMs
        # 175 (Coarse) and 176 (Fine) appear to be the original set.
        # 218 and 219 appear to be duplicates.

if __name__ == "__main__":
    diagnose_all_grade_b()
