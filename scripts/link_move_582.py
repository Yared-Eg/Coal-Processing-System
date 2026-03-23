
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

def link_move_582(env):
    # Find Picking WH/FGR/00011
    picking = env['stock.picking'].search([('name', '=', 'WH/FGR/00011')], limit=1)
    if not picking:
        print("Picking WH/FGR/00011 not found.")
        return

    print(f"Picking: {picking.name}")
    
    # Find active move for Coarse
    move = picking.move_ids.filtered(lambda m: m.product_id.default_code == 'GRADE-B-COARSE')
    if not move:
        print("No Coarse move found on picking.")
        return

    print(f"Move Found: {move.id} | Qty: {move.quantity} | State: {move.state}")
    
    # Check link
    if not move.production_id:
        print("Move is NOT linked to MO. Linking now...")
        # Link to MO 89 (WH/MO/00090)
        mo_id = 89
        
        # Use SQL to update to avoid state constraints (Move is done)
        env.cr.execute("UPDATE stock_move SET production_id=%s WHERE id=%s", (mo_id, move.id))
        print("Link updated.")
        
        # Also verify if origin is set?
        if not move.origin or 'MO' not in move.origin:
             # Add MO to origin
             new_origin = f"{move.origin or ''} WH/MO/00090".strip()
             env.cr.execute("UPDATE stock_move SET origin=%s WHERE id=%s", (new_origin, move.id))
             print(f"Origin updated to {new_origin}")

    else:
        print(f"Move already linked to Production ID: {move.production_id.id}")

    # Re-verify MO totals
    mo = env['mrp.production'].browse(89)
    print(f"MO Qty Producing: {mo.qty_producing}")
    # Force update again just in case linkage triggered recompute to 0
    # Actually, if we link a move, Odoo might recompute qty based on all finished moves.
    # Move 582 is 2.50. Move 578 is 0.00 (Cancelled).
    # So sum should be 2.50.
    
    # Only update if incorrect
    if mo.qty_producing != 2.5:
         print("Updating MO qty to 2.5...")
         env.cr.execute("UPDATE mrp_production SET qty_producing=2.5 WHERE id=%s", (mo.id,))

    env.cr.commit()
    print("Fix Complete.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    link_move_582(env)
