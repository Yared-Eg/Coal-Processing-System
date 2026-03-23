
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
    
    print(f"MO: {mo.name}")
    
    # Search move lines linked to this production
    lines = env['stock.move.line'].search([
        '|', ('move_id.production_id', '=', mo.id),
        ('move_id.raw_material_production_id', '=', mo.id)
    ])
    
    for l in lines:
        print(f"Line ID: {l.id} | Move ID: {l.move_id.id} | Product: {l.product_id.display_name} | Qty: {l.quantity} | To: {l.location_dest_id.complete_name} | State: {l.state}")

    # Also check Pickings linked to this MO
    pickings = env['stock.picking'].search([('origin', 'ilike', mo_name)])
    for p in pickings:
        print(f"\nPicking: {p.name} | Origin: {p.origin} | State: {p.state}")
        for m in p.move_ids:
            print(f"  Move: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | State: {m.state}")

