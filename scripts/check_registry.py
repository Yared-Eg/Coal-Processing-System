
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_field_existence():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        model = env['coal.finished.receipt.line']
        print(f"Model: {model._name}")
        print(f"Fields in registry: {list(model._fields.keys())}")
        if 'gcv_ar' in model._fields:
            print("SUCCESS: gcv_ar found in registry.")
        else:
            print("FAILURE: gcv_ar NOT found in registry.")

if __name__ == "__main__":
    check_field_existence()
