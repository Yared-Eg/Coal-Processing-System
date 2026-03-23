
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    picking = env['stock.picking'].search([('name', '=', 'WH/FGR/00051')], limit=1)
    if picking:
        print(f"Picking: {picking.name}")
        print(f"Source: {picking.location_id.display_name}")
        print(f"Dest: {picking.location_dest_id.display_name}")
        for move in picking.move_ids:
            print(f"  Move {move.id}: {move.product_id.name} | {move.location_id.display_name} -> {move.location_dest_id.display_name}")
    else:
        print("Not Found")
