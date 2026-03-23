
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def force_fix_done_fgr():
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Target done FGRs from today
        pickings = env['stock.picking'].search([
            ('x_is_production_release', '=', True),
            ('state', '=', 'done')
        ])
        
        for picking in pickings:
            mo = picking.production_id
            if not mo: continue
            
            for move in picking.move_ids:
                correct_src = mo._get_coal_output_location(move.product_id)
                if correct_src and move.location_id != correct_src:
                    print(f"FORCE REPAIRing DONE {picking.name}: {move.product_id.name}")
                    # Force update in DB
                    cr.execute("UPDATE stock_move SET location_id = %s WHERE id = %s", (correct_src.id, move.id))
                    cr.execute("UPDATE stock_move_line SET location_id = %s WHERE picking_id = %s", (correct_src.id, picking.id))
                    cr.execute("UPDATE stock_picking SET location_id = %s WHERE id = %s", (correct_src.id, picking.id))
        
        cr.commit()
        print("FORCE REPAIR COMPLETE.")

if __name__ == "__main__":
    force_fix_done_fgr()
