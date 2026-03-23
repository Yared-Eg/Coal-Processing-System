
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    lot_name = 'P00003-20260217'
    lot = env['stock.lot'].search([('name', '=', lot_name)], limit=1)
    if lot:
        print(f"Lot: {lot.name} | Product: {lot.product_id.name} | product_qty: {lot.product_qty}")
        quants = env['stock.quant'].search([('lot_id', '=', lot.id)])
        print("Quants:")
        for q in quants:
            print(f"  Location: {q.location_id.complete_name} | Qty: {q.quantity} | Usage: {q.location_id.usage}")
