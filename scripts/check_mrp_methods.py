import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_methods():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mrp = env['mrp.production']
        print(f"Checking methods for mrp.production...")
        methods = [m for m in dir(mrp) if not m.startswith('_')]
        
        target_methods = ['action_generate_serial', 'button_prepare_count', 'record_production']
        for m in target_methods:
            if m in methods:
                 print(f"FOUND method: {m}")
            else:
                 print(f"NOT FOUND: {m}")

if __name__ == "__main__":
    check_methods()
