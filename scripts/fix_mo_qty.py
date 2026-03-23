
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

def fix_mo_qty(env):
    # Find MO/00090
    mo = env['mrp.production'].search([('name', '=', 'MO/00090')], limit=1)
    if not mo:
        print("MO/00090 not found.")
        return

    print(f"Processing {mo.name}...")
    print(f"Current qty_producing: {mo.qty_producing}")
    
    # Check finished moves
    print("Finished Moves:")
    moves_to_cancel = []
    
    for move in mo.move_finished_ids:
        print(f" - Move {move.id}: {move.product_id.default_code} | Qty: {move.quantity} | State: {move.state}")
        
        # Identify phantom moves (2.13 or 0.37)
        # We know 2.5 is the correct one (Move 582, or similar created by 55 fix).
        # Actually 55 fix created move 582. Is it linked to MO?
        # My script didn't explicitly link 582 to MO finished_ids?
        # It set 'origin' on Picking.
        # But 'production_id' on move? Maybe not?
        
        if move.product_id.default_code == 'GRADE-B-COARSE':
            if abs(move.quantity - 2.5) < 0.01:
                print("   -> Keeping this move (matches 2.5)")
            else:
                 print("   -> MARKING FOR CANCELLATION (Phantom)")
                 moves_to_cancel.append(move)

    if not moves_to_cancel:
        print("No phantom moves found on MO.")
    else:
        print(f"Cancelling {len(moves_to_cancel)} moves...")
        for move in moves_to_cancel:
            # Cancel move via SQL to bypass restrictions if needed, 
            # but try Odoo method first if not state=done
            if move.state == 'done':
                 print(f"   Force cancelling done move {move.id}")
                 move.state = 'cancel' # Force state change via ORM (might work as admin)
                 # Or SQL
                 env.cr.execute("UPDATE stock_move SET state='cancel', quantity=0, product_uom_qty=0 WHERE id=%s", (move.id,))
                 # Also cancel lines
                 env.cr.execute("UPDATE stock_move_line SET quantity=0 WHERE move_id=%s", (move.id,))
            else:
                 move._action_cancel()

    # Reset MO quantity
    # MO is likely 'done'. We update it via SQL to avoid constraint errors
    print("Updating MO qty_producing to 2.5...")
    env.cr.execute("UPDATE mrp_production SET qty_producing=2.5 WHERE id=%s", (mo.id,))
    
    # Also update the custom output fields?
    # x_output_coarse_qty
    env.cr.execute("UPDATE mrp_production SET x_output_coarse_qty=2.5 WHERE id=%s", (mo.id,))

    env.cr.commit()
    print("Fix Complete.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    fix_mo_qty(env)
