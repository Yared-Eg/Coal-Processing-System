
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo_name = 'WH/MO/00090'
    mo = env['mrp.production'].search([('name', '=', mo_name)], limit=1)
    
    if not mo:
        print(f"MO {mo_name} not found.")
    else:
        print(f"Found MO: {mo.name} (ID: {mo.id})")
        
        # Searching for the specific move
        # Product code contains GRADE-B-FINE, qty 1.5
        moves = mo.move_finished_ids.filtered(
            lambda m: 'GRADE-B-FINE' in (m.product_id.default_code or '') and abs(m.quantity - 1.5) < 0.001
        )
        
        if not moves:
             print("No move matching product [GRADE-B-FINE] and Qty 1.5 found for this MO.")
             # Broaden search
             print("All finished moves for this MO:")
             for m in mo.move_finished_ids:
                 print(f"  ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | State: {m.state} | To: {m.location_dest_id.display_name}")
        else:
             for m in moves:
                 print(f"Deleting Move ID: {m.id} (Qty: {m.quantity}, Destination: {m.location_dest_id.display_name})")
                 # Delete move lines first
                 cr.execute("DELETE FROM stock_move_line WHERE move_id = %s", (m.id,))
                 # Delete move
                 cr.execute("DELETE FROM stock_move WHERE id = %s", (m.id,))
                 print(f"Successfully deleted move {m.id} and its lines.")
             cr.commit()
