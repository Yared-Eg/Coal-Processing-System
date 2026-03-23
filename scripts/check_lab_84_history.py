
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_lab_84_history():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        lab = env['coal.lab.analysis'].search([('name', '=', 'LAB/00084')], limit=1)
        if not lab:
            print("FAILURE: Lab record LAB/00084 not found.")
            return

        print(f"LAB: {lab.name}")
        print(f"- State: {lab.state}")
        print(f"- Write Date: {lab.write_date}")
        print(f"- Write UID: {lab.write_uid.name}")

if __name__ == "__main__":
    check_lab_84_history()
