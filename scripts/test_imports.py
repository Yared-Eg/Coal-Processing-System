
import sys
import os

os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())

import odoo
import odoo.tools
import odoo.api
from odoo.modules.registry import Registry

print("Imports successful")
try:
    odoo.tools.config.parse_config(['-c', 'odoo.conf'])
    print("Config parsed")
    reg = Registry('Coal_pro')
    print("Registry obtained")
    with reg.cursor() as cr:
        env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
        print(f"Environment created, user: {env.user.name}")
except Exception as e:
    print(f"Error: {e}")
