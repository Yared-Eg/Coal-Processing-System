
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def fix_fgr_sources():
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Find all FGR pickings
        pickings = env['stock.picking'].search([
            ('x_is_production_release', '=', True),
            ('state', '!=', 'done')
        ])
        
        print(f"Checking {len(pickings)} FGR pickings for source location errors...")
        
        for picking in pickings:
            mo = picking.production_id
            if not mo:
                continue
                
            for move in picking.move_ids:
                # Get the correct Quarantine spot (where MO put it)
                correct_src = mo._get_coal_output_location(move.product_id)
                
                if correct_src and move.location_id != correct_src:
                    print(f"Fixing {picking.name}: {move.product_id.name} | {move.location_id.name} -> {correct_src.name}")
                    
                    picking.write({'location_id': correct_src.id})
                    move.write({'location_id': correct_src.id})
                    for line in move.move_line_ids:
                        line.write({'location_id': correct_src.id})
                        
        cr.commit()
        print("FIX COMPLETE.")

if __name__ == "__main__":
    fix_fgr_sources()
