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

def force_zero_mo_264():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Target MO 264 specifically
        print("FORCING ZERO on MO WH/MO/00264...")
        
        # Get location IDs for Quarantine
        cr.execute("SELECT id FROM stock_location WHERE name ILIKE '%%Quarantine%%'")
        q_loc_ids = [row[0] for row in cr.fetchall()]
        
        # Get MO ID
        cr.execute("SELECT id FROM mrp_production WHERE name = 'WH/MO/00264'")
        mo_row = cr.fetchone()
        if not mo_row:
            print("MO WH/MO/00264 not found.")
            return
        mo_id = mo_row[0]

        # Update MO OUTPUT moves
        cr.execute("""
            UPDATE stock_move 
            SET quantity = 0, product_uom_qty = 0 
            WHERE production_id = %s
              AND location_dest_id = ANY(%s)
        """, (mo_id, q_loc_ids))
        print(f"  MO moves updated: {cr.rowcount}")
        
        # Update move lines for those moves
        cr.execute("""
            UPDATE stock_move_line 
            SET quantity = 0 
            WHERE move_id IN (SELECT id FROM stock_move WHERE production_id = %s AND location_dest_id = ANY(%s))
        """, (mo_id, q_loc_ids))
        print(f"  MO move lines updated: {cr.rowcount}")
        
        # 2. Reroute FGRs that were pulling from these Quarantine locations
        # Find the production location
        cr.execute("SELECT id FROM stock_location WHERE usage = 'production' LIMIT 1")
        prod_loc_id = cr.fetchone()[0]
        
        # Update FGR moves (origin is on picking/move, but let's use the production_id if available)
        cr.execute("""
            UPDATE stock_move 
            SET location_id = %s 
            WHERE production_id = %s
              AND location_id = ANY(%s)
        """, (prod_loc_id, mo_id, q_loc_ids))
        print(f"  FGR moves rerouted: {cr.rowcount}")
        
        cr.execute("""
            UPDATE stock_move_line 
            SET location_id = %s 
            WHERE move_id IN (SELECT id FROM stock_move WHERE production_id = %s AND location_id = ANY(%s))
        """, (prod_loc_id, mo_id, q_loc_ids))
        print(f"  FGR move lines rerouted: {cr.rowcount}")

        cr.commit()
        print("Done.")

if __name__ == "__main__":
    force_zero_mo_264()
