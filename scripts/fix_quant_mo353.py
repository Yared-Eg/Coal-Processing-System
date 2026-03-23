import sys, os
os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())
import odoo
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    
    # Check if stock exists for MO 353
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00353')], limit=1)
    if mo:
        for m in mo.move_finished_ids.filtered(lambda x: x.product_id.default_code == 'GRADE-A-COARSE'):
            wb_qty = m.quantity
            print(f"Move: {m.id} Qty: {wb_qty}")
            for ml in m.move_line_ids:
                if ml.state == 'done':
                    # Update quants manually for the missing coarse product
                    product = ml.product_id
                    dest_location = ml.location_dest_id
                    src_location = ml.location_id
                    lot = ml.lot_id
                    
                    # See if quant already exists, to avoid double counting
                    exists = env['stock.quant'].search_count([
                        ('product_id', '=', product.id),
                        ('location_id', '=', dest_location.id),
                        ('lot_id', '=', lot.id)
                    ])
                    if exists == 0:
                        print(f"Quant missing. Adding {wb_qty} to {dest_location.complete_name}")
                        env['stock.quant']._update_available_quantity(
                            product, dest_location, wb_qty, lot_id=lot
                        )
                        env['stock.quant']._update_available_quantity(
                            product, src_location, -wb_qty, lot_id=lot
                        )
                        cr.commit()
                        print("Done fixing MO 353")
                    else:
                        print("Quant already exists, not doing anything.")
