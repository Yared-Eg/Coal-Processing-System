
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    lot_name = 'REJECT-WIP-WH-MO-00171-01'
    lot = env['stock.lot'].search([('name', '=', lot_name)], limit=1)
    if lot:
        print(f"Lot: {lot.name} | Product: {lot.product_id.name}")
        quants = env['stock.quant'].search([('lot_id', '=', lot.id)])
        print("Quants:")
        for q in quants:
            print(f"  Location: {q.location_id.complete_name} | Qty: {q.quantity} | Usage: {q.location_id.usage}")
        
        mo = env['mrp.production'].search([('name', '=', 'WH/MO/00175')], limit=1)
        if mo:
            print(f"\nMO: {mo.name} | State: {mo.state}")
            print(f"  Available Qty Field: {mo.x_reject_lot_available_qty}")
            print(f"  Consumed Field: {mo.x_reject_qty_consumed}")
            
            # Check the compute method logic
            internal_quants = quants.filtered(lambda q: q.location_id.usage == 'internal' and q.quantity > 0)
            print(f"  Calculated Internal Sum: {sum(internal_quants.mapped('quantity'))}")
