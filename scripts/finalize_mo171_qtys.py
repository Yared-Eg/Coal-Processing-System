
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # MO 171
    # Main Product Move: 1190
    # Fine Byproduct: 1191
    # Reject Byproduct: 1192
    
    # 1. Update Main Product Move (Coarse) to 40 Planned
    cr.execute("UPDATE stock_move SET product_uom_qty = 40.0 WHERE id = 1190")
    
    # 2. Update Fine to 25 Planned (just a distinct number)
    cr.execute("UPDATE stock_move SET product_uom_qty = 25.0 WHERE id = 1191")
    
    # 3. Update Reject to 15 Planned (just a distinct number)
    cr.execute("UPDATE stock_move SET product_uom_qty = 15.0 WHERE id = 1192")
    
    # 4. Ensure MO table also shows 40 Planned
    cr.execute("UPDATE mrp_production SET product_qty = 40.0, product_uom_qty = 40.0 WHERE name = 'WH/MO/00171'")
    
    cr.commit()
    print("Updated MO/171 Planned vs Actual Quantities:")
    print("  Coarse: Planned 40.0 / Actual 12.0")
    print("  Fine:   Planned 25.0 / Actual 16.0")
    print("  Reject: Planned 15.0 / Actual 67.0")
    
    # Final Verification
    env.invalidate_all()
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    print(f"\nMO State: {mo.state}")
    print(f"MO Planned (product_qty): {mo.product_qty}")
    print(f"MO Actual (qty_producing): {mo.qty_producing}")
    print("\nMove Details:")
    for move in mo.move_finished_ids:
        # Skip the FGR internal transfer move
        if move.picking_id: continue
        print(f"  {move.product_id.name}: Planned={move.product_uom_qty} | Actual={move.quantity}")
