
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Let's find a lot that has around 67 tons or 47 tons
    # Or just search for the latest MOs
    mo = env['mrp.production'].search([], order='id desc', limit=5)
    print("--- Latest MO Stock Checks ---")
    for m in mo:
        lot = m.x_raw_coal_lot_id or m.x_reject_lot_id
        if lot:
            print(f"MO: {m.name} | State: {m.state}")
            print(f"  Lot: {lot.name} | Lot Qty: {lot.product_qty}")
            print(f"  Field Available (Raw): {m.x_lot_available_qty}")
            print(f"  Field Available (Reject): {m.x_reject_lot_available_qty}")
            consumed = m.x_raw_coal_qty_consumed or m.x_reject_qty_consumed
            print(f"  Consumed Field: {consumed}")
            
            # Check moves
            raw_moves = m.move_raw_ids.filtered(lambda x: x.state != 'cancel')
            move_sum = sum(raw_moves.mapped('product_uom_qty'))
            done_sum = sum(raw_moves.mapped('quantity'))
            print(f"  Raw Moves Sum (Planned): {move_sum}")
            print(f"  Raw Moves Sum (Done): {done_sum}")
            print("-" * 30)
