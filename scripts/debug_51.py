
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    p = env['stock.picking'].search([('name', '=', 'WH/FGR/00051')], limit=1)
    if p:
        print(f"Picking: {p.name}")
        print(f"MO: {p.production_id.name if p.production_id else 'NONE'}")
        print(f"State: {p.state}")
        print(f"Source: {p.location_id.name}")
    else:
        print("Not found")
