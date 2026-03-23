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

def final_product_cleanup():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Check DISPOSE usage in BoM 31
        # ID 205 vs 206
        bom31 = env['mrp.bom'].browse(31)
        used_dispose_id = None
        if bom31.exists():
            for bp in bom31.byproduct_ids:
                if bp.product_id.default_code == 'DISPOSE':
                    used_dispose_id = bp.product_id.id
                    print(f"BoM 31 uses DISPOSE ID: {used_dispose_id}")

        # 2. Cleanup DISPOSE duplicates
        if used_dispose_id:
            other_id = 206 if used_dispose_id == 205 else 205
            p_other = env['product.product'].browse(other_id)
            if p_other.exists():
                print(f"Deleting duplicate DISPOSE ID: {other_id}")
                t_other = p_other.product_tmpl_id
                p_other.unlink()
                if t_other.exists():
                    t_other.unlink()

        # 3. Final verification of Grade B
        gb_products = env['product.product'].search([('default_code', 'ilike', 'GRADE-B')])
        print(f"\nRemaining Grade B Products: {[ (p.id, p.default_code) for p in gb_products]}")
        
        cr.commit()
        print("\n--- Final Cleanup Complete ---")

if __name__ == "__main__":
    final_product_cleanup()
