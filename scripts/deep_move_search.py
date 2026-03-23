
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

    print(f"MO: {mo.name} (ID: {mo.id})")
    
    # 1. Finished Moves
    print("\nFINISHED MOVES (Directly linked):")
    for m in mo.move_finished_ids:
        print(f"ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | State: {m.state}")

    # 2. All moves with this MO as origin
    print("\nMOVES WITH ORIGIN = MO NAME:")
    moves = env['stock.move'].search([('origin', '=', mo.name)])
    for m in moves:
         print(f"ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | State: {m.state}")

    # 3. Search for any move of GRADE-B-COARSE with qty 1.0 done today
    print("\nSEARCH FOR GRADE-B-COARSE QTY 1.0 MOVES:")
    b_coarse = env['product.product'].search([('default_code', '=', 'GRADE-B-COARSE')], limit=1)
    if b_coarse:
        suspicious_moves = env['stock.move'].search([
            ('product_id', '=', b_coarse.id),
            ('quantity', '=', 1.0),
            ('state', '=', 'done')
        ], limit=20)
        for m in suspicious_moves:
            print(f"ID: {m.id} | Origin: {m.origin} | Date: {m.date} | From: {m.location_id.complete_name} | To: {m.location_dest_id.complete_name}")
