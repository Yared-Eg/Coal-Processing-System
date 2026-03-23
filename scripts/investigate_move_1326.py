
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    move = env['stock.move'].browse(1326)
    print(f'Move 1326: {move.product_id.display_name}')
    print(f'Move Qty (quantity field): {move.quantity}')
    print(f'Move Product UOM Qty: {move.product_uom_qty}')
    for l in move.move_line_ids:
        print(f'  Line {l.id} Qty: {l.quantity} | Picked: {l.picked}')
