
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00175')], limit=1)
    print(f"MO: {mo.name}")
    print(f"Main Product Qty: {mo.product_qty}")
    print(f"Qty Producing: {mo.qty_producing}")
    print(f"Coarse Net (x_output_coarse_qty): {mo.x_output_coarse_qty}")
    print(f"Fine Net (x_output_fine_qty): {mo.x_output_fine_qty}")
    
    print("\nDetailed Moves for Coarse:")
    coarse_moves = mo.move_finished_ids.filtered(lambda m: 'COARSE' in m.product_id.name.upper())
    for m in coarse_moves:
        print(f"  ID: {m.id} | Qty: {m.quantity} | State: {m.state} | To: {m.location_dest_id.complete_name}")
        for l in m.move_line_ids:
            print(f"    Line ID: {l.id} | Qty: {l.quantity} | State: {l.state} | Picked: {l.picked}")
