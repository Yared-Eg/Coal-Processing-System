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

def deep_stock_cleanup():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. IDENTIFY ALL QUARANTINE LOCATIONS
        # We need to target any stock sitting in 'Quarantine' locations for MOs that haven't been weighed.
        quarantine_locs = env['stock.location'].search([('name', 'ilike', 'Quarantine')])
        q_loc_ids = quarantine_locs.ids
        
        print(f"Cleaning ghost stock from {len(q_loc_ids)} Quarantine locations...")
        
        # 2. FIND MOs THAT ARE NOT WEIGHED
        unweighed_mos = env['mrp.production'].search([
            ('state', 'not in', ['draft', 'cancel', 'done']),
            ('x_coarse_weighed', '=', False)
        ])
        unweighed_mo_ids = unweighed_mos.ids
        
        if unweighed_mo_ids:
            print(f"Targeting {len(unweighed_mo_ids)} unweighed MOs...")
            
            # A. ZERO OUT PENDING MOVES (QUANTITY and PRODUCT_UOM_QTY)
            # This kills the "expected" stock in move history
            cr.execute("""
                UPDATE stock_move 
                SET quantity = 0, product_uom_qty = 0 
                WHERE production_id = ANY(%s) 
                  AND location_dest_id = ANY(%s)
                  AND state NOT IN ('done', 'cancel')
            """, (unweighed_mo_ids, q_loc_ids))
            
            # B. ZERO OUT MOVE LINES (This is what Stock Reports usually read)
            cr.execute("""
                UPDATE stock_move_line 
                SET quantity = 0 
                WHERE production_id = ANY(%s) 
                  AND location_dest_id = ANY(%s)
                  AND state NOT IN ('done', 'cancel')
            """, (unweighed_mo_ids, q_loc_ids))

            # C. UNLINK ANY PLANNED STOCK QUANTS THAT MIGHT HAVE BEEN STAGED
            # If Odoo 19 has created "ghost" quants in these locations for these active MOs
            cr.execute("""
                DELETE FROM stock_quant 
                WHERE location_id = ANY(%s) 
                  AND quantity = 0
            """, (q_loc_ids,))

        # 3. GLOBAL GHOST QUANT CLEANUP (FOR DONE PRODUCTS IF NEEDED)
        # Delete any quants where quantity is 0 to clean up the report UI
        cr.execute("DELETE FROM stock_quant WHERE quantity = 0")
        
        cr.commit()
        print("\nSUCCESS: Move history and Stock reports updated to show ZERO for unweighed products.")

if __name__ == "__main__":
    deep_stock_cleanup()
