
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    mo_id = 170  # WH/MO/00171
    
    # Set Planned quantity (To Produce) back to 40.0
    # Set Actual quantities (Produced) to the weighbridge values
    cr.execute("""
        UPDATE mrp_production SET 
            product_qty = 40.0,
            product_uom_qty = 40.0,
            qty_producing = 12.0,
            x_output_coarse_qty = 12.0,
            x_output_fine_qty = 16.0,
            x_output_reject_qty = 67.0,
            x_raw_coal_qty_consumed = 95.0
        WHERE id = %s
    """, (mo_id,))
    
    cr.commit()
    print("Updated MO 171:")
    print("  To Produce (Planned): 40.0")
    print("  Produced (Actual): 12.0")
    print("  Custom Coarse: 12.0")
    print("  Custom Fine: 16.0")
    print("  Custom Reject: 67.0")
