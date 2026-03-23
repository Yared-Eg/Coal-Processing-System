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

def check_weights():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Check MO moves
        mos = env['mrp.production'].search([('name', 'in', ['WH/MO/00262', 'WH/MO/00263'])])
        print("--- MO MOVES ---")
        for mo in mos:
            print(f"MO: {mo.name} | Reject Weighbridge: {mo.x_output_reject_qty}")
            for move in mo.move_finished_ids | mo.move_byproduct_ids:
                print(f"  Move: {move.product_id.display_name} | Qty: {move.quantity} | Dest: {move.location_dest_id.display_name}")

        # Check FGR moves
        fgrs = env['stock.picking'].search([('origin', 'in', ['WH/MO/00262', 'WH/MO/00263'])])
        print("\n--- FGR MOVES ---")
        for pick in fgrs:
            print(f"Picking: {pick.name} | Origin: {pick.origin}")
            for move in pick.move_ids:
                print(f"  Move: {move.product_id.display_name} | Qty: {move.quantity} | Source: {move.location_id.display_name} | Dest: {move.location_dest_id.display_name}")

if __name__ == "__main__":
    check_weights()
