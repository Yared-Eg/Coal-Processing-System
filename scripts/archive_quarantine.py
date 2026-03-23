
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

def archive_quarantine(env):
    print("Searching for Quarantine locations...")
    # Find all locations with 'Quarantine' in name
    # Be careful not to archive critical system locations if named similarly (unlikely)
    locs = env['stock.location'].search([('name', 'ilike', 'Quarantine')])
    
    if not locs:
        print("No 'Quarantine' locations found.")
        return

    print(f"Found {len(locs)} locations.")
    for loc in locs:
        print(f"Archiving: {loc.display_name} (ID: {loc.id})")
        loc.active = False
        
    env.cr.commit()
    print("All Quarantine locations archived.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    archive_quarantine(env)
