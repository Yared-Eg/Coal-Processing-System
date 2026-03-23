
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    product_id = 205
    mo_id = 174
    src_loc_id = 12
    dest_loc_id = 197
    qty = 6.31
    
    mo = env['mrp.production'].browse(mo_id)
    product = env['product.product'].browse(product_id)
    
    print(f"Restoring 'Dispose Stock' move for {mo.name}")
    
    # 1. Create the Move
    move_vals = {
        'product_id': product_id,
        'product_uom': product.uom_id.id,
        'product_uom_qty': qty,
        'quantity': qty,
        'location_id': src_loc_id,
        'location_dest_id': dest_loc_id,
        'production_id': mo_id,
        'origin': mo.name,
        'state': 'done',
        'picked': True,
        'company_id': mo.company_id.id,
        'description_picking': f"Restore Dispose: {mo.name}",
    }
    move = env['stock.move'].create(move_vals)
    print(f"Created move ID {move.id}")
    
    # 2. Create the Move Line
    line_vals = {
        'move_id': move.id,
        'product_id': product_id,
        'product_uom_id': product.uom_id.id,
        'quantity': qty,
        'location_id': src_loc_id,
        'location_dest_id': dest_loc_id,
        'state': 'done',
        'picked': True,
        'company_id': mo.company_id.id,
    }
    line = env['stock.move.line'].create(line_vals)
    print(f"Created move line ID {line.id}")
    
    cr.commit()
    print("Restore completed successfully.")
