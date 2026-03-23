
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_mo_state():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        mos = env['mrp.production'].search([('name', '=', 'WH/MO/00170')], limit=1)
        if not mos:
            print("FAILURE: MO WH/MO/00170 not found.")
            return

        mo = mos[0]
        print(f"MO: {mo.name}")
        print(f"- State: {mo.state}")
        print(f"- Move Finished IDs: {len(mo.move_finished_ids)}")

if __name__ == "__main__":
    check_mo_state()
