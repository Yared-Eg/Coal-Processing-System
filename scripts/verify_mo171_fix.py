
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Find the correct column name for qty_produced
    cr.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'mrp_production' AND column_name LIKE '%qty%'
    """)
    cols = cr.fetchall()
    print("MRP Production qty columns:")
    for c in cols:
        print(f"  {c[0]}")
    
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    print(f"\nMO: {mo.name}")
    print(f"  qty_producing: {mo.qty_producing}")
    print(f"  qty_produced: {mo.qty_produced}")
    print(f"  product_qty: {mo.product_qty}")
    
    # Verify the moves are now correct  
    print("\nVerification - Output Moves:")
    for m in mo.move_finished_ids:
        print(f"  {m.product_id.name}: qty={m.quantity}")
        for ml in m.move_line_ids:
            print(f"    Line {ml.id}: qty={ml.quantity} lot={ml.lot_id.name if ml.lot_id else 'None'}")
    
    print("\nVerification - Quants:")
    coarse = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
    fine = env['product.product'].search([('default_code', '=', 'GRADE-A-FINE')], limit=1)
    reject = env['product.product'].search([('default_code', 'ilike', 'REJECT')], limit=1)
    for prod in [coarse, fine, reject]:
        quants = env['stock.quant'].search([('product_id', '=', prod.id), ('quantity', '!=', 0)])
        for q in quants:
            print(f"  {prod.name}: Loc={q.location_id.display_name} Qty={q.quantity} Lot={q.lot_id.name if q.lot_id else 'None'}")
