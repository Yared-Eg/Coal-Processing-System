
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    pickings = env['stock.picking'].search([
        ('production_id.name', '=', 'WH/MO/00171'),
        ('x_is_production_release', '=', True)
    ])
    print(f"Pickings for WH/MO/00171:")
    for p in pickings:
        print(f"  {p.name} - State: {p.state} - Origin: {p.origin}")
        for move in p.move_ids:
            print(f"    - Product: {move.product_id.display_name}")
