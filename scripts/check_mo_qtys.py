import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_mo_quantities():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mo = env['mrp.production'].search([], order='id desc', limit=1)
        if not mo:
            print("No MO found")
            return
            
        print(f"MO: {mo.name} State: {mo.state}")
        print(f"Main Product Produced: {mo.qty_producing}")
        
        print("\nFinished Moves (Main + Byproducts):")
        for move in mo.move_finished_ids:
            print(f"Product: {move.product_id.default_code} | To Produce (Demand): {move.product_uom_qty} | Produced (Actual): {move.quantity}")

if __name__ == "__main__":
    check_mo_quantities()
