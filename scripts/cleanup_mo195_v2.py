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
        move_ids = moves.ids
        
        if move_ids:
            # 2. Force reset moves to 'confirmed' and 0 quantity via SQL
            cr.execute("""
                UPDATE stock_move 
                SET state = 'confirmed', 
                    product_uom_qty = 0, 
                    quantity = 0,
                    picked = false
                WHERE id IN %s
            """, (tuple(move_ids),))
            
            # 3. Force reset move lines to 'assigned' and 0 quantity
            cr.execute("""
                UPDATE stock_move_line 
                SET state = 'assigned', 
                    quantity = 0,
                    picked = false
                WHERE move_id IN %s
            """, (tuple(move_ids),))

        # 4. Delete the duplicate REJECT move (ID 1522)
        cr.execute("DELETE FROM stock_move_line WHERE move_id = 1522")
        cr.execute("DELETE FROM stock_move WHERE id = 1522")
        
        # 5. Reset MO synchronization flags
        mo.write({
            'qty_producing': 0,
            'x_weighbridge_validated': False,
            'x_coarse_weighed': False,
            'x_fine_weighed': False,
        })
        
        cr.commit()
        print("Cleanup successful. MO WH/MO/00195 is now ready for re-sync.")

if __name__ == "__main__":
    cleanup_mo195()
