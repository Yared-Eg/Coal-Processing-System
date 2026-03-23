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

def diagnose_mo_264():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        mo = env['mrp.production'].search([('name', '=', 'WH/MO/00264')], limit=1)
        if not mo:
            print("MO WH/MO/00264 not found.")
            return
            
        print(f"MO: {mo.name} | State: {mo.state} | qty_producing: {mo.qty_producing}")
        
        for move in mo.move_finished_ids | mo.move_byproduct_ids:
            print(f"--- MOVE: {move.product_id.display_name} ---")
            print(f"  Qty (product_uom_qty): {move.product_uom_qty}")
            print(f"  Qty (quantity): {move.quantity}")
            print(f"  State: {move.state}")
            print(f"  Dest Loc: {move.location_dest_id.display_name}")
            print(f"  Dest Usage: {move.location_dest_id.usage}")
            
            for ml in move.move_line_ids:
                print(f"    Line Qty: {ml.quantity} | State: {ml.state}")

if __name__ == "__main__":
    diagnose_mo_264()
