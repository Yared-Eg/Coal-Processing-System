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
        bom = env['mrp.bom'].search([('product_tmpl_id', '=', product.product_tmpl_id.id)], limit=1)
        
        # Find a valid raw lot
        raw_lot = env['stock.lot'].search([
            ('product_id.default_code', '=', 'RAW-COAL'),
            ('quality_state', 'in', ['passed', 'override'])
        ], limit=1)
        
        if not raw_lot:
            print("No valid raw lot found. Creating one...")
            raw_product = env['product.product'].search([('default_code', '=', 'RAW-COAL')], limit=1)
            raw_lot = env['stock.lot'].create({
                'name': 'TEST-RAW-LOT',
                'product_id': raw_product.id,
                'quality_state': 'passed',
                'company_id': env.company.id
            })

        mo = env['mrp.production'].create({
            'product_id': product.id,
            'bom_id': bom.id,
            'product_qty': 10.0,
            'x_raw_coal_lot_id': raw_lot.id,
            'x_production_trigger': 'stock'
        })
        
        print(f"MO {mo.name} created. State: {mo.state}")
        # Manual onchange to set grade
        mo._compute_coal_grade()
        
        mo.action_confirm()
        print(f"MO {mo.name} confirmed. State: {mo.state}")
        
        print(f"Total Output Moves: {len(mo.move_finished_ids | mo.move_byproduct_ids)}")
        for m in (mo.move_finished_ids | mo.move_byproduct_ids):
            print(f"  - {m.product_id.display_name} (State: {m.state})")

        samples = env['coal.sample'].search([('mo_id', '=', mo.id)])
        print(f"Samples created: {len(samples)}")
        for s in samples:
            print(f"  - Sample: {s.name} Product: {s.product_id.display_name} Type: {s.sample_type}")
            
        # Check messages
        messages = env['mail.message'].search([('model', '=', 'mrp.production'), ('res_id', '=', mo.id)])
        for m in messages:
            if 'Scanning moves' in (m.body or ''):
                print(f"Debug Log in Message:\n{m.body}")

if __name__ == "__main__":
    test_sample_creation()
