import sys
import os

os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())
import odoo
odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = odoo.registry('Coal_pro')

with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00335')], limit=1)
    
    print(f"MO: {mo.name}")
    print(f"wb_values: {mo._get_weighbridge_net_values(mo)}")
    print("OUTPUT MOVES:")
    all_out = mo.move_finished_ids | mo.move_byproduct_ids
    for move in all_out:
        print(f"  Move ID {move.id}: {move.product_id.default_code} | qty_to_prod: {move.product_uom_qty} | qty: {move.quantity} | picked: {move.picked} | state: {move.state}")
        for ml in move.move_line_ids:
            print(f"    Line ID {ml.id}: qty={ml.quantity} | picked={ml.picked} | lot={ml.lot_id.name if ml.lot_id else 'None'}")
