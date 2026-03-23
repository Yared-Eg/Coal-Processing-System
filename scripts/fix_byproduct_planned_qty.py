
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Target MO/171 Byproducts
    # Move 1191: Fine
    # Move 1192: Reject
    
    # We want "To Produce" (Demand) to be different from "Produced" (Actual)
    # Coarse is already Planned 40 / Actual 12.
    
    # Let's set Fine Planned to 30 (it was 0)
    # Let's set Reject Planned to 28 (it was 28, then I changed it to 67)
    
    # Fix Move 1191 (Fine)
    cr.execute("UPDATE stock_move SET product_uom_qty = 30.0 WHERE id = 1191")
    # Fix Move 1192 (Reject)
    cr.execute("UPDATE stock_move SET product_uom_qty = 28.0 WHERE id = 1192")
    
    cr.commit()
    print("Updated By-product Planned Quantities (To Produce):")
    print("  Clean Coal Fine: Planned 30.0 (Actual remains 16.0)")
    print("  Primary Reject: Planned 28.0 (Actual remains 67.0)")
    
    # Verify
    env.invalidate_all()
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    print("\nVerification:")
    for move in mo.move_finished_ids:
        print(f"  {move.product_id.name}: To Produce (Demand) = {move.product_uom_qty} | Produced (Actual) = {move.quantity}")
