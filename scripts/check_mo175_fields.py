
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo_name = 'WH/MO/00175'
    mo = env['mrp.production'].search([('name', '=', mo_name)], limit=1)
    if not mo:
        print(f"MO {mo_name} not found!")
        sys.exit()

    print(f"MO: {mo.name}")
    print(f"Coarse Net (x_output_coarse_qty): {mo.x_output_coarse_qty}")
    print(f"Fine Net (x_output_fine_qty): {mo.x_output_fine_qty}")
    print(f"Reject Net (x_output_reject_qty): {mo.x_output_reject_qty}")
    print(f"Input Weight: {mo.x_input_weight}")
