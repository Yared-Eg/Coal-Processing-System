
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
    if not mo:
        print("MO not found")
        sys.exit()
    
    print(f"=== {mo.name} ===")
    print(f"Main Product: {mo.product_id.name}")
    print(f"State: {mo.state}")
    print(f"Qty Produced: {mo.qty_produced}")
    
    # Raw Coal Input
    print("\n--- RAW COAL INPUT ---")
    for move in mo.move_raw_ids:
        print(f"  {move.product_id.name}: qty={move.quantity} (demand={move.product_uom_qty})")
    
    # Output Moves (finished + byproducts)
    print("\n--- OUTPUT MOVES ---")
    for move in mo.move_finished_ids:
        print(f"  {move.product_id.name}: qty={move.quantity} (demand={move.product_uom_qty}) state={move.state}")
    
    # FGR Pickings with weighbridge data
    print("\n--- FGR PICKINGS (Weighbridge) ---")
    fgr_pickings = env['stock.picking'].search([
        ('production_id', '=', mo.id),
        ('x_is_production_release', '=', True)
    ])
    for p in fgr_pickings:
        print(f"  {p.name} | Product: {p.move_ids[0].product_id.name if p.move_ids else 'N/A'}")
        print(f"    State: {p.state} | Gross: {p.first_weight} | Tare: {p.second_weight} | Net: {p.net_weight}")
    
    # Lab Analyses
    print("\n--- LAB ANALYSES ---")
    labs = env['coal.lab.analysis'].search([
        ('sample_id.mo_id', '=', mo.id),
        ('state', '=', 'approved')
    ])
    for lab in labs:
        print(f"  {lab.name} | Product: {lab.product_id.name} | Result: {lab.agreement_result}")
    
    # Calculate what SHOULD be
    raw_input = sum(m.quantity for m in mo.move_raw_ids)
    coarse_wb = 0
    fine_wb = 0
    for p in fgr_pickings:
        if p.net_weight > 0 and p.move_ids:
            prod_name = p.move_ids[0].product_id.name
            if 'Coarse' in prod_name:
                coarse_wb += p.net_weight
            elif 'Fine' in prod_name:
                fine_wb += p.net_weight
    
    reject_calc = raw_input - (coarse_wb + fine_wb)
    
    print(f"\n--- MASS BALANCE ---")
    print(f"  Raw Input: {raw_input}")
    print(f"  Coarse (weighbridge): {coarse_wb}")
    print(f"  Fine (weighbridge): {fine_wb}")
    print(f"  Reject (calculated): {reject_calc}")
    print(f"  Total Output: {coarse_wb + fine_wb + reject_calc}")
