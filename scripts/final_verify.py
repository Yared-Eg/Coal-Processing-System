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

def verify():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        mos = env['mrp.production'].search([('name', 'in', ['WH/MO/00262', 'WH/MO/00263'])])
        for mo in mos:
            print(f"MO: {mo.name}")
            for move in mo.move_finished_ids | mo.move_byproduct_ids:
                print(f"  {move.product_id.name} | {move.quantity} MT | To: {move.location_dest_id.name}")
            
            fgrs = env['stock.picking'].search([('production_id', '=', mo.id), ('x_is_production_release', '=', True)])
            for pick in fgrs:
                print(f"  FGR: {pick.name}")
                for move in pick.move_ids:
                    print(f"    {move.product_id.name} | {move.quantity} MT | {move.location_id.name} -> {move.location_dest_id.name}")

if __name__ == "__main__":
    verify()
