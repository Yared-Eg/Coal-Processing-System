
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    fgr = env['coal.finished.receipt'].search([('name', '=', 'FGR/26/0001')], limit=1)
    if not fgr:
        print("FGR not found.")
    else:
        print(f"FGR: {fgr.name}")
        for line in fgr.line_ids:
            print(f"  Line: {line.product_id.display_name} - Net: {line.net_weight} - Gross: {line.gross_weight} - Tare: {line.tare_weight}")
