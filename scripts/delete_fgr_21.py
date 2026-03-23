
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def delete_specific_fgr():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    target = 'WH/FGR/00021'
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        picking = env['stock.picking'].search([('name', '=', target)], limit=1)
        if picking:
            print(f"Found {picking.name} (State: {picking.state}). Deleting...")
            try:
                # Try standard cancel and unlink
                if picking.state not in ('cancel', 'done'):
                    picking.action_cancel()
                picking.unlink()
                print("  -> Deleted via ORM")
            except Exception as e:
                print(f"  -> ORM Unlink failed: {e}. Forcing SQL delete...")
                cr.execute("DELETE FROM stock_move_line WHERE picking_id = %s", (picking.id,))
                cr.execute("DELETE FROM stock_move WHERE picking_id = %s", (picking.id,))
                cr.execute("DELETE FROM stock_picking WHERE id = %s", (picking.id,))
                print("  -> Deleted via SQL")
        else:
            print(f"Picking {target} not found.")
            
        cr.commit()
    print("Execution Finished.")

if __name__ == "__main__":
    delete_specific_fgr()
