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

def check_other_finished_goods():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        codes = ['GRADE-A-FINE', 'GRADE-B-COARSE', 'GRADE-B-FINE']
        for code in codes:
            p = env['product.product'].search([('default_code', '=', code)], limit=1)
            if p:
                print(f"\n--- Stock for {p.name} ({code}) ---")
                quants = env['stock.quant'].search([('product_id', '=', p.id)])
                for q in quants:
                    print(f"  Location: {q.location_id.complete_name} | Qty: {q.quantity}")

if __name__ == "__main__":
    check_other_finished_goods()
