
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def find_stray_fgrs():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Look for FGR pickings that are in Draft or Cancel state and might be junk
        pickings = env['stock.picking'].search([
            ('x_is_production_release', '=', True),
            ('state', 'in', ('draft', 'cancel'))
        ])
        
        if pickings:
            print(f"Found {len(pickings)} potentially stray FGR pickings:")
            for p in pickings:
                print(f"  - {p.name} ({p.state}) | Origin: {p.origin}")
        else:
            print("No stray FGR pickings found.")

if __name__ == "__main__":
    find_stray_fgrs()
