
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
    print(f"MO: {mo_name}")
    print(f"MO Header Location Dest: {mo.location_dest_id.complete_name}")
    
    move_1327 = env['stock.move'].browse(1327).exists()
    if move_1327:
        m = env['stock.move'].browse(1327)
        print(f"\nMove 1327 Details:")
        print(f"  Product: {m.product_id.display_name}")
        print(f"  Qty: {m.quantity}")
        print(f"  State: {m.state}")
        print(f"  From: {m.location_id.complete_name}")
        print(f"  To: {m.location_dest_id.complete_name}")
        print(f"  Picking: {m.picking_id.name if m.picking_id else 'NONE'}")
        print(f"  Origin: {m.origin}")
        print(f"  Reference: {m.reference}")
        print(f"  Is Byproduct: {getattr(m, 'is_byproduct', 'N/A')}")
        
    move_1314 = env['stock.move'].browse(1314).exists()
    if move_1314:
        m = env['stock.move'].browse(1314)
        print(f"\nMove 1314 Details:")
        print(f"  Product: {m.product_id.display_name}")
        print(f"  Qty: {m.quantity}")
        print(f"  To: {m.location_dest_id.complete_name}")
        print(f"  Line Count: {len(m.move_line_ids)}")
        for l in m.move_line_ids:
            print(f"    Line {l.id} | Qty: {l.quantity} | Date: {l.date}")

    # Check for any PICKINGS created by Lab Analysis
    pickings = env['stock.picking'].search([('origin', 'ilike', 'QC Approval%')])
    if pickings:
        print("\nPickings created by QC Approval:")
        for p in pickings:
            print(f"  Picking: {p.name} | Origin: {p.origin} | State: {p.state} | From: {p.location_id.complete_name} | To: {p.location_dest_id.complete_name}")
