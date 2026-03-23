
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
        for move in picking.move_ids:
            print(f"  Move: {move.product_id.name} - Tracking: {move.product_id.tracking}")
            for line in move.move_line_ids:
                print(f"    Line Lot: {line.lot_id.name if line.lot_id else 'MISSING'} - Qty: {line.quantity}")
    else:
        print("Not Found")
