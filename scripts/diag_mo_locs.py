import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def diag_mo():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mo = env['mrp.production'].search([], order='id desc', limit=1)
        if not mo:
            SystemExit("No MO found")
            
        print(f"MO: {mo.name} (ID: {mo.id}) State: {mo.state}")
        print(f"MO Dest Loc: {mo.location_dest_id.complete_name} (ID: {mo.location_dest_id.id})")
        
        print("\nFinished Moves (Main + Byproducts):")
        for move in mo.move_finished_ids:
            print(f"Move: {move.id} Product: {move.product_id.default_code} State: {move.state} Dest: {move.location_dest_id.complete_name} (ID: {move.location_dest_id.id})")

if __name__ == "__main__":
    diag_mo()
