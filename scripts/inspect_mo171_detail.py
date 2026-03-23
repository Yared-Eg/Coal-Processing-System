
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    
    # Get product IDs
    coarse = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
    fine = env['product.product'].search([('default_code', '=', 'GRADE-A-FINE')], limit=1)
    reject = env['product.product'].search([('default_code', 'ilike', 'REJECT')], limit=1)
    
    print(f"Products: Coarse={coarse.id}, Fine={fine.id}, Reject={reject.id} ({reject.default_code})")
    
    # Step 1: Get all finished moves
    finished_moves = mo.move_finished_ids
    print(f"\nCurrent finished moves:")
    for m in finished_moves:
        print(f"  Move {m.id}: {m.product_id.name} qty={m.quantity} demand={m.product_uom_qty} state={m.state}")
        for ml in m.move_line_ids:
            print(f"    Line {ml.id}: qty={ml.quantity} lot={ml.lot_id.name}")
            print(f"      From: {ml.location_id.display_name} -> To: {ml.location_dest_id.display_name}")
    
    # Step 2: Show quants before
    print("\nQuants BEFORE fix:")
    for prod in [coarse, fine, reject]:
        quants = env['stock.quant'].search([
            ('product_id', '=', prod.id),
            ('quantity', '!=', 0)
        ])
        for q in quants:
            print(f"  {prod.name}: Loc={q.location_id.display_name} Qty={q.quantity} Lot={q.lot_id.name if q.lot_id else 'None'}")
