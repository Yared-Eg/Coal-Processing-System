import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_bom():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mo = env['mrp.production'].search([], order='id desc', limit=1)
        if not mo or not mo.bom_id:
            print("No MO or BOM found")
            return
            
        print(f"MO: {mo.name} BOM: {mo.bom_id.display_name}")
        for byproduct in mo.bom_id.byproduct_ids:
            print(f"Byproduct: {byproduct.product_id.default_code} Loc: {byproduct.location_id.complete_name if byproduct.location_id else 'DEFAULT'}")

if __name__ == "__main__":
    check_bom()
