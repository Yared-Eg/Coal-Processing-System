
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    picking = env['stock.picking'].search([('name', '=', 'WH/FGR/00051')], limit=1)
    if picking:
        print(f"Repairing {picking.name}...")
        picking._prepare_fgr_for_validation()
        cr.commit()
        print("Repair complete. User should be able to validate now.")
    else:
        print("Picking not found")
