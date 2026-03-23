
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    products = env['product.product'].search([('name', 'ilike', 'Dispose')])
    print("Products matching 'Dispose':")
    for p in products:
        print(f"ID: {p.id} | Name: {p.name} | Code: {p.default_code}")
        
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00175')], limit=1)
    if mo:
        print(f"\nMO 175 Details:")
        print(f"  Input Weight: {mo.x_input_weight}")
        print(f"  Coarse Qty: {mo.x_output_coarse_qty}")
        print(f"  Fine Qty: {mo.x_output_fine_qty}")
        print(f"  Reject/Dispose Qty: {mo.x_output_reject_qty}")
        print(f"  Reject/Dispose Gross: {mo.x_output_reject_gross}")
        print(f"  Reject/Dispose Tare: {mo.x_output_reject_tare}")
