
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Check MO 171 moves
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    print(f"MO: {mo.name} State: {mo.state}")
    
    for m in mo.move_finished_ids:
        print(f"Move ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | State: {m.state}")
        print(f"  From: {m.location_id.complete_name} | To: {m.location_dest_id.complete_name}")
        print(f"  Reference: {m.reference} | Picking: {m.picking_id.name if m.picking_id else 'None'}")
