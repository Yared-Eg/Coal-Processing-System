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

def check_grade_a_bom():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Product ID 173 is Grade A Coarse
        p = env['product.product'].browse(173)
        print(f"Checking BoMs for {p.name} (ID: {p.id})...")
        
        boms = env['mrp.bom'].search([
            '|',
            ('product_id', '=', p.id),
            ('product_tmpl_id', '=', p.product_tmpl_id.id)
        ])
        
        print(f"Found {len(boms)} BoMs.")
        for b in boms:
            print(f"  BoM ID: {b.id} | Reference: {b.code or b.display_name}")
            print(f"  Type: {b.type}")
            print(f"  Active: {b.active}")
            
if __name__ == "__main__":
    check_grade_a_bom()
