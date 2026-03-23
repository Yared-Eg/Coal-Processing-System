
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
if odoo_path not in sys.path:
    sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
db_name = 'Coal_pro'

def list_picking_types():
    odoo.tools.config.parse_config(['-c', config_file])
    registry = Registry(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search all active picking types
        types = env['stock.picking.type'].search([('active', '=', True)])
        print(f"Found {len(types)} active picking types:")
        for t in types:
            print(f" - [{t.id}] {t.name} (Code: {t.code}, Sequence: {t.sequence_code})")
            
        # specifically search for "Quarantine"
        quarantine_types = env['stock.picking.type'].search([('name', 'ilike', 'Quarantine')])
        if quarantine_types:
            print("\nFound types with 'Quarantine':")
            for t in quarantine_types:
                print(f" - [{t.id}] {t.name} (Active: {t.active})")

if __name__ == "__main__":
    list_picking_types()
