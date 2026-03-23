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

def find_q_locs():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search by display_name which includes the hierarchy
        locs = env['stock.location'].search([('parent_path', 'ilike', 'Quarantine'), ('usage', '=', 'internal')])
        # If that fails, try broader
        if not locs:
            locs = env['stock.location'].search([('complete_name', 'ilike', 'Quarantine')])
            
        for loc in locs:
            print(f"FOUND Q-LOC: ID={loc.id} | Full={loc.display_name}")

if __name__ == "__main__":
    find_q_locs()
