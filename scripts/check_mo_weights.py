import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(['-c', r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00119')], limit=1)
    if mo:
        print(f'Weights for {mo.name}:')
        print(f'Ticket: {mo.x_weighbridge_ticket}')
        print(f'Coarse: G={mo.x_output_coarse_gross}, T={mo.x_output_coarse_tare}, N={mo.x_output_coarse_qty}')
        print(f'Fine: G={mo.x_output_fine_gross}, T={mo.x_output_fine_tare}, N={mo.x_output_fine_qty}')
        print(f'Reject: G={mo.x_output_reject_gross}, T={mo.x_output_reject_tare}, N={mo.x_output_reject_qty}')
    else:
        print('MO WH/MO/00119 not found')