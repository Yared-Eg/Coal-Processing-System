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

def check_mos():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mos = env['mrp.production'].search([('name', 'ilike', 'MO')])
        for mo in mos:
            print(f"MO: {mo.name} | State: {mo.state} | Weighed: {mo.x_coarse_weighed}")
            for move in mo.move_finished_ids:
                print(f"  Finished Move: {move.product_id.display_name} | Qty: {move.quantity} | State: {move.state} | Src: {move.location_id.display_name} | Dest: {move.location_dest_id.display_name}")
            
            # Find related pickings (FGR)
            pickings = env['stock.picking'].search([('origin', '=', mo.name)])
            for pick in pickings:
                print(f"  Related Picking: {pick.name} | State: {pick.state} | Type: {pick.picking_type_id.name}")
                for move in pick.move_ids:
                    print(f"    Pick Move: {move.product_id.display_name} | Qty: {move.quantity} | State: {move.state} | Src: {move.location_id.display_name} | Dest: {move.location_dest_id.display_name}")

if __name__ == "__main__":
    check_mos()
