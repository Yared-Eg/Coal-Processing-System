
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_menus():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        menus = env['ir.ui.menu'].search([('name', '=', 'Finished Goods Receipts')])
        print(f"FOUND {len(menus)} MENUS:")
        for m in menus:
            print(f"- ID: {m.id} | Parent: {m.parent_id.name if m.parent_id else 'None'} | Action: {m.action.name if m.action else 'None'}")

if __name__ == "__main__":
    check_menus()
