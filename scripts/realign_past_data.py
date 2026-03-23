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

def align_past_data():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. FIND RECENT MOs (in progress or just finished)
        # We target MOs that are confirmed, progress, or done
        mos = env['mrp.production'].search([('state', 'not in', ['draft', 'cancel'])])
        
        print(f"Aligning {len(mos)} existing MOs to the new Mass Balance / Zero-Quarantine logic...")
        
        for mo in mos:
            # Re-calculate inputs (Standard vs Reprocess)
            mo._compute_input_weight()
            
            # Re-calculate outputs (Scale vs Produced)
            # This will calculate the new Reject (Auto-Balance) based on the hierarchy
            mo._compute_net_outputs()
            
            # Re-calculate Efficiency stats
            mo._compute_yield()
            
            print(f"  Processed {mo.name}: Input={mo.x_input_weight:.3f}, Coarse={mo.x_output_coarse_qty:.3f}, Reject={mo.x_output_reject_qty:.3f}")
            
            # 2. ALIGN MO QUANTITIES (Quarantine Moves)
            # Find the main product move
            coarse_moves = mo.move_finished_ids.filtered(lambda m: m.product_id == mo.product_id and m.state != 'cancel')
            
            # Use the "Weighed" logic: if it was weighed, keep weight. If not, and it's NOT done, reset to 0 in Quarantine.
            target_qty = mo.x_output_coarse_qty if mo.x_coarse_weighed else (mo.qty_producing if mo.state == 'done' else 0.0)
            
            if mo.state != 'done' and not mo.x_coarse_weighed:
                # If MO is not finished and hasn't hit the scale, clear quarantine estimate
                if mo.qty_producing != 0:
                    mo.qty_producing = 0
                for move in coarse_moves:
                    if move.quantity != 0 or move.product_uom_qty != 0:
                        cr.execute("UPDATE stock_move SET quantity = 0, product_uom_qty = 0 WHERE id = %s", (move.id,))
                        cr.execute("UPDATE stock_move_line SET quantity = 0 WHERE move_id = %s", (move.id,))
        
        cr.commit()
        print("\nSUCCESS: All existing MO data aligned to the new logic.")

if __name__ == "__main__":
    align_past_data()
