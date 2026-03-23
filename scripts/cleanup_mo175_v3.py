
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # MO/175 Cleanup
    mo_name = 'WH/MO/00175'
    mo = env['mrp.production'].search([('name', '=', mo_name)], limit=1)
    
    # 1. Kill duplicate 8 MT in Quarantine (Line 539)
    print("Deleting duplicate move line 539 (8 MT added at 1:30 PM)...")
    cr.execute("DELETE FROM stock_move_line WHERE id = 539")
    
    # 2. Update Move 1314 to reflect 8 MT (Production -> Quarantine)
    print("Correcting Move 1314 quantity to 8.0 MT...")
    cr.execute("UPDATE stock_move SET quantity = 8.0, product_uom_qty = 8.0 WHERE id = 1314")
    
    # 3. Fix Move 1327 (The "Wrong Source" move)
    # It currently is Production -> Finished. 
    # Must be Quarantine -> Finished to complete the mass balance.
    quarantine_loc = env.ref('coal_operations_community.location_fgq_grade_b_coarse').id
    print(f"Correcting Move 1327 source location to Quarantine (ID: {quarantine_loc})...")
    cr.execute("UPDATE stock_move SET location_id = %s WHERE id = 1327", (quarantine_loc,))
    # Also update move lines
    cr.execute("UPDATE stock_move_line SET location_id = %s WHERE move_id = 1327", (quarantine_loc,))
    
    # 4. Correct MO header quantities
    mo.sudo().write({
        'qty_producing': 8.0,
        'product_qty': 8.0
    })

    cr.commit()
    print("\nWH/MO/00175 Mass Balance Corrected successfully.")
    print("Flow: Production -> Quarantine (8 MT) -> Finished Goods (8 MT). Total Produced: 8 MT.")
