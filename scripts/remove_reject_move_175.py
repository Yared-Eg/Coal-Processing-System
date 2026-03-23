
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    move_id = 1317
    print(f"Forcefully deleting move {move_id} and its lines via SQL.")
    
    # Delete move lines
    cr.execute("DELETE FROM stock_move_line WHERE move_id = %s", (move_id,))
    print(f"Deleted move lines for move {move_id}.")
    
    # Delete the move
    cr.execute("DELETE FROM stock_move WHERE id = %s", (move_id,))
    print(f"Deleted move {move_id}.")
    
    cr.commit()
    print("Cleanup completed.")
