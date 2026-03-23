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
    mos = env['mrp.production'].search([('x_qc_state', '=', 'passed'), ('state', 'not in', ['done', 'cancel'])])
    print(f'MOs Passed but not Finished: {len(mos)}')
    for mo in mos:
        print(f'- {mo.name}: State={mo.state}')