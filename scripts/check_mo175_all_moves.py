
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo_name = 'WH/MO/00175'
    mo = env['mrp.production'].search([('name', '=', mo_name)], limit=1)
    if not mo:
        print(f"MO {mo_name} not found!")
        sys.exit()

    print(f"MO State: {mo.state}")
    
    print("\nALL Related Moves:")
    moves = env['stock.move'].search([('origin', 'ilike', mo_name)])
    for m in moves:
        print(f"ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | Plan: {m.product_uom_qty} | State: {m.state} | From: {m.location_id.complete_name} | To: {m.location_dest_id.complete_name}")
