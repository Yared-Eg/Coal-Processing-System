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

def diagnose_all_duplicates():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        codes = ['GRADE-A-COARSE', 'GRADE-A-FINE', 'GRADE-B-COARSE', 'GRADE-B-FINE']
        
        print("--- Global Product Diagnosis ---")
        for code in codes:
            products = env['product.product'].with_context(active_test=False).search([('default_code', '=', code)])
            print(f"\nCode: {code} (Found {len(products)})")
            for p in products:
                t = p.product_tmpl_id
                # Check template XML ID
                data = env['ir.model.data'].search([('model', '=', 'product.template'), ('res_id', '=', t.id)])
                xml_id = f"{data.module}.{data.name}" if data else "NO XML ID"
                
                print(f"  ID: {p.id} | Template: {t.id} | Name: {t.name} | Active: {p.active} | XML ID: {xml_id}")

if __name__ == "__main__":
    diagnose_all_duplicates()
