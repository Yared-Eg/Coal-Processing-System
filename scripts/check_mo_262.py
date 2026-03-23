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

def check_mo_262():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        mo_name = 'WH/MO/00262'
        mo = env['mrp.production'].search([('name', '=', mo_name)])
        print(f"--- MO {mo_name} Search ---")
        if mo:
            print(f"ID: {mo.id} | State: {mo.state}")
            moves = env['stock.move'].search([('production_id', '=', mo.id)])
            print(f"Production Moves: {len(moves)}")
            for m in moves:
                 print(f"  Move: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | State: {m.state} | From: {m.location_id.complete_name} | To: {m.location_dest_id.complete_name}")
        else:
            print("MO not found.")

        # Find any other finished goods receipts for this MO
        pickings = env['stock.picking'].search(['|', ('origin', 'ilike', mo_name), ('name', 'ilike', 'FGR')])
        print(f"\n--- Recent FGR Pickings ---")
        for p in pickings:
            print(f"Picking: {p.name} | State: {p.state} | Type: {p.picking_type_id.name} | Origin: {p.origin}")
            for m in p.move_ids:
                print(f"  Move {m.id}: {m.product_id.display_name} | Qty {m.quantity} | {m.location_id.name} -> {m.location_dest_id.name}")

if __name__ == "__main__":
    check_mo_262()
