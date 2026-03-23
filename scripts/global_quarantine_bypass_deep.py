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

def global_quarantine_bypass_deep():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Find ALL locations that are Quarantine or children of Quarantine
        all_q_locs = env['stock.location'].search([('complete_name', 'ilike', 'Quarantine')])
        q_loc_ids = all_q_locs.ids
        print(f"Found {len(q_loc_ids)} Quarantine-related locations: {q_loc_ids}")

        production_loc = env.ref('stock.stock_location_production', raise_if_not_found=False)
        if not production_loc:
            production_loc = env['stock.location'].search([('usage', '=', 'production')], limit=1)

        # 2. MO moves to ANY Quarantine location MUST be 0.0 globally
        print("Cleaning MO -> Deep Quarantine history...")
        cr.execute("""
            UPDATE stock_move 
            SET quantity = 0, product_uom_qty = 0 
            WHERE location_dest_id = ANY(%s)
              AND (production_id IS NOT NULL OR origin LIKE 'WH/MO/%%')
              AND state = 'done'
        """, (q_loc_ids,))
        print(f"  Moves updated: {cr.rowcount}")

        cr.execute("""
            UPDATE stock_move_line 
            SET quantity = 0 
            WHERE location_dest_id = ANY(%s)
              AND state = 'done'
              AND (production_id IS NOT NULL OR move_id IN (SELECT id FROM stock_move WHERE origin LIKE 'WH/MO/%%'))
        """, (q_loc_ids,))
        print(f"  Move Lines updated: {cr.rowcount}")

        # 3. Any transfer pulling FROM ANY Quarantine MUST pull FROM Production
        print("Bypassing Deep Quarantine source for all transfers...")
        cr.execute("""
            UPDATE stock_move 
            SET location_id = %s 
            WHERE location_id = ANY(%s)
              AND state = 'done'
        """, (production_loc.id, q_loc_ids))
        print(f"  Transfer Moves rerouted: {cr.rowcount}")

        cr.execute("""
            UPDATE stock_move_line 
            SET location_id = %s 
            WHERE location_id = ANY(%s)
              AND state = 'done'
        """, (production_loc.id, q_loc_ids))
        print(f"  Transfer Move Lines rerouted: {cr.rowcount}")

        cr.commit()
        print("\nGlobal bypass (Deep) applied. All Quarantine children are zeroed/bypassed.")

if __name__ == "__main__":
    global_quarantine_bypass_deep()
