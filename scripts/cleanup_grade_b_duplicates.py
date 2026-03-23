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

def cleanup_grade_b_duplicates():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Products to delete (The high-ID duplicates)
        to_delete_variant_ids = [218, 219]
        
        print("--- Cleaning up Grade B Duplicates ---")
        
        for pid in to_delete_variant_ids:
            p = env['product.product'].browse(pid)
            if not p.exists():
                print(f"Product variant {pid} already gone.")
                continue
                
            t = p.product_tmpl_id
            p_code = p.default_code
            p_name = p.name
            
            print(f"Deleting duplicate: {p_name} ({p_code})...")
            
            try:
                # 1. Archive first to be safe
                p.action_archive()
                t.action_archive()
                
                # 2. Unlink
                # We need to unlink variant first then template
                p.unlink()
                if t.exists():
                    t.unlink()
                print(f"  -> Successfully deleted {p_code}")
            except Exception as e:
                print(f"  -> Failed to delete via ORM: {e}. Forcing SQL cleanup...")
                # SQL fallback
                cr.execute("DELETE FROM product_product WHERE id = %s", (pid,))
                cr.execute("DELETE FROM product_template WHERE id = %s", (t.id,))
                print(f"  -> Deleted {p_code} via SQL")

        # 3. Double check BoM 31 byproducts
        bom31 = env['mrp.bom'].browse(31)
        if bom31.exists():
            print(f"\nBoM 31 ({bom31.display_name}) Byproducts:")
            for bp in bom31.byproduct_ids:
                print(f"  - {bp.product_id.display_name} (Qty: {bp.product_qty})")
        
        cr.commit()
        print("\n--- Cleanup Complete! ---")

if __name__ == "__main__":
    cleanup_grade_b_duplicates()
