
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    product = env['product.product'].search([('name', 'ilike', 'Clean Coal – Grade A (Coarse)')], limit=1)
    if not product:
        print("Product not found.")
        sys.exit()
    
    quants = env['stock.quant'].search([('product_id', '=', product.id), ('quantity', '!=', 0)])
    print(f"Lot breakdown for {product.display_name}:")
    for q in quants:
        print(f"  Lot: {q.lot_id.name or 'No Lot'} | Location: {q.location_id.display_name} | Qty: {q.quantity}")
