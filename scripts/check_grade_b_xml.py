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

def check_external_ids():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        target_xml_ids = [
            'coal_operations_community.product_clean_coal_g2_coarse',
            'coal_operations_community.product_clean_coal_g2_fine'
        ]
        
        print("--- External ID Mapping for Grade B ---")
        for xmlid in target_xml_ids:
            module, name = xmlid.split('.')
            data = env['ir.model.data'].search([('module', '=', module), ('name', '=', name)])
            if data:
                print(f"XML ID: {xmlid} | Model: {data.model} | Res ID: {data.res_id}")
                res = env[data.model].browse(data.res_id)
                if not res.exists():
                    print(f"  -> WARNING: Linked record {data.res_id} DOES NOT EXIST!")
                else:
                    print(f"  -> Record is {res.display_name} (Code: {res.default_code if hasattr(res, 'default_code') else 'N/A'})")
            else:
                print(f"XML ID: {xmlid} -> NOT FOUND IN IR.MODEL.DATA")

if __name__ == "__main__":
    check_external_ids()
