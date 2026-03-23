import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def rename_for_test():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Rename the ones I think are primary
        p175 = env['product.product'].browse(175)
        p176 = env['product.product'].browse(176)
        
        if p175.exists():
            p175.write({'name': 'VERIFIED Grade B (Coarse)'})
        if p176.exists():
            p176.write({'name': 'VERIFIED Grade B (Fine)'})
            
        cr.commit()
        print("Renamed primary products for visual test.")

if __name__ == "__main__":
    rename_for_test()
