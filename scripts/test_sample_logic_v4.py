import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def test_sample_creation():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        # Create a dummy MO to test
        product = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
        # Find BoM that HAS byproducts
        bom = env['mrp.bom'].search([('product_tmpl_id', '=', product.product_tmpl_id.id)], limit=1)
        
        print(f"Product: {product.display_name}")
        print(f"BoM: {bom.display_name}, Byproducts: {len(bom.byproduct_ids)}")

        mo = env['mrp.production'].create({
            'product_id': product.id,
            'bom_id': bom.id,
            'product_qty': 1.0,
        })
        
        print(f"MO {mo.name} created. State: {mo.state}")
        mo.action_confirm()
        print(f"MO {mo.name} confirmed. State: {mo.state}")
        
        print(f"Finished Moves: {len(mo.move_finished_ids)}")
        for m in mo.move_finished_ids:
            print(f"  - {m.product_id.display_name}")
            
        print(f"Byproduct Moves: {len(mo.move_byproduct_ids)}")
        for m in mo.move_byproduct_ids:
            print(f"  - {m.product_id.display_name}")

        samples = env['coal.sample'].search([('mo_id', '=', mo.id)])
        print(f"Samples created: {len(samples)}")
        for s in samples:
            print(f"  - Sample: {s.name} Product: {s.product_id.display_name} Type: {s.sample_type}")

if __name__ == "__main__":
    test_sample_creation()
