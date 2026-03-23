
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    move_id = 1326
    qty = 6.31
    print(f"Correcting quantity for move {move_id} to {qty}")
    
    # Update move line
    cr.execute("UPDATE stock_move_line SET quantity = %s WHERE move_id = %s", (qty, move_id))
    # Update move
    cr.execute("UPDATE stock_move SET quantity = %s, product_uom_qty = %s WHERE id = %s", (qty, qty, move_id))
    
    cr.commit()
    print("Correction completed.")
