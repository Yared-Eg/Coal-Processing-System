
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def diagnose_pickings():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        pickings = env['stock.picking'].search([('origin', 'like', 'WH/MO/00171')])
        print(f"DIAGNOSIS FOR WH/MO/00171 PICKINGS:")
        print(f"Found {len(pickings)} pickings:")
        for p in pickings:
            print(f"  - {p.name} | State: {p.state} | Type: {p.picking_type_id.name} | Prod Release: {p.x_is_production_release}")

if __name__ == "__main__":
    diagnose_pickings()
