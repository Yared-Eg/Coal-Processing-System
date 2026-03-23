
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Check by XML ID first
    try:
        xml_loc = env.ref('coal_operations_community.location_primary_reject_stock')
        print(f"XML ID Found: {xml_loc.id} | {xml_loc.complete_name}")
    except:
        print("XML ID NOT FOUND")

    # Search all internal locations
    internal_locs = env['stock.location'].search([('usage', '=', 'internal')])
    for l in internal_locs:
        print(f"{l.id}: {l.complete_name}")
