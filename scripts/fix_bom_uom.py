import sys
import xmlrpc.client

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def fix_boms():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})

        boms = env['mrp.bom'].search([])
        ton_uom = env['uom.uom'].search([('name', '=', 'Ton')], limit=1)
        
        if not ton_uom:
            ton_uom = env.ref('uom.product_uom_ton', raise_if_not_found=False)
            
        if not ton_uom:
            print("Could not find Ton UoM.")
            return

        for bom in boms:
            print(f"BOM: {bom.product_tmpl_id.name} - Current UoM: {bom.product_uom_id.name}")
            if bom.product_uom_id.name != 'Ton':
                print(f"  -> Fixing BOM Output UoM to Ton")
                bom.product_uom_id = ton_uom.id

        cr.commit()

if __name__ == "__main__":
    fix_boms()
