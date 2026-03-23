
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def delete_old_fgrs():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    targets = [
        'WH/FGR/00006', 'WH/FGR/00007', 'WH/FGR/00010', 'WH/FGR/00011', 
        'WH/FGR/00013', 'WH/FGR/00015', 'WH/FGR/00014', 'WH/FGR/00017', 
        'WH/FGR/00016', 'WH/FGR/00019', 'WH/FGR/00018', 'WH/FGR/00020'
    ]
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        pickings = env['stock.picking'].search([('name', 'in', targets)])
        print(f"Found {len(pickings)} pickings to delete.")
        
        for p in pickings:
            print(f"Deleting {p.name} (State: {p.state})...")
            
            # Try standard unlink
            try:
                # If not cancelled/done, cancel first
                if p.state not in ('cancel', 'done'):
                    p.action_cancel()
                
                p.unlink()
                print("  -> Deleted via ORM")
            except Exception as e:
                print(f"  -> ORM Unlink failed ({e}). Forcing SQL delete...")
                # Force delete via SQL if ORM fails (e.g. Done state)
                # Delete related moves first
                cr.execute("DELETE FROM stock_move_line WHERE picking_id = %s", (p.id,))
                cr.execute("DELETE FROM stock_move WHERE picking_id = %s", (p.id,))
                cr.execute("DELETE FROM stock_picking WHERE id = %s", (p.id,))
                print("  -> Deleted via SQL")
                
        # Commit changes
        cr.commit()
        print("Done.")

if __name__ == "__main__":
    delete_old_fgrs()
