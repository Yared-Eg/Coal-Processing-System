import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_view():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        view = env.ref('mrp.mrp_production_form_view')
        # We want to see the architecture of move_byproduct_ids list
        # We can use fields_view_get if it was older, but now it's get_view
        view_info = env['mrp.production'].get_view(view.id, 'form')
        import json
        # Search for move_byproduct_ids in the arch
        arch = view_info['arch']
        print(arch)

if __name__ == "__main__":
    check_view()
