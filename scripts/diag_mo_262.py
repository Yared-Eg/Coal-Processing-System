import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def diagnose_mo_262():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mo = env['mrp.production'].browse(261)
        
        print(f"MO: {mo.name}")
        print(f"  x_input_weight: {mo.x_input_weight}")
        print(f"  x_output_coarse_qty: {mo.x_output_coarse_qty}")
        print(f"  x_output_fine_qty: {mo.x_output_fine_qty}")
        print(f"  qty_producing: {mo.qty_producing}")
        
        # Manually trace _compute_net_outputs
        coarse_net = max(0, mo.x_output_coarse_gross - mo.x_output_coarse_tare)
        fine_net = max(0, mo.x_output_fine_gross - mo.x_output_fine_tare)
        print(f"  Calculated coarse_net: {coarse_net}")
        print(f"  Calculated fine_net: {fine_net}")
        
        effective_coarse = coarse_net or mo.qty_producing or 0.0
        print(f"  effective_coarse (coarse_net or qty_producing): {effective_coarse}")
        
        effective_fine = fine_net
        if not effective_fine:
            fine_product = mo._find_related_output_product(mo, 'FINE')
            if fine_product:
                fine_move = mo.move_byproduct_ids.filtered(lambda m: m.product_id == fine_product and m.state != 'cancel')
                effective_fine = sum(fine_move.mapped('quantity'))
        print(f"  effective_fine: {effective_fine}")
        
        total_claimed_output = effective_coarse + effective_fine
        print(f"  total_claimed_output: {total_claimed_output}")
        
        reject_calc = max(0, mo.x_input_weight - total_claimed_output)
        print(f"  Final Reject Calc: {reject_calc}")
        print(f"  Stored Reject (x_output_reject_qty): {mo.x_output_reject_qty}")

if __name__ == "__main__":
    diagnose_mo_262()
