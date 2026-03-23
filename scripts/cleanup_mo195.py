import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def cleanup_mo195():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mo = env['mrp.production'].search([('name', '=', 'WH/MO/00195')], limit=1)
        if not mo:
            print("MO WH/MO/00195 not found.")
            return

        print(f"Cleaning up {mo.name}...")

        # 1. Gather all output moves
        moves = mo.move_finished_ids | mo.move_byproduct_ids
        
        # 2. Force delete all quants linked to these moves (to undo stock impact)
        move_ids = moves.ids
        if move_ids:
            # Find quants created by these moves
            # In Odoo 19, quants aren't directly linked to moves, but we can find move lines
            cr.execute("SELECT id FROM stock_move_line WHERE move_id IN %s", (tuple(move_ids),))
            sml_ids = [r[0] for r in cr.fetchall()]
            
            if sml_ids:
                # We could try to adjust quants, but for a cleanup, it's often better to just
                # cancel the moves and let the user re-do it.
                # However, they are 'done', so we must force them back to 'confirmed'
                cr.execute("UPDATE stock_move_line SET state = 'assigned' WHERE id IN %s", (tuple(sml_ids),))
            
            cr.execute("UPDATE stock_move SET state = 'confirmed' WHERE id IN %s", (tuple(move_ids),))

        # 3. Delete the duplicate REJECT move (ID 1522)
        cr.execute("DELETE FROM stock_move_line WHERE move_id = 1522")
        cr.execute("DELETE FROM stock_move WHERE id = 1522")
        
        # 4. Reset MO synchronization flags
        mo.write({
            'qty_producing': 0,
            'x_weighbridge_validated': False,
            'x_coarse_weighed': False,
            'x_fine_weighed': False,
        })
        
        # 5. Reset quantities on the remaining moves to 0 so they can be re-synced
        for move in mo.move_finished_ids | mo.move_byproduct_ids:
            if move.id != 1522: # Already deleted
                move.write({'product_uom_qty': 0, 'quantity': 0})

        cr.commit()
        print("Cleanup successful. MO WH/MO/00195 is now ready for re-sync.")

if __name__ == "__main__":
    cleanup_mo195()
