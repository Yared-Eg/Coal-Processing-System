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

def check_mo_balance():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Get last 5 MOs to find the one matching the user's description
        mos = env['mrp.production'].search([], order='id desc', limit=5)
        
        print(f"--- MO Balance Check (Last 5) ---")
        for mo in mos:
            print(f"\nMO: {mo.name} (ID: {mo.id}) | State: {mo.state}")
            print(f"  Input Weight (x_input_weight): {mo.x_input_weight}")
            print(f"  Coarse Net (x_output_coarse_qty): {mo.x_output_coarse_qty}")
            print(f"  Fine Net (x_output_fine_qty): {mo.x_output_fine_qty}")
            print(f"  Total Output FG (x_total_output_weight): {mo.x_total_output_weight}")
            print(f"  Reject Net (x_output_reject_qty): {mo.x_output_reject_qty}")
            print(f"  Process Loss (x_process_loss): {mo.x_process_loss}")
            print(f"  Planned Qty (product_qty): {mo.product_qty}")
            print(f"  Producing Qty (qty_producing): {mo.qty_producing}")
            
            # Check move_raw_ids for Input
            raw_coal = env.ref('coal_operations_community.product_rom_coal', raise_if_not_found=False)
            if raw_coal:
                input_moves = mo.move_raw_ids.filtered(lambda m: m.product_id.product_tmpl_id.id == raw_coal.id)
                print(f"  Raw Moves Qty: {sum(input_moves.mapped(lambda m: m.quantity or m.product_uom_qty))}")

if __name__ == "__main__":
    check_mo_balance()
