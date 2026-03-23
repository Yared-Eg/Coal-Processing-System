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

def find_orphaned_variants():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        # Check product_product for anything with NO template
        cr.execute("SELECT id, default_code, product_tmpl_id FROM product_product WHERE product_tmpl_id IS NULL")
        orphans = cr.fetchall()
        print(f"--- Orphaned Variants ({len(orphans)}) ---")
        for o in orphans:
             print(f"  ID: {o[0]} | Code: {o[1]} | Tmpl: {o[2]}")

        # Check for products that might have been renamed or have duplicate codes in SQL
        cr.execute("SELECT default_code, count(*) FROM product_product GROUP BY default_code HAVING count(*) > 1")
        dupe_codes = cr.fetchall()
        print(f"\n--- Duplicate Codes in SQL ({len(dupe_codes)}) ---")
        for dc in dupe_codes:
             print(f"  Code: {dc[0]} | Count: {dc[1]}")

if __name__ == "__main__":
    find_orphaned_variants()
