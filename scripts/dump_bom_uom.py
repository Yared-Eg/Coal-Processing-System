import sys
import xmlrpc.client

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def dump_bom_uom():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})

        bom = env['mrp.bom'].search([('product_tmpl_id.name', 'ilike', 'Grade A')], limit=1)
        if bom:
            print(f"BOM Name: {bom.product_tmpl_id.name}")
            print(f"BOM UoM: {bom.product_uom_id.name} (Factor: {bom.product_uom_id.factor})")
            
            for line in bom.bom_line_ids:
                print(f"  Line Product: {line.product_id.name}")
                print(f"    Line UoM: {line.product_uom_id.name} (Factor: {line.product_uom_id.factor})")
                print(f"    Line Qty: {line.product_qty}")
                print(f"    Product UoM: {line.product_id.uom_id.name} (Factor: {line.product_id.uom_id.factor})")
                print("    ---")
                
                # Check MO values
                mos = env['mrp.production'].search([('bom_id', '=', bom.id)], order='id desc', limit=1)
                for mo in mos:
                    mo_line = mo.move_raw_ids.filtered(lambda m: m.product_id == line.product_id)
                    for ml in mo_line:
                        print(f"      MO Line: {ml.product_id.name} Qty: {ml.product_uom_qty} {ml.product_uom.name}")

if __name__ == "__main__":
    dump_bom_uom()
