
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    mo_id = 170  # WH/MO/00171
    
    # Update MO qty fields: main product is Coarse = 12
    cr.execute("""
        UPDATE mrp_production SET 
            product_qty = 12.0,
            product_uom_qty = 12.0,
            qty_producing = 12.0,
            x_output_coarse_qty = 12.0,
            x_output_fine_qty = 16.0,
            x_output_reject_qty = 67.0,
            x_raw_coal_qty_consumed = 95.0
        WHERE id = %s
    """, (mo_id,))
    print("Updated MO quantities:")
    print("  product_qty = 12")
    print("  product_uom_qty = 12")
    print("  qty_producing = 12")
    print("  x_output_coarse_qty = 12")
    print("  x_output_fine_qty = 16")
    print("  x_output_reject_qty = 67")
    print("  x_raw_coal_qty_consumed = 95")
    
    cr.commit()
    print("\nCommitted successfully.")
    
    # Verify
    cr.execute("""
        SELECT product_qty, product_uom_qty, qty_producing, 
               x_output_coarse_qty, x_output_fine_qty, x_output_reject_qty, x_raw_coal_qty_consumed
        FROM mrp_production WHERE id = %s
    """, (mo_id,))
    row = cr.fetchone()
    print(f"\nVerification:")
    print(f"  product_qty: {row[0]}")
    print(f"  product_uom_qty: {row[1]}")
    print(f"  qty_producing: {row[2]}")
    print(f"  x_output_coarse_qty: {row[3]}")
    print(f"  x_output_fine_qty: {row[4]}")
    print(f"  x_output_reject_qty: {row[5]}")
    print(f"  x_raw_coal_qty_consumed: {row[6]}")
