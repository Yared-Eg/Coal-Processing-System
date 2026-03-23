import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def fix_history_precision():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. MO MOVES REFINEMENT
        mos = env['mrp.production'].search([('state', '=', 'done')])
        print(f"Refining {len(mos)} MOs...")
        
        for mo in mos:
            for move in mo.move_finished_ids | mo.move_byproduct_ids:
                is_quarantine = 'Quarantine' in move.location_dest_id.display_name
                
                if is_quarantine:
                    # ZERO out Quarantine moves (User requirement)
                    if move.quantity != 0:
                        print(f"  Zeroing Quarantine Move: {mo.name} | {move.product_id.name} -> {move.location_dest_id.name}")
                        cr.execute("UPDATE stock_move SET quantity = 0, product_uom_qty = 0 WHERE id = %s", (move.id,))
                        cr.execute("UPDATE stock_move_line SET quantity = 0 WHERE move_id = %s", (move.id,))
                else:
                    # RESTORE Reject/Dispose moves (Not Quarantine)
                    p_code = (move.product_id.default_code or '').upper()
                    if 'REJECT' in p_code:
                        target_qty = mo.x_output_reject_qty
                        if move.quantity != target_qty:
                            print(f"  Restoring Reject Move: {mo.name} | {target_qty} MT")
                            cr.execute("UPDATE stock_move SET quantity = %s, product_uom_qty = %s WHERE id = %s", (target_qty, target_qty, move.id))
                            cr.execute("UPDATE stock_move_line SET quantity = %s WHERE move_id = %s", (target_qty, move.id))
        
        # 2. FGR MOVES REFINEMENT
        # Ensure FGR moves are NOT zeroed out.
        fgrs = env['stock.picking'].search([('x_is_production_release', '=', True), ('state', '=', 'done')])
        print(f"\nRefining {len(fgrs)} FGRs...")
        for pick in fgrs:
            for move in pick.move_ids:
                # If quantity is 0, we need to recover it.
                # Usually we can recover it from the MO weights.
                if move.quantity == 0:
                    mo = pick.production_id
                    if not mo:
                        continue
                        
                    p_code = (move.product_id.default_code or '').upper()
                    qty_to_restore = 0
                    if 'COARSE' in p_code:
                        qty_to_restore = mo.x_output_coarse_qty
                    elif 'FINE' in p_code:
                        qty_to_restore = mo.x_output_fine_qty
                    
                    if qty_to_restore > 0:
                        print(f"  Restoring FGR Move: {pick.name} | {move.product_id.name} | {qty_to_restore} MT")
                        cr.execute("UPDATE stock_move SET quantity = %s, product_uom_qty = %s WHERE id = %s", (qty_to_restore, qty_to_restore, move.id))
                        cr.execute("UPDATE stock_move_line SET quantity = %s WHERE move_id = %s", (qty_to_restore, move.id))

        cr.commit()
        print("\nSUCCESS: History precisely redefined. Only MO->Quarantine is 0. Reject and FGR weights restored.")

if __name__ == "__main__":
    fix_history_precision()
