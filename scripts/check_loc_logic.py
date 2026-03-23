import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_locs():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mrp = env['mrp.production']
        
        products = env['product.product'].search([('default_code', 'in', ['GRADE-A-FINE', 'REJECT-WIP'])])
        for p in products:
            loc = env['mrp.production']._get_coal_output_location(p)
            print(f"Product: {p.default_code} -> Output Loc: {loc.complete_name if loc else 'NONE'}")

if __name__ == "__main__":
    check_locs()
