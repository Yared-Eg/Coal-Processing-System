
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Find Product
    product = env['product.product'].search([('name', 'ilike', 'Dispose')], limit=1)
    
    # Find MO
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00175')], limit=1)
    
    # Find Locations
    src_loc = mo.product_id.with_company(mo.company_id).property_stock_production
    dest_loc = env.ref('coal_operations_community.location_disposal_area', raise_if_not_found=False)
    if not dest_loc:
        dest_loc = env['stock.location'].search([('name', 'ilike', 'Disposal')], limit=1)

    print(f"Product ID: {product.id if product else 'None'}")
    print(f"MO ID: {mo.id if mo else 'None'}")
    print(f"Src Loc ID: {src_loc.id if src_loc else 'None'}")
    print(f"Dest Loc ID: {dest_loc.id if dest_loc else 'None'}")
