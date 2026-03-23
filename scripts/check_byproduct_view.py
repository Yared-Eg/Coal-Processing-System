import sys
import os
import lxml.etree as ET

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_list_view():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        view = env.ref('mrp.mrp_production_form_view')
        view_info = env['mrp.production'].get_view(view.id, 'form')
        arch = view_info['arch']
        
        root = ET.fromstring(arch)
        byproducts = root.xpath("//field[@name='move_byproduct_ids']")
        if byproducts:
            print(ET.tostring(byproducts[0], pretty_print=True).decode())

if __name__ == "__main__":
    check_list_view()
