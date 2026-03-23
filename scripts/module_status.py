
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_module_status():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        module = env['ir.module.module'].search([('name', '=', 'coal_operations_community')], limit=1)
        if not module:
            print("FAILURE: Module coal_operations_community not found.")
            return

        print(f"MODULE: {module.name}")
        print(f"- State: {module.state}")
        print(f"- Version (Installed): {module.installed_version}")
        print(f"- Version (Latest): {module.latest_version}")

if __name__ == "__main__":
    check_module_status()
