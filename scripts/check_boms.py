import sys
import xmlrpc.client

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_boms():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})

        boms = env['mrp.bom'].search([])
        for bom in boms:
            print(f"BOM: {bom.product_tmpl_id.name} - TO PRODUCE QTY: {bom.product_qty}")
            for line in bom.bom_line_ids:
                print(f"  Line: {line.product_id.name} - QTY: {line.product_qty}")

if __name__ == "__main__":
    check_boms()
