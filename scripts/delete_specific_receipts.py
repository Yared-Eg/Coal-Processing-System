import sys
import os

# Add Odoo server paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server\odoo\addons')

import odoo
import odoo.tools.config
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONF_PATH = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'

TARGET_PICKINGS = [
    'WH/IN/00007',
    'WH/IN/00041',
    'WH/IN/00042',
    'WH/IN/00055',
    'WH/IN/00062'
]

def delete_records():
    odoo.tools.config.parse_config(['-c', CONF_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        print("--- Starting Specific Deletion (SQL Mode) ---")
        
        # 0. Get the IDs of the pickings we want to delete
        cr.execute("SELECT id, name FROM stock_picking WHERE name IN %s", (tuple(TARGET_PICKINGS),))
        pickings_to_del = cr.fetchall()
        
        if not pickings_to_del:
            print("No pickings found with the given names.")
            return

        lot_ids = []
        
        for picking_id, picking_name in pickings_to_del:
            print(f"Processing {picking_name} (ID: {picking_id})...")
            
            # 1. Collect Lot IDs before unlinking anything
            cr.execute("SELECT lot_id FROM stock_move_line WHERE picking_id = %s", (picking_id,))
            lots_found = [r[0] for r in cr.fetchall() if r[0]]
            lot_ids.extend(lots_found)
            
            # 2. Delete linked Coal Samples (via SQL to avoid ORM triggers)
            cr.execute("DELETE FROM coal_sample WHERE picking_id = %s", (picking_id,))
            print(f"  Deleted samples for {picking_name}")
            
            # 3. Delete Move Lines, Moves, and Picking via SQL
            cr.execute("DELETE FROM stock_move_line WHERE picking_id = %s", (picking_id,))
            cr.execute("DELETE FROM stock_move WHERE picking_id = %s", (picking_id,))
            cr.execute("DELETE FROM stock_picking WHERE id = %s", (picking_id,))
            print(f"  Successfully deleted {picking_name} from database.")

        # Delete the lots
        if lot_ids:
            unique_lots = list(set(lot_ids))
            print(f"Checking {len(unique_lots)} associated stock lots...")
            for lot_id in unique_lots:
                # Find lot name for logging
                cr.execute("SELECT name FROM stock_lot WHERE id = %s", (lot_id,))
                res = cr.fetchone()
                if not res: continue
                lot_name = res[0]
                
                try:
                    # 1. Delete linked Lab Analyses (SQL)
                    cr.execute("DELETE FROM coal_lab_analysis WHERE lot_id = %s", (lot_id,))
                    # 2. Delete linked Stock Quants (SQL) - This was causing the error
                    cr.execute("DELETE FROM stock_quant WHERE lot_id = %s", (lot_id,))
                    # 3. Delete the Lot
                    cr.execute("DELETE FROM stock_lot WHERE id = %s", (lot_id,))
                    print(f"  Deleted lot: {lot_name}")
                except Exception as e:
                    print(f"  Could not delete lot {lot_name} (ID: {lot_id}): {str(e)}")

        cr.commit()
        print("--- Deletion Finished Successfully ---")

if __name__ == "__main__":
    delete_records()
