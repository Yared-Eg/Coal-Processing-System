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

def check_dependencies():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        target_ids = [175, 218, 176, 219]
        
        for pid in target_ids:
            p = env['product.product'].browse(pid)
            print(f"Checking ID {pid} ({p.default_code})...")
            
            # 1. BoM Head
            boms = env['mrp.bom'].search([('product_id', '=', pid)])
            boms_tmpl = env['mrp.bom'].search([('product_tmpl_id', '=', p.product_tmpl_id.id), ('product_id', '=', False)])
            
            # 2. BoM Lines (as component)
            bom_lines = env['mrp.bom.line'].search([('product_id', '=', pid)])
            
            # 3. Sale Order Lines
            sol = env['sale.order.line'].search([('product_id', '=', pid)])
            
            # 4. Purchase Order Lines
            pol = env['purchase.order.line'].search([('product_id', '=', pid)])
            
            # 5. Inventory Adjustments (historical)
            # Already checked stock moves in previous script, which covers adjustments too
            
            print(f"  BoMs (Direct): {len(boms)}")
            print(f"  BoMs (Template): {len(boms_tmpl)}")
            print(f"  BoM Lines: {len(bom_lines)}")
            print(f"  Sale Order Lines: {len(sol)}")
            print(f"  Purchase Order Lines: {len(pol)}")
            
            if boms:
                for b in boms:
                    print(f"    - BoM ID: {b.id} | Reference: {b.code or b.display_name}")
            if boms_tmpl:
                for b in boms_tmpl:
                    print(f"    - BoM (T) ID: {b.id} | Reference: {b.code or b.display_name}")
            
            print("-" * 50)

if __name__ == "__main__":
    check_dependencies()
