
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
    
    print(f"Product: {product.name} [{product.default_code}]")
    
    # 1. Check On Hand per Location
    quants = env['stock.quant'].search([('product_id', '=', product.id), ('quantity', '!=', 0)])
    print("\nOn Hand breakdown:")
    total = 0
    for q in quants:
        print(f"  Location: {q.location_id.display_name} | Qty: {q.quantity}")
        if q.location_id.usage == 'internal':
            total += q.quantity
    print(f"Total Internal On Hand: {total}")
    
    # 2. Check Move History (last 10 moves)
    moves = env['stock.move.line'].search([
        ('product_id', '=', product.id),
        ('state', '=', 'done')
    ], order='date desc', limit=20)
    
    print("\nRecent Move History (Last 20 lines):")
    for m in moves:
        print(f"  Date: {m.date} | {m.picking_id.name or 'MO/Adj'} | {m.location_id.name} -> {m.location_dest_id.name} | Qty: {m.quantity}")
