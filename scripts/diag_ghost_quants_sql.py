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

def check_ghost_quants_sql():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        # Check stock_quant for any record that might be hidden from ORM
        cr.execute("""
            SELECT q.id, q.product_id, q.location_id, q.quantity, p.default_code, p.active
            FROM stock_quant q
            LEFT JOIN product_product p ON q.product_id = p.id
            WHERE p.default_code ILIKE '%GRADE-B%' OR p.id IS NULL
        """)
        quants = cr.fetchall()
        print(f"--- All Potential Quants ({len(quants)}) ---")
        for q in quants:
            print(f"  QuantID: {q[0]} | ProdID: {q[1]} | LocID: {q[2]} | Qty: {q[3]} | Code: {q[4]} | Active: {q[5]}")

        # Check product_product for anything with the same name but different ID
        cr.execute("""
            SELECT id, default_code, active, product_tmpl_id
            FROM product_product
            WHERE default_code IS NULL OR default_code = ''
        """)
        nulls = cr.fetchall()
        print(f"\n--- Products with NULL Code ({len(nulls)}) ---")
        # (Just checking if any Grade B is there without code)

if __name__ == "__main__":
    check_ghost_quants_sql()
