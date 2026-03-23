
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
    print(f"  Input Weight (x_input_weight): {mo.x_input_weight}")
    print(f"  Coarse Net (x_output_coarse_qty): {mo.x_output_coarse_qty}")
    print(f"  Fine Net (x_output_fine_qty): {mo.x_output_fine_qty}")
    print(f"  Reject Net (x_output_reject_qty): {mo.x_output_reject_qty}")
    print(f"  Total Output (x_total_output_weight): {mo.x_total_output_weight}")
    print(f"  Yield % (x_yield_percent): {mo.x_yield_percent}")
    print(f"  Process Loss (x_process_loss): {mo.x_process_loss}")
    
    # Check if weighed flags are set
    print(f"  Coarse Weighed: {mo.x_coarse_weighed}")
    print(f"  Fine Weighed: {mo.x_fine_weighed}")
    
