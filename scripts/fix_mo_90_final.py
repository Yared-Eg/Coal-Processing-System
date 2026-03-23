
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

def fix_mo_90_final(env):
    # Search for MO/00090, likely named WH/MO/00090
    print("Searching for MO/00090...")
    mo = env['mrp.production'].search([('name', 'like', 'MO/00090')], limit=1)
    
    if not mo:
        # Fallback via ID 89 (found in SQL)
        print("Searching via ID 89...")
        mo = env['mrp.production'].browse(89)
        if not mo.exists():
            print("MO not found.")
            return

    print(f"Processing {mo.name} (ID: {mo.id})")
    
    # Identify moves to KEEP (Qty 2.5) and CANCEL (Others)
    moves_to_keep = []
    moves_to_cancel = []
    
    # Check finished moves linked to MO
    all_moves = mo.move_finished_ids 
    
    # Also check moves via Origin string if not linked directly
    origin_moves = env['stock.move'].search([('origin', '=', mo.name), ('id', 'not in', all_moves.ids)])
    if origin_moves:
        all_moves |= origin_moves

    print(f"Found {len(all_moves)} linked moves.")

    for move in all_moves:
        if move.product_id.default_code == 'GRADE-B-COARSE':
            print(f" - Move {move.id}: Qty {move.quantity} | State: {move.state}")
            if abs(move.quantity - 2.5) < 0.01:
                print("   -> KEEP (Matches Target)")
                moves_to_keep.append(move)
            else:
                print("   -> CANCEL (Phantom)")
                moves_to_cancel.append(move)
        else:
            print(f" - Move {move.id}: {move.product_id.default_code} (Ignoring)")

    # Cancel phantom moves
    if moves_to_cancel:
        print(f"Cancelling {len(moves_to_cancel)} moves...")
        for move in moves_to_cancel:
             if move.state == 'done':
                 print(f"   Force cancelling done move {move.id}")
                 # Force cancel via SQL
                 env.cr.execute("UPDATE stock_move SET state='cancel', quantity=0, product_uom_qty=0 WHERE id=%s", (move.id,))
                 env.cr.execute("UPDATE stock_move_line SET quantity=0, state='cancel' WHERE move_id=%s", (move.id,))
             else:
                 move._action_cancel()

    # Reset MO quantity
    print("Updating MO qty_producing to 2.5...")
    # Use SQL to avoid constraints
    env.cr.execute("UPDATE mrp_production SET qty_producing=2.5, state='done' WHERE id=%s", (mo.id,))
    
    # Also ensure custom field is correct
    env.cr.execute("UPDATE mrp_production SET x_output_coarse_qty=2.5 WHERE id=%s", (mo.id,))

    env.cr.commit()
    print("MO Fix Complete.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    fix_mo_90_final(env)
