
import os
import sys

# Add Odoo paths
odoo_path = r'C:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, fields, models, registry

def check_fields():
    # Load config
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    
    reg = registry(odoo.tools.config['db_name'])
    with reg.cursor() as cr:
        env = api.Environment(cr, odoo.SUPERUSER_ID, {})
        model = env['mrp.production']
        print("Fields in mrp.production:")
        lot_fields = [f for f in model._fields if 'lot' in f]
        print(lot_fields)

if __name__ == "__main__":
    check_fields()
