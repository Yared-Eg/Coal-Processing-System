
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def delete_stray_fgrs():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    # These were found as draft/stray
    targets = ['WH/FGR/00049', 'WH/FGR/00038']
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        pickings = env['stock.picking'].search([('name', 'in', targets)])
        print(f"Found {len(pickings)} stray pickings to delete.")
        
        for p in pickings:
            print(f"Deleting {p.name} ({p.state})...")
            try:
                p.action_cancel()
                p.unlink()
                print("  -> Deleted")
            except Exception as e:
                print(f"  -> Failed: {e}. SQL delete...")
                cr.execute("DELETE FROM stock_move_line WHERE picking_id = %s", (p.id,))
                cr.execute("DELETE FROM stock_move WHERE picking_id = %s", (p.id,))
                cr.execute("DELETE FROM stock_picking WHERE id = %s", (p.id,))
                
        cr.commit()
        print("Done.")

if __name__ == "__main__":
    delete_stray_fgrs()
