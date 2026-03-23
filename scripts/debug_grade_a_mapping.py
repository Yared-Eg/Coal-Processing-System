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

def check_grade_a_coarse():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search for Grade A Coarse
        products = env['product.product'].search([
            ('name', 'ilike', 'Grade A'),
            ('name', 'ilike', 'Coarse')
        ])
        
        print("--- Grade A Coarse Product Check ---")
        for p in products:
            print(f"ID: {p.id}")
            print(f"Name: {p.name}")
            print(f"Internal Reference (default_code): '{p.default_code}'")
            print(f"Active: {p.active}")
            
            # Check if mapping would work
            p_code = (p.default_code or '').upper()
            loc_map = {
                'GRADE-A-COARSE': 'coal_operations_community.location_fgq_grade_a_coarse',
            }
            xmlid = loc_map.get(p_code)
            print(f"Expected Map Key: {p_code}")
            print(f"Mapping XML ID: {xmlid}")
            if xmlid:
                loc = env.ref(xmlid, raise_if_not_found=False)
                print(f"Mapped Location: {loc.complete_name if loc else 'NOT FOUND'}")
            
            print("-" * 50)
        
if __name__ == "__main__":
    check_grade_a_coarse()
