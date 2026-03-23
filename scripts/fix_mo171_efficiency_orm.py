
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
    
    # Set the underlying weighbridge fields so computation works
    mo.write({
        'x_output_coarse_gross': 20.0,
        'x_output_coarse_tare': 8.0,   # 20 - 8 = 12
        'x_output_fine_gross': 30.0,
        'x_output_fine_tare': 14.0,   # 30 - 14 = 16
        'x_coarse_weighed': True,
        'x_fine_weighed': True,
        'x_weighbridge_validated': True,
        'x_raw_coal_qty_consumed': 95.0,
        # Set planned qty to 40
        'product_qty': 40.0,
    })
    
    # Trigger recompute
    mo._compute_input_weight()
    mo._compute_net_outputs()
    mo._compute_total_output()
    mo._compute_yield()
    
    cr.commit()
    print("Fixed MO 171 Weighbridge Data and triggered Efficiency recompute.")
    
    # Verify again
    env.invalidate_all()
    mo = env['mrp.production'].browse(mo.id)
    print(f"\nVerification for {mo.name}:")
    print(f"  Input: {mo.x_input_weight}")
    print(f"  Coarse Net: {mo.x_output_coarse_qty}")
    print(f"  Fine Net: {mo.x_output_fine_qty}")
    print(f"  Reject Net: {mo.x_output_reject_qty}")
    print(f"  Total Output: {mo.x_total_output_weight}")
    print(f"  Yield %: {mo.x_yield_percent}")
    print(f"  Process Loss: {mo.x_process_loss}")
