
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def fix_all_fgr_locations():
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Target all FGR pickings
        pickings = env['stock.picking'].search([
            ('x_is_production_release', '=', True)
        ])
        
        print(f"Repairing Source and Destination for {len(pickings)} FGR pickings...")
        
        for picking in pickings:
            mo = picking.production_id
            if not mo: continue
            
            for move in picking.move_ids:
                # Correct locations
                c_src = mo._get_coal_output_location(move.product_id)
                c_dest = mo._get_coal_final_stock_location(move.product_id)
                
                if c_src and c_dest:
                    print(f"Repairing {picking.name}: {move.product_id.name}")
                    print(f"  - Source: {move.location_id.name} -> {c_src.name}")
                    print(f"  - Dest: {move.location_dest_id.name} -> {c_dest.name}")
                    
                    # Force update in DB (works even for 'done' records)
                    # Use sql update to be safe and clean
                    cr.execute("""
                        UPDATE stock_move 
                        SET location_id = %s, location_dest_id = %s 
                        WHERE id = %s
                    """, (c_src.id, c_dest.id, move.id))
                    
                    cr.execute("""
                        UPDATE stock_move_line 
                        SET location_id = %s, location_dest_id = %s 
                        WHERE picking_id = %s AND move_id = %s
                    """, (c_src.id, c_dest.id, picking.id, move.id))
                    
                    # Update picking header too
                    cr.execute("""
                        UPDATE stock_picking 
                        SET location_id = %s, location_dest_id = %s 
                        WHERE id = %s
                    """, (c_src.id, c_dest.id, picking.id))
        
        cr.commit()
        print("FIX COMPLETE.")

if __name__ == "__main__":
    fix_all_fgr_locations()
