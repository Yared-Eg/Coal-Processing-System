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

def fix_history_logic():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. FIND ALL DONE MOs
        # We target all finished MOs to apply the "Zero-MO" rule
        mos = env['mrp.production'].search([('state', '=', 'done')])
        
        production_loc = env.ref('stock.stock_location_production', raise_if_not_found=False)
        if not production_loc:
            production_loc = env['stock.location'].search([('usage', '=', 'production')], limit=1)

        print(f"Refining history for {len(mos)} DONE Manufacturing Orders...")
        
        for mo in mos:
            # A. ZERO OUT MO OUTPUT MOVES
            # These are the Production -> Quarantine moves
            output_moves = mo.move_finished_ids | mo.move_byproduct_ids
            for move in output_moves:
                if move.state == 'done':
                    print(f"  Zeroing MO Move: {mo.name} | {move.product_id.display_name} ({move.quantity} -> 0)")
                    cr.execute("UPDATE stock_move SET quantity = 0, product_uom_qty = 0 WHERE id = %s", (move.id,))
                    cr.execute("UPDATE stock_move_line SET quantity = 0 WHERE move_id = %s", (move.id,))
            
            # B. FIX RELATED FGRs (Quarantine -> Stock  becomes  Production -> Stock)
            # Find all pickings that were created for this MO
            fgrs = env['stock.picking'].search([
                ('origin', '=', mo.name),
                ('x_is_production_release', '=', True),
                ('state', '=', 'done')
            ])
            
            for fgr in fgrs:
                for move in fgr.move_ids:
                    print(f"  Rerouting FGR Move: {fgr.name} | {move.product_id.display_name} | Source: {move.location_id.name} -> Production")
                    # Update Source Location to Production so the MTs are created here instead of Quarantine
                    cr.execute("UPDATE stock_move SET location_id = %s WHERE id = %s", (production_loc.id, move.id))
                    cr.execute("UPDATE stock_move_line SET location_id = %s WHERE move_id = %s", (production_loc.id, move.id))
        
        # 2. CLEAN UP QUANTS
        # Delete any 0 MT quants and ensure balances are correct
        cr.execute("DELETE FROM stock_quant WHERE quantity = 0")
        
        cr.commit()
        print("\nSUCCESS: History redefined. MOs are now 0 MT, FGRs create stock directly from Production.")

if __name__ == "__main__":
    fix_history_logic()
