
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
    if not mo:
        print("MO not found.")
    else:
        labs = env['coal.lab.analysis'].search([('sample_id.mo_id', '=', mo.id)])
        print(f"Labs for {mo.name}:")
        for lab in labs:
            print(f"  {lab.name} - Product: {lab.product_id.display_name} - State: {lab.state}")
