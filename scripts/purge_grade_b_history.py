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

def total_purge_grade_b_history():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        # 1. Product IDs to clean (Grade B)
        cr.execute("SELECT id FROM product_product WHERE default_code IN ('GRADE-B-COARSE', 'GRADE-B-FINE')")
        pids = [r[0] for r in cr.fetchall()]
        
        if not pids:
             print("No Grade B products found.")
             return

        pid_tuple = tuple(pids)
        print(f"Purging history for products: {pid_tuple}")
        
        # 2. Delete Moves and Quants via SQL (DANGEROUS but effective for ghost cleaning)
        cr.execute("DELETE FROM stock_quant WHERE product_id IN %s", (pid_tuple,))
        print(f"  Deleted {cr.rowcount} quants.")
        
        cr.execute("DELETE FROM stock_move_line WHERE product_id IN %s", (pid_tuple,))
        print(f"  Deleted {cr.rowcount} move lines.")
        
        cr.execute("DELETE FROM stock_move WHERE product_id IN %s", (pid_tuple,))
        print(f"  Deleted {cr.rowcount} moves.")

        # 3. Rename any product template that has "Grade B" in the name but isn't 175/176
        cr.execute("UPDATE product_template SET name = 'DELETED: ' || name, active=false WHERE name ILIKE '%Grade B%' AND id NOT IN (175, 176)")
        print(f"  Handled {cr.rowcount} potential name-duplicates in templates.")

        cr.commit()
        print("\n--- History Purged ---")

if __name__ == "__main__":
    total_purge_grade_b_history()
