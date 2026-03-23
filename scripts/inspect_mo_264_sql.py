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

def inspect_mo_264_sql():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        print("Inspecting MO WH/MO/00264 moves via SQL...")
        
        # Get MO ID
        cr.execute("SELECT id FROM mrp_production WHERE name = 'WH/MO/00264'")
        mo_id = cr.fetchone()[0]
        print(f"MO ID: {mo_id}")
        
        # Check moves
        cr.execute("""
            SELECT id, product_id, production_id, raw_material_production_id, location_id, location_dest_id, quantity, product_uom_qty, state
            FROM stock_move 
            WHERE production_id = %s OR raw_material_production_id = %s
        """, (mo_id, mo_id))
        
        rows = cr.fetchall()
        print(f"Total moves found: {len(rows)}")
        for row in rows:
            print(f"Move ID: {row[0]} | ProdID: {row[2]} | RawProdID: {row[3]} | Loc: {row[4]} -> {row[5]} | Qty: {row[6]} | UOMQty: {row[7]} | State: {row[8]}")

if __name__ == "__main__":
    inspect_mo_264_sql()
