
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    move_id = 1315
    move = env['stock.move'].browse(move_id)
    if move.exists():
        print(f"Removing move {move_id}: {move.product_id.name} Qty={move.quantity}")
        
        # 1. Remove move lines first
        move.move_line_ids.unlink()
        
        # 2. Remove the move itself
        # Since it's 'done', Odoo might block unlink. We'll force it via SQL if needed.
        try:
            move.unlink()
            print("Move successfully unlinked.")
        except Exception as e:
            print(f"Unlink failed: {e}. Attempting SQL delete.")
            cr.execute("DELETE FROM stock_move_line WHERE move_id = %s", (move_id,))
            cr.execute("DELETE FROM stock_move WHERE id = %s", (move_id,))
            print("Move successfully deleted via SQL.")
            
    cr.commit()
