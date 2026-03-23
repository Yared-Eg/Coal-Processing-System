
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    lab = env['coal.lab.analysis'].search([('name', '=', 'LAB/00086')], limit=1)
    if lab:
        print(f"Lab: {lab.name}")
        print(f"Product: {lab.product_id.name}")
        print(f"Lot: {lab.lot_id.name if lab.lot_id else 'None'}")
        print(f"Lot ID: {lab.lot_id.id if lab.lot_id else 'None'}")
    else:
        print("Lab not found")
