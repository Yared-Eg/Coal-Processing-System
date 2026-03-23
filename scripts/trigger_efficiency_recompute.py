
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
    
    if mo:
        # Set weights that match my previous fixes
        # Coarse: 12, Fine: 16 -> Total 28
        # Input: 95
        # Expect Reject to be 67
        
        mo.write({
            'x_output_coarse_gross': 20.0,
            'x_output_coarse_tare': 8.0,
            'x_output_fine_gross': 30.0,
            'x_output_fine_tare': 14.0,
            'x_coarse_weighed': True,
            'x_fine_weighed': True,
        })
        
        # Trigger recompute
        mo._compute_input_weight()
        mo._compute_net_outputs()
        mo._compute_total_output()
        mo._compute_yield()
        
        cr.commit()
        print(f"MO {mo.name} Recomputed:")
        print(f"  Input: {mo.x_input_weight}")
        print(f"  Coarse: {mo.x_output_coarse_qty}")
        print(f"  Fine: {mo.x_output_fine_qty}")
        print(f"  Reject: {mo.x_output_reject_qty}")
        print(f"  Total Output: {mo.x_total_output_weight}")
        print(f"  Yield %: {mo.x_yield_percent}")
    else:
        print("MO/171 not found.")
