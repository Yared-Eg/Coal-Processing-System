
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    p = env['product.product'].browse(205)
    print(f"Product: {p.name}, Tracking: {p.tracking}, Type: {p.type}")
    
    # Check if a lot exists for MO 175 and this product
    lot = env['stock.lot'].search([('product_id', '=', p.id), ('x_production_id', '!=', False)])
    print(f"Lots for Dispose: {[(l.name, l.x_production_id.name) for l in lot]}")
