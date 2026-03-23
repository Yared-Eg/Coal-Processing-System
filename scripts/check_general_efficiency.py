
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    mos = env['mrp.production'].search([('state', '=', 'done')], limit=3)
    
    for mo in mos:
        print(f"MO: {mo.name}")
        print(f"  Input: {mo.x_input_weight}")
        print(f"  Total Output: {mo.x_total_output_weight}")
        print(f"  Yield %: {mo.x_yield_percent}")
        print(f"  Coarse Weighed: {mo.x_coarse_weighed}")
        print(f"  Fine Weighed: {mo.x_fine_weighed}")
        print("-" * 20)
