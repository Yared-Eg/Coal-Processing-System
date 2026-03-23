
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    
    print(f"MO: {mo.name}")
    print(f"Components:")
    for move in mo.move_raw_ids:
        print(f"  {move.product_id.name}: Planned={move.product_uom_qty} | Done={move.quantity}")
