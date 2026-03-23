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

def check_locations():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search for locations matching "Finished Goods" or "Coal"
        locations = env['stock.location'].search([
            '|', '|',
            ('complete_name', 'ilike', 'Finished Goods'),
            ('complete_name', 'ilike', 'Coal'),
            ('complete_name', 'ilike', 'Quarantine')
        ])
        
        print("--- Existing Stock Locations ---")
        for loc in locations:
            print(f"ID: {loc.id} | Name: {loc.complete_name} | Usage: {loc.usage}")
        
if __name__ == "__main__":
    check_locations()
