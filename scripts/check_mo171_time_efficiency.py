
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
    print(f"  Planned Duration: {mo.x_planned_duration}")
    print(f"  Actual Duration: {mo.x_actual_duration}")
    print(f"  Time Efficiency: {mo.x_time_efficiency}")
    print(f"  Start: {mo.x_actual_start}")
    print(f"  End: {mo.x_actual_end}")
