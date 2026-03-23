import sys
import xmlrpc.client

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def inspect_view():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})

        # Use get_views to get the fully resolved xml
        res = env['mrp.production'].get_views(views=[(False, 'form')])
        arch = res['views']['form']['arch']
        
        # print some of it around name="finished_products"
        import re
        match = re.search(r'<page.*?name="finished_products".*?</page>', arch, re.DOTALL)
        if match:
             print("Found finished_products tab:")
             print(match.group(0))

if __name__ == "__main__":
    inspect_view()
