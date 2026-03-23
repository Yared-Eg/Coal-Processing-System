import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def check_xml_mapping():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        xml_ids = [
            'coal_operations_community.location_fgq_grade_a_coarse',
            'coal_operations_community.location_fg_grade_a_coarse',
            'coal_operations_community.location_fgq_grade_a_fine',
            'coal_operations_community.location_fg_grade_a_fine',
            'coal_operations_community.location_fgq_grade_b_coarse',
            'coal_operations_community.location_fg_grade_b_coarse',
            'coal_operations_community.location_fgq_grade_b_fine',
            'coal_operations_community.location_fg_grade_b_fine',
            'coal_operations_community.location_fg_quarantine',
            'coal_operations_community.location_finished_goods'
        ]
        
        print("--- XML ID to Stock Location Mapping ---")
        for xmlid in xml_ids:
            loc = env.ref(xmlid, raise_if_not_found=False)
            if loc:
                print(f"{xmlid} -> ID: {loc.id} | Name: {loc.complete_name}")
            else:
                print(f"{xmlid} -> NOT FOUND")
        
if __name__ == "__main__":
    check_xml_mapping()
