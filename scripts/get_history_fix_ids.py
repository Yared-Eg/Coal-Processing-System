
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    locations = {
        'Reject Stock': env['stock.location'].search([('name', 'ilike', 'Primary Reject Stock')], limit=1),
        'Disposal': env['stock.location'].search([('name', 'ilike', 'Disposal Area')], limit=1),
        'Grade B Coarse Q': env['stock.location'].search([('name', 'ilike', 'QC – Grade B Coarse')], limit=1),
        'Grade B Fine Q': env['stock.location'].search([('name', 'ilike', 'QC – Grade B Fine')], limit=1),
        'Reject Q': env['stock.location'].search([('name', 'ilike', 'QC – Reject')], limit=1),
    }
    
    for name, loc in locations.items():
        if loc:
            print(f"{name}: ID={loc.id} | Path={loc.complete_name}")
        else:
            print(f"{name}: NOT FOUND")
