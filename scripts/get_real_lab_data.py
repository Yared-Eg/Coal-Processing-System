
import sys
import os

# Set up Odoo environment
server_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(server_path)
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
odoo.tools.config.parse_config(['-c', os.path.join(server_path, 'odoo.conf')])
registry = Registry('Coal_pro')

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    lab_names = ['LAB/00085', 'LAB/00086']
    labs = env['coal.lab.analysis'].search([('name', 'in', lab_names)])
    
    for lab in labs:
        print(f"LAB: {lab.name} | Product: {lab.product_id.name}")
        print(f"  GCV_AR: {lab.gcv_ar}")
        print(f"  Ash: {lab.ash_percent}")
        print(f"  TM: {lab.total_moisture_percent}")
        print(f"  Result: {lab.result} / Agreement: {lab.agreement_result}")
