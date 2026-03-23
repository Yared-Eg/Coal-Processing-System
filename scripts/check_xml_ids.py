import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_xml_ids():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        xmlids = [
            'coal_operations_community.location_fgq_grade_a_coarse',
            'coal_operations_community.location_fgq_grade_a_fine',
            'coal_operations_community.location_fgq_grade_b_coarse',
            'coal_operations_community.location_fgq_grade_b_fine',
            'coal_operations_community.location_fgq_reject',
        ]
        active_ids = env['ir.model.data'].search([('module', '=', 'coal_operations_community'), ('name', 'ilike', 'location_fgq_')])
        active_names = active_ids.mapped('name')
        print(f"Active XML IDs in DB for locations: {active_names}")
        
        for xmlid in xmlids:
            try:
                loc = env.ref(xmlid)
                print(f"{xmlid} -> {loc.complete_name} (ID: {loc.id})")
            except Exception as e:
                print(f"{xmlid} -> NOT FOUND ({e})")

if __name__ == "__main__":
    check_xml_ids()
