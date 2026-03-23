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
        bom = env['mrp.bom'].search([('product_id', '=', product.id)], limit=1)
        
        mo = env['mrp.production'].create({
            'product_id': product.id,
            'bom_id': bom.id,
            'product_qty': 1.0,
        })
        
        mo.action_confirm()
        
        # Pull messages and write to file to avoid console encoding issues
        messages = env['mail.message'].search([('model', '=', 'mrp.production'), ('res_id', '=', mo.id)])
        log_path = r'c:\Users\Bek-HamET\Documents\CoalCommunity\coal_operations_community\scripts\sample_debug_output.log'
        with open(log_path, 'w', encoding='utf-8') as f:
            for m in messages:
                if 'Scanning moves' in (m.body or ''):
                    f.write(m.body)
                    f.write('\n' + '='*50 + '\n')
        print(f"Log written to {log_path}")

if __name__ == "__main__":
    test_sample_creation()
