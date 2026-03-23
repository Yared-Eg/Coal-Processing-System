
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    cr.execute("""
        SELECT name, x_input_weight, x_output_reject_qty, x_total_output_weight, x_process_loss, x_yield_percent,
               x_output_coarse_qty, x_output_fine_qty
        FROM mrp_production 
        WHERE name = 'WH/MO/00171'
    """)
    row = cr.fetchone()
    if row:
        print("Database Values for MO/171:")
        print(f"  Name: {row[0]}")
        print(f"  Input Weight: {row[1]}")
        print(f"  Reject Qty: {row[2]}")
        print(f"  Total Output: {row[3]}")
        print(f"  Process Loss: {row[4]}")
        print(f"  Yield %: {row[5]}")
        print(f"  Coarse Net: {row[6]}")
        print(f"  Fine Net: {row[7]}")
    else:
        print("MO/171 not found.")
