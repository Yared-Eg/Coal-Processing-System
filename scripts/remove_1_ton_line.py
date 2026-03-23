
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    line_id = 533
    move_id = 1314
    
    line = env['stock.move.line'].browse(line_id)
    if line.exists():
        print(f"Removing Move Line {line_id}: {line.product_id.name} Qty={line.quantity}")
        
        # 1. Update the Move quantity first to avoid inconsistencies if possible
        move = env['stock.move'].browse(move_id)
        if move.exists():
             new_qty = move.quantity - line.quantity
             print(f"Updating Move {move_id} quantity from {move.quantity} to {new_qty}")
             cr.execute("UPDATE stock_move SET quantity = %s, product_uom_qty = %s WHERE id = %s", (new_qty, new_qty, move_id))
        
        # 2. Delete the move line
        cr.execute("DELETE FROM stock_move_line WHERE id = %s", (line_id,))
        print(f"Line {line_id} deleted via SQL.")
    else:
        print(f"Line {line_id} not found.")

    cr.commit()
    print("Record removal completed.")
